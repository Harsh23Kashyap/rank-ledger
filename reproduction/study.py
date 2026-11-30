import argparse
import gzip
import hashlib
import json
import math
import time
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def rankings(case):
    left={doc:score for doc,score in case['bm25']}
    right={doc:score for doc,score in case['bge']}
    results={'bm25':case['bm25'],'bge':case['bge']}
    a={doc:i+1 for i,(doc,_) in enumerate(case['bm25'])}
    b={doc:i+1 for i,(doc,_) in enumerate(case['bge'])}
    union=sorted(set(left)|set(right))
    for name,weight in [('rrf',.5)]+[(f'weighted_rrf_{i:02d}',i/10) for i in range(1,10)]:
        values=[(doc,math.fsum([weight/(60+a[doc]) if doc in a else 0,(1-weight)/(60+b[doc]) if doc in b else 0])) for doc in union]
        # RRF's conventional unweighted sum has the same order as alpha=.5.
        if name=='rrf':values=[(doc,score*2) for doc,score in values]
        results[name]=sorted(values,key=lambda pair:(pair[1],pair[0]),reverse=True)[:1000]
    normalized=[]
    for values in [left,right]:
        low=min(values.values(),default=0);high=max(values.values(),default=0)
        normalized.append({doc:(score-low)/(high-low) if high>low else 0 for doc,score in values.items()})
    values=[(doc,(normalized[0].get(doc,0)+normalized[1].get(doc,0))/2) for doc in union]
    results['normalized']=sorted([pair for pair in values if pair[1]>0],key=lambda pair:(pair[1],pair[0]),reverse=True)[:1000]
    return results


def measure(ranked,qrels):
    ideal=math.fsum(grade/math.log2(i+2) for i,grade in enumerate(sorted([g for g in qrels.values() if g>0],reverse=True)[:10]))
    dcg=math.fsum(max(0,qrels.get(doc,0))/math.log2(i+2) for i,(doc,_) in enumerate(ranked[:10]))
    relevant={doc for doc,grade in qrels.items() if grade>0}
    top=ranked[:10]
    return {'ndcg10':dcg/ideal if ideal else 0,'recall1000':len(relevant&{doc for doc,_ in ranked})/len(relevant) if relevant else 0,'judged_top10':sum(doc in qrels for doc,_ in top),'returned_top10':len(top),'returned':len(ranked),'ranked_sha256':digest(ranked),'top10':[{'docid':doc,'score':score,'judgment':qrels.get(doc),'dcg_contribution':max(0,qrels.get(doc,0))/math.log2(i+2)} for i,(doc,score) in enumerate(top)]}


def run(output):
    target=ROOT/output;target.mkdir(parents=True,exist_ok=False)
    freeze=json.loads((ROOT/'inputs/freeze.json').read_text())
    for name,sha in freeze['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name
    start=time.perf_counter()
    cases=[json.loads(line) for line in gzip.decompress((ROOT/'inputs/saved-runs.jsonl.gz').read_bytes()).splitlines()]
    calculated=[]
    for case in cases:
        ranks=rankings(case)
        x={doc for doc,_ in case['bm25'][:10]};y={doc for doc,_ in case['bge'][:10]}
        calculated.append({'id':case['id'],'query':case['query'],'split':case['split'],'top10_jaccard':len(x&y)/len(x|y) if x|y else 0,'methods':{name:measure(ranked,case['qrels']) for name,ranked in ranks.items()}})
    calibration=[row for row in calculated if row['split']=='calibration'];test=[row for row in calculated if row['split']=='heldout']
    methods=sorted(calculated[0]['methods'])
    means={name:math.fsum(r['methods'][name]['ndcg10'] for r in calibration)/len(calibration) for name in methods}
    global_method=min(methods,key=lambda name:(-means[name],name))
    options=[]
    for threshold in [i/10 for i in range(11)]:
        for low in methods:
            for high in methods:
                mean=math.fsum(r['methods'][low if r['top10_jaccard']<threshold else high]['ndcg10'] for r in calibration)/len(calibration)
                options.append((-mean,len({low,high}),threshold,low,high))
    negative_mean,complexity,threshold,low,high=min(options)
    selection={'global_method':global_method,'global_calibration_ndcg10':means[global_method],'router':{'threshold':threshold,'low':low,'high':high,'calibration_ndcg10':-negative_mean,'distinct_methods':complexity},'fitting_queries':len(calibration),'test_queries':len(test),'options_evaluated':len(options),'fitting_labels':'calibration only','heldout_summary_computed':False}
    (target/'selection.json').write_text(json.dumps(selection,indent=2)+'\n')
    for row in calculated:
        choice=low if row['top10_jaccard']<threshold else high
        row['router_choice']=choice;row['methods']['router']=dict(row['methods'][choice]);row['methods']['global']=dict(row['methods'][global_method])
    delta=np.array([row['methods']['router']['ndcg10']-row['methods']['global']['ndcg10'] for row in test])
    rng=np.random.default_rng(20261130)
    interval=np.quantile(rng.choice(delta,size=(10000,len(delta)),replace=True).mean(axis=1),[.025,.975]).tolist()
    estimate=float(delta.mean())
    summary={'cases':len(cases),'calibration':len(calibration),'heldout':len(test),'selection':selection,'primary':{'difference_ndcg10':estimate,'paired_query_bootstrap_95_percent_interval':interval,'criterion_met':bool(estimate>=.02 and interval[0]>0),'gains':int((delta>1e-12).sum()),'losses':int((delta< -1e-12).sum()),'ties':int((abs(delta)<=1e-12).sum()),'bootstrap_samples':10000,'seed':20261130},'metrics':{}}
    for cohort,rows in [('calibration',calibration),('heldout',test),('all',calculated)]:
        summary['metrics'][cohort]={name:{'ndcg10':math.fsum(r['methods'][name]['ndcg10'] for r in rows)/len(rows),'recall1000':math.fsum(r['methods'][name]['recall1000'] for r in rows)/len(rows)} for name in methods+['router','global']}
    (target/'per-query.jsonl').write_text(''.join(json.dumps(row,sort_keys=True)+'\n' for row in calculated))
    (target/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    (target/'execution.json').write_text(json.dumps({'elapsed_seconds':time.perf_counter()-start,'numpy_version':np.__version__,'model_calls':0,'new_retrieval_calls':0,'saved_rank_inputs':len(cases)*2,'scientific_outputs':{name:hashlib.sha256((target/name).read_bytes()).hexdigest() for name in ['selection.json','per-query.jsonl','summary.json']}},indent=2)+'\n')
    print(json.dumps({'status':'terminal_complete','cases':len(cases),'method_records':len(cases)*(len(methods)+2),'primary':summary['primary']},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True);args=parser.parse_args();run(args.output)
