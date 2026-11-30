import gzip
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parent
WATERLOO=ROOT.parents[2]/'Waterloo'


def prepare():
    cohort=json.loads((ROOT/'inputs/cohort.json').read_text())
    ids=set(cohort['calibration']+cohort['heldout'])
    identities=json.loads((ROOT/'analysis/existing-input-identities.json').read_text())
    for identity in identities.values():
        file=WATERLOO/identity['source_relative_to_waterloo']
        digest=hashlib.sha256()
        with file.open('rb') as source:
            for chunk in iter(lambda:source.read(1048576),b''):digest.update(chunk)
        assert digest.hexdigest()==identity['sha256'],str(file)
    judgments={qid:{} for qid in ids}
    for line in (WATERLOO/identities['qrels']['source_relative_to_waterloo']).read_text().splitlines():
        qid,_,docid,grade=line.split()
        assert docid not in judgments[qid]
        judgments[qid][docid]=int(grade)
    queries={}
    for line in (WATERLOO/identities['queries']['source_relative_to_waterloo']).read_text().splitlines():
        qid,text=line.split('\t',1)
        if qid in ids:
            assert qid not in queries
            queries[qid]=text
    assert set(queries)==ids
    runs={}
    source_rows={}
    for method in ['bm25','bge']:
        values={qid:{} for qid in ids};count=0
        with (WATERLOO/identities[method]['source_relative_to_waterloo']).open() as source:
            for line in source:
                fields=line.split();assert len(fields)==6
                qid,_,docid,rank,score,_=fields
                if qid not in ids:continue
                assert docid not in values[qid],(qid,docid)
                value=float(score);assert math.isfinite(value)
                values[qid][docid]=value;count+=1
        runs[method]={qid:sorted(scores.items(),key=lambda pair:(pair[1],pair[0]),reverse=True)[:1000] for qid,scores in values.items()}
        source_rows[method]=count
    records=[]
    for qid in sorted(ids):
        records.append({'id':qid,'query':queries[qid],'split':'calibration' if qid in cohort['calibration'] else 'heldout','qrels':judgments[qid],'bm25':runs['bm25'][qid],'bge':runs['bge'][qid]})
    data=''.join(json.dumps(row,sort_keys=True,separators=(',',':'))+'\n' for row in records).encode()
    path=ROOT/'inputs/saved-runs.jsonl.gz'
    with path.open('xb') as target:
        with gzip.GzipFile(fileobj=target,mode='wb',mtime=0,filename='') as stream:stream.write(data)
    (ROOT/'inputs/source-identities.json').write_text(json.dumps(identities,indent=2)+'\n')
    receipt={'cases':len(records),'calibration':161,'heldout':162,'source_rows_in_judged_queries':source_rows,'saved_rank_depth':1000,'missing_bm25_queries':[row['id'] for row in records if not row['bm25']],'missing_bge_queries':[row['id'] for row in records if not row['bge']],'compressed_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'uncompressed_sha256':hashlib.sha256(data).hexdigest(),'new_metrics_computed':False,'model_inference':False}
    (ROOT/'analysis/input-preparation.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))


if __name__=='__main__':prepare()
