"""Build the review integration without running or changing original science."""
import base64
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'site-v2'
def sha(data): return hashlib.sha256(data).hexdigest()
def evidence():
    data=json.loads((ROOT/'evidence/projection.json').read_text())
    rows=[]
    for r in data['cases']:
        rows.append({**r,'methods':{m:{k:v for k,v in values.items() if k in ['ndcg10','recall1000','judged_top10','returned','returned_top10']} for m,values in r['methods'].items()}})
    return {'rows':rows,'summary':data['summary'],'source_sha256':data['source_sha256'],'protocol_sha256':data['protocol_sha256'],'projection_sha256':sha((ROOT/'evidence/projection.json').read_bytes())}
def render(raw):
    script=(ROOT/'ui-src/review.js').read_bytes()
    return (ROOT/'ui-src/template.html').read_text().replace('/* STYLES */',(ROOT/'ui-src/review.css').read_text()).replace('<!-- EDITOR -->',(ROOT/'ui-src/page-tools.html').read_text()).replace('DATA_SHA',sha(raw)).replace('APP_SRI','sha256-'+base64.b64encode(hashlib.sha256(script).digest()).decode())
def main():
    seals=json.loads((ROOT/'experiments/regression-budget-v2/original-file-seals.json').read_text())
    for row in seals['files']: assert sha((ROOT/row['path']).read_bytes())==row['sha256'],row['path']
    if OUT.exists(): shutil.rmtree(OUT)
    OUT.mkdir()
    original=json.loads((ROOT/'ui-src/original-site-manifest.json').read_text())['files']
    with zipfile.ZipFile(ROOT/'ui-src/original-site.zip') as archive:
        assert set(archive.namelist())==set(original)
        assert sum(row.file_size for row in archive.infolist())<20000000
        for name in original:
            assert not Path(name).is_absolute() and '..' not in Path(name).parts
            raw=archive.read(name);assert sha(raw)==original[name]
            if name=='.nojekyll': continue  # Build marker stays in the sealed archive; Pages excludes dotfiles.
            target=OUT/'original'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    raw=(json.dumps(evidence(),separators=(',',':'),allow_nan=False)+'\n').encode()
    (OUT/'evidence.json').write_bytes(raw)
    import gzip
    compressed=gzip.compress(raw,mtime=0);(OUT/'evidence.json.gz').write_bytes(compressed[:9]+b'\xff'+compressed[10:])
    (OUT/'index.html').write_text(render(raw))
    shutil.copy2(ROOT/'ui-src/review.js',OUT/'review.js')
    (OUT/'evidence').mkdir()
    for name in ['FINDINGS.md','PROTOCOL.md','NOTICES.md']: shutil.copy2(ROOT/name,OUT/'evidence'/name)
    for name in ['summary.json','independent-validation.json']: shutil.copy2(ROOT/'evidence'/name,OUT/'evidence'/name)
    files={str(p.relative_to(OUT)):sha(p.read_bytes()) for p in sorted(OUT.rglob('*')) if p.is_file()}
    (OUT/'manifest.json').write_text(json.dumps({'files':files},indent=2)+'\n')
    print(f'Built {len(files)+1} files; all {len(seals["files"])} original seals preserved.')
if __name__=='__main__': main()
