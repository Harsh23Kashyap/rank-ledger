import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def reconstruct(case):
    lists={name:case[name] for name in ['bm25','bge']}
    for entries in lists.values():
        assert entries==sorted(entries,key=lambda pair:(pair[1],pair[0]),reverse=True)
        assert len(entries)<=1000 and len({x[0] for x in entries})==len(entries)
    positions={name:{doc:rank for rank,(doc,_) in enumerate(entries,1)} for name,entries in lists.items()}
    union=set(positions['bm25'])|set(positions['bge'])
    result=dict(lists)
    for name,alpha in [('rrf',None)]+[(f'weighted_rrf_{i:02d}',i/10) for i in range(1,10)]:
        weights=[1,1] if alpha is None else [alpha,1-alpha]
        scored=[]
        for doc in union:
            value=sum(weight/(60+positions[method][doc]) for weight,method in zip(weights,['bm25','bge']) if doc in positions[method])
            scored.append([doc,value])
        result[name]=sorted(scored,key=lambda pair:(pair[1],pair[0]),reverse=True)[:1000]
    norm={}
    for name,entries in lists.items():
        vals=[x[1] for x in entries]
        lo=min(vals,default=0);hi=max(vals,default=0)
        norm[name]={doc:(value-lo)/(hi-lo) if hi!=lo else 0 for doc,value in entries}
    scored=[[doc,(norm['bm25'].get(doc,0)+norm['bge'].get(doc,0))/2] for doc in union]
    result['normalized']=sorted([x for x in scored if x[1]>0],key=lambda pair:(pair[1],pair[0]),reverse=True)[:1000]
    return result


def main(directory,source_root):
    run=ROOT/directory
    execution=json.loads((run/'execution.json').read_text())
    for name,h in execution['scientific_outputs'].items():assert hashlib.sha256((run/name).read_bytes()).hexdigest()==h
    freeze=json.loads((ROOT/'inputs/freeze.json').read_text())
    for name,h in freeze['files'].items():assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==h
    cases=[json.loads(x) for x in gzip.decompress((ROOT/'inputs/saved-runs.jsonl.gz').read_bytes()).splitlines()]
    recorded=[json.loads(x) for x in (run/'per-query.jsonl').read_text().splitlines()]
    assert len(cases)==len(recorded)==323
    assert [r['id'] for r in recorded]==[c['id'] for c in cases]
    summary=json.loads((run/'summary.json').read_text());selection=json.loads((run/'selection.json').read_text())
    independently={};rank_checks=0
    for case,row in zip(cases,recorded):
        assert row['query']==case['query'] and row['split']==case['split']
        qrels=case['qrels'];ideal=math.fsum(g/math.log2(i+2) for i,g in enumerate(sorted([x for x in qrels.values() if x>0],reverse=True)[:10]))
        scores={}
        for name,ranked in reconstruct(case).items():
            found=row['methods'][name]
            assert found['ranked_sha256']==canonical_sha(ranked),(case['id'],name)
            gain=math.fsum(qrels.get(doc,0)/math.log2(i+2) for i,(doc,_) in enumerate(ranked[:10]))
            metric=gain/ideal if ideal else 0
            assert abs(found['ndcg10']-metric)<1e-12
            relevant={doc for doc,grade in qrels.items() if grade>0}
            recall=len(relevant&{doc for doc,_ in ranked})/len(relevant) if relevant else 0
            assert found['recall1000']==recall
            assert found['judged_top10']==sum(doc in qrels for doc,_ in ranked[:10])
            assert found['returned_top10']==len(ranked[:10]) and found['returned']==len(ranked)
            assert [(r['docid'],r['score']) for r in found['top10']]==[(doc,score) for doc,score in ranked[:10]]
            scores[name]=metric;rank_checks+=1
        independently[case['id']]=scores
        a={x[0] for x in case['bm25'][:10]};b={x[0] for x in case['bge'][:10]}
        assert row['top10_jaccard']==(len(a&b)/len(a|b) if a|b else 0)
    calibration=[r for r in recorded if r['split']=='calibration'];test=[r for r in recorded if r['split']=='heldout']
    assert len(calibration)==161 and len(test)==162
    methods=sorted(independently[cases[0]['id']])
    mean=lambda name:math.fsum(independently[r['id']][name] for r in calibration)/161
    best=min(methods,key=lambda name:(-mean(name),name));assert best==selection['global_method']
    candidates=[]
    for threshold in [i/10 for i in range(11)]:
        for low in methods:
            for high in methods:
                values=[independently[r['id']][low if r['top10_jaccard']<threshold else high] for r in calibration]
                candidates.append((-math.fsum(values)/161,len({low,high}),threshold,low,high))
    _,_,cut,low,high=min(candidates)
    assert selection['router']['threshold']==cut and selection['router']['low']==low and selection['router']['high']==high
    for row in recorded:
        chosen=low if row['top10_jaccard']<cut else high
        assert row['router_choice']==chosen and row['methods']['router']==row['methods'][chosen]
        assert row['methods']['global']==row['methods'][best]
    delta=np.array([independently[r['id']][r['router_choice']]-independently[r['id']][best] for r in test])
    rng=np.random.default_rng(20261130);interval=np.quantile(rng.choice(delta,size=(10000,162),replace=True).mean(axis=1),[.025,.975]).tolist()
    assert summary['primary']['paired_query_bootstrap_95_percent_interval']==interval
    assert summary['primary']['difference_ndcg10']==float(delta.mean())
    assert summary['primary']['gains']==sum(x>1e-12 for x in delta)
    assert summary['primary']['losses']==sum(x< -1e-12 for x in delta)
    assert summary['primary']['criterion_met']==bool(delta.mean()>=.02 and interval[0]>0)
    for cohort,rows in [('calibration',calibration),('heldout',test),('all',recorded)]:
        for method,metrics in summary['metrics'][cohort].items():
            for metric in ['ndcg10','recall1000']:
                assert abs(metrics[metric]-math.fsum(r['methods'][method][metric] for r in rows)/len(rows))<1e-12
    original_report_checks={}
    if source_root:
        source=Path(source_root)
        for method,name in [('bm25','nfcorpus-bm25-per-query.txt'),('bge','nfcorpus-bge-per-query.txt')]:
            count=0
            for line in (source/'evidence'/name).read_text().splitlines():
                fields=line.split()
                if len(fields)!=3 or fields[0]!='ndcg_cut_10' or fields[1]=='all':continue
                assert abs(independently[fields[1]][method]-float(fields[2]))<=.000050000001
                count+=1
            original_report_checks[method]=count
    receipt={'passed':True,'cases':323,'reconstructed_rankings':rank_checks,'fitted_router_options':len(candidates),'original_report_query_comparisons':original_report_checks,'producer_imported':False,'scope':['Independently reconstructs all rankings, metrics, calibration fit, route decisions and primary interval.','Uses frozen projected inputs; source extraction and labels are separate provenance gates.','Original report comparison is at retained printed precision.']}
    (run/'independent-validation.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('run');parser.add_argument('--source-root');args=parser.parse_args();main(args.run,args.source_root)
