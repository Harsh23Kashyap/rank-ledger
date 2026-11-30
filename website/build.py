import gzip
import json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def build():
 dist=ROOT/'dist'
 if dist.exists():shutil.rmtree(dist)
 dist.mkdir()
 for name in ['app.js','review.js','style.css']:
  shutil.copy2(ROOT/'website'/name,dist/name)
 page=(ROOT/'website/index.html').read_text().replace('<!--EDITOR-->',(ROOT/'website/editor.html').read_text()).replace('<style id="ui-page-styles"></style>','<style id="ui-page-styles">'+(ROOT/'website/style.css').read_text()+'</style>')
 (dist/'index.html').write_text(page)
 shutil.copy2(ROOT/'evidence/projection.json',dist/'data.json')
 (dist/'data.json.gz').write_bytes((gzip.compress((dist/'data.json').read_bytes(),mtime=0)[:9] + b'\xff' + gzip.compress((dist/'data.json').read_bytes(),mtime=0)[10:]))
 (dist/'.nojekyll').touch()
 print(json.dumps({'cases':len(json.loads((dist/'data.json').read_text())['cases'])}))
if __name__=='__main__':build()
