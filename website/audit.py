import json,math,gzip
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
data=json.loads((ROOT/'dist/data.json').read_text())
assert data==json.loads((ROOT/'evidence/projection.json').read_text())
assert len(data['cases'])==323 and all('query' not in row for row in data['cases'])
rows=[r for r in data['cases'] if r['split']=='heldout'];assert len(rows)==162
changes=[r['methods']['router']['ndcg10']-r['methods']['global']['ndcg10'] for r in rows]
assert abs(math.fsum(changes)/162-data['summary']['primary']['difference_ndcg10'])<1e-12
assert sum(x>1e-12 for x in changes)==31 and sum(x< -1e-12 for x in changes)==44
files={p.relative_to(ROOT/'dist').as_posix() for p in (ROOT/'dist').rglob('*') if p.is_file()}
assert files=={'.nojekyll','index.html','app.js','review.js','style.css','data.json','data.json.gz'}
for path in (ROOT/'dist').rglob('*'):
 if path.is_file() and path.suffix!='.gz':assert '/Users/' not in path.read_text(),path
print(json.dumps({'passed':True,'cases':323,'heldout':162,'runtime_files':len(files)}))

assert gzip.decompress((ROOT/'dist/data.json.gz').read_bytes())==(ROOT/'dist/data.json').read_bytes()
