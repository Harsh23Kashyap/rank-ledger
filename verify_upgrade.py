"""Verify packaging and recount saved predictions without refitting."""
import json
from collections import defaultdict
from build_upgrade import ROOT,OUT,sha,evidence,render

def main():
    seals=json.loads((ROOT/'experiments/regression-budget-v2/original-file-seals.json').read_text())
    for r in seals['files']: assert sha((ROOT/r['path']).read_bytes())==r['sha256'],r['path']
    manifest=json.loads((OUT/'manifest.json').read_text())['files']
    files={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in OUT.rglob('*') if p.is_file() and p!=OUT/'manifest.json'}
    assert files==manifest
    raw=(OUT/'evidence.json').read_bytes();data=json.loads(raw)
    assert data==evidence() and (OUT/'index.html').read_text()==render(raw)
    import gzip,math
    assert gzip.decompress((OUT/'evidence.json.gz').read_bytes())==raw
    original_data=json.loads((ROOT/'evidence/projection.json').read_text())
    assert len(data['rows'])==323 and sum(len(r['methods']) for r in data['rows'])==4845
    for row,source in zip(data['rows'],original_data['cases']):
        assert row['id']==source['id'] and row['split']==source['split']
        for method,metrics in row['methods'].items():
            assert all(value==source['methods'][method][key] for key,value in metrics.items())
    held=[r for r in data['rows'] if r['split']=='heldout'];assert len(held)==162
    delta=[r['methods']['router']['ndcg10']-r['methods']['global']['ndcg10'] for r in held]
    assert abs(math.fsum(delta)/162-data['summary']['primary']['difference_ndcg10'])<1e-12
    assert (sum(d>1e-12 for d in delta),sum(d< -1e-12 for d in delta),sum(abs(d)<=1e-12 for d in delta))==(31,44,87)
    for split in ['heldout','calibration']:
        rs=[r for r in data['rows'] if r['split']==split]
        for method in rs[0]['methods']:
            assert abs(math.fsum(r['methods'][method]['ndcg10'] for r in rs)/len(rs)-data['summary']['metrics'][split][method]['ndcg10'])<1e-12
    original=json.loads((ROOT/'ui-src/original-site-manifest.json').read_text())['files']
    for path,digest in original.items():
        if path!='.nojekyll': assert sha((OUT/'original'/path).read_bytes())==digest
    print(f'PASS: {len(seals["files"])} seals, {len(files)+1} files, 4845 saved method records; both split means and 31/44/87 router outcomes.')
if __name__=='__main__': main()
