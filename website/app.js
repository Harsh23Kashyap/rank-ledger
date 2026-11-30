import {createPacket, validPacket} from './review.js';
const $ = id => document.getElementById(id);
const KEY = 'rank-ledger-reviews-v1';
let data, selected, reviews = [], undo = null, timer = null, progress = 0, preserveSaved = false;
const names = {bm25:'BM25', bge:'BGE', rrf:'Equal RRF', normalized:'Normalized', global:'Fixed fusion', router:'Router'};
const label = key => names[key] || `RRF α=${Number(key.slice(-2))/10}`;
const delta = row => row.methods.router.ndcg10-row.methods.global.ndcg10;
function message(text){$('review-status').textContent=text;}
function packet(){return createPacket(data,reviews);}
function save(){if(preserveSaved){message('Existing saved data is untouched. Export this session to retain your notes.');return;}try{localStorage.setItem(KEY,JSON.stringify(packet()));message('Saved on this browser. Export keeps the research source identity.');}catch{message('Browser storage is unavailable. Export this session before leaving.');}}
function annotate(){if(!selected)return;const note=$('note').value;if([...note].length>2000){$('note').setAttribute('aria-invalid','true');message('Keep the note within 2000 characters.');return;}$('note').removeAttribute('aria-invalid');const decision=$('decision').value;reviews=reviews.filter(r=>r.id!==selected.id);if(decision!=='unreviewed'||note)reviews.push({id:selected.id,decision,note});save();}
function svgNode(tag, attrs, text){const node=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v]of Object.entries(attrs))node.setAttribute(k,v);if(text!==undefined)node.textContent=text;return node;}
function drawBraid(){
 const source=selected.methods.bge.top10, result=selected.methods[$('method').value].top10;
 $('rank-lines').replaceChildren();$('rank-labels').replaceChildren();
 for(const [x,title,rows]of [[20,'BGE / SOURCE',source],[410,label($('method').value).toUpperCase(),result]]){
  $('rank-labels').append(svgNode('text',{x,y:22,class:'column-label'},title));
  rows.forEach((row,i)=>$('rank-labels').append(svgNode('text',{x,y:60+i*35},`${String(i+1).padStart(2,'0')}  ${row.docid}`)));
 }
 source.forEach((row,i)=>{const j=result.findIndex(r=>r.docid===row.docid);if(j<0)return;$('rank-lines').append(svgNode('path',{d:`M 165 ${56+i*35} C 270 ${56+i*35}, 315 ${56+j*35}, 395 ${56+j*35}`,class:'rank-path'}));});
 $('figure-caption').textContent=`${selected.id} · recorded BGE → ${label($('method').value)}. Lines connect shared top-ten IDs; unmatched IDs have no line.`;progress=1;paint();
}
function paint(){for(const p of $('rank-lines').children)p.style.strokeDashoffset=String(900*(1-progress));}
function stop(){if(timer!==null)cancelAnimationFrame(timer);timer=null;$('pause').disabled=true;$('play').textContent=progress>0&&progress<1?'Resume':'Play once';}
function play(){if(!$('motion').checked)return;stop();if(progress>=1)progress=0;let last;const tick=time=>{if(last!==undefined)progress=Math.min(1,progress+(time-last)/2600);last=time;paint();if(progress>=1){stop();return;}timer=requestAnimationFrame(tick);};timer=requestAnimationFrame(tick);$('pause').disabled=false;}
function renderMethod(){
 const name=$('method').value, metric=selected.methods[name];
 $('rank-body').replaceChildren(...metric.top10.map((row,i)=>{const tr=document.createElement('tr');for(const value of [i+1,row.docid,row.judgment===null?'Unjudged':row.judgment,row.dcg_contribution.toFixed(5)]){const td=document.createElement('td');td.textContent=value;tr.append(td);}return tr;}));
 $('rank-caption').textContent=`${label(name)} · nDCG@10 ${metric.ndcg10.toFixed(5)} · ${metric.judged_top10}/${metric.returned_top10} top-ten judgments present`;
 $('method-bars').replaceChildren(...['bm25','bge','rrf','global','router'].map(key=>{const row=document.createElement('div');row.className='bar-row';const text=document.createElement('span');text.textContent=label(key);const rail=document.createElement('span');rail.className='bar-rail';const fill=document.createElement('i');fill.style.width=`${selected.methods[key].ndcg10*100}%`;rail.append(fill);const value=document.createElement('span');value.textContent=selected.methods[key].ndcg10.toFixed(4);row.append(text,rail,value);return row;}));stop();drawBraid();
}
function select(row){selected=row;$('case-title').textContent=row.id;$('case-meta').textContent=`${row.split} / overlap ${row.top10_jaccard.toFixed(3)}`;$('route-description').textContent=`The frozen router chose ${label(row.router_choice)}. Change versus fixed fusion: ${delta(row)>=0?'+':''}${delta(row).toFixed(5)} nDCG@10.`;const review=reviews.find(r=>r.id===row.id);$('decision').value=review?.decision||'unreviewed';$('note').value=review?.note||'';renderMethod();for(const button of $('case-list').children)button.setAttribute('aria-pressed',String(button.dataset.id===row.id));}
function filter(){if(!data)return;const rows=data.cases.filter(row=>(!$('cohort').value||row.split===$('cohort').value)&&row.id.toLowerCase().includes($('search').value.trim().toLowerCase())&&(!$('outcome').value||($('outcome').value==='gain'?delta(row)>1e-12:$('outcome').value==='loss'?delta(row)<-1e-12:Math.abs(delta(row))<=1e-12)));$('count').textContent=`${rows.length} of ${data.cases.length} queries`;$('case-list').replaceChildren(...rows.map(row=>{const b=document.createElement('button');b.type='button';b.dataset.id=row.id;b.textContent=row.id;const small=document.createElement('small');small.textContent=`${delta(row)>1e-12?'GAIN':delta(row)<-1e-12?'LOSS':'TIE'} · ${delta(row).toFixed(4)}`;b.append(small);b.setAttribute('aria-pressed',String(selected?.id===row.id));b.onclick=()=>select(row);return b;}));if(rows.length&&(!selected||!rows.some(r=>r.id===selected.id)))select(rows[0]);$('selected').hidden=!rows.length;}
function chart(){const rows=data.cases.filter(r=>r.split==='heldout').sort((a,b)=>delta(a)-delta(b));const svg=$('delta-chart');svg.replaceChildren(svgNode('line',{x1:0,y1:90,x2:1000,y2:90,stroke:'#70818c'}));const max=Math.max(...rows.map(r=>Math.abs(delta(r))),.01);rows.forEach((row,i)=>{const d=delta(row),h=Math.abs(d)/max*75;const bar=svgNode('rect',{x:i*1000/rows.length,y:d>=0?90-h:90,width:4,height:Math.max(1,h),fill:d>=0?'#ddf274':'#efac96'});bar.append(svgNode('title',{},`${row.id}: ${d.toFixed(5)}`));svg.append(bar);});}
async function load(){try{$('retry').hidden=true;const compressed=typeof DecompressionStream==='function';const response=await fetch(compressed?'data.json.gz':'data.json');if(!response.ok)throw Error(`HTTP ${response.status}`);data=compressed?await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).json():await response.json();if(data.cases.length!==323)throw Error('Unexpected case count');let raw;try{raw=localStorage.getItem(KEY);}catch{message('Browser storage unavailable; use export.');}if(raw){try{const saved=JSON.parse(raw);if(!validPacket(saved,data))throw Error('Saved reviews do not match this release');reviews=saved.reviews;}catch{preserveSaved=true;message('Saved data could not be restored; the original value is untouched. Export before clearing.');}}
 $('method').replaceChildren(...Object.keys(data.cases[0].methods).map(key=>{const o=document.createElement('option');o.value=key;o.textContent=label(key);return o;}));$('method').value='global';filter();chart();$('load-status').textContent='323 saved query records loaded. No live retrieval is performed.';}catch(error){$('load-status').textContent=`Results could not be loaded: ${error.message}`;$('retry').hidden=false;}}
let bindings = null, motionObserver = null;
function mount(){
 stop(); bindings?.abort(); motionObserver?.disconnect(); bindings=new AbortController();
 const on=(node,type,fn)=>node?.addEventListener(type,fn,{signal:bindings.signal});
 const required=['cohort','outcome','search','method','decision','note','retry','export','clear','undo','motion','play','pause','step','reset','braid'];
 if(required.some(id=>!$(id))){console.warn('Restore required ranking controls to use the application.');return;}
 for(const id of ['cohort','outcome'])on($(id),'change',filter);
 on($('search'),'input',filter);on($('method'),'change',renderMethod);
 on($('decision'),'change',annotate);on($('note'),'input',annotate);on($('retry'),'click',load);
 on($('export'),'click',()=>{const blob=new Blob([JSON.stringify(packet(),null,2)+'\n'],{type:'application/json'});const url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='rank-ledger-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
 on($('clear'),'click',()=>{undo=reviews.map(r=>({...r}));reviews=[];save();select(selected);$('undo').disabled=false;});
 on($('undo'),'click',()=>{if(!undo)return;reviews=undo;undo=null;save();select(selected);$('undo').disabled=true;});
 const media=matchMedia('(prefers-reduced-motion: reduce)');$('motion').checked=!media.matches;$('play').disabled=media.matches;
 on($('motion'),'change',()=>{stop();$('play').disabled=!$('motion').checked;progress=$('motion').checked?0:1;paint();});
 on(media,'change',event=>{if(event.matches){$('motion').checked=false;$('play').disabled=true;stop();progress=1;paint();}});
 on($('play'),'click',play);on($('pause'),'click',stop);on($('step'),'click',()=>{stop();progress=Math.min(1,progress+.2);paint();});on($('reset'),'click',()=>{stop();progress=0;paint();});
 on(document,'visibilitychange',()=>{if(document.hidden)stop();});
 motionObserver=new IntersectionObserver(entries=>{if(!entries[0].isIntersecting)stop();});motionObserver.observe($('braid'));
 for(const link of document.querySelectorAll('a[href="#desk"],a[href="#study"]'))on(link,'click',()=>{$(link.hash.slice(1)).open=true;});
 if(data){filter();if(selected)select(data.cases.find(r=>r.id===selected.id)||data.cases[0]);chart();}
}
mount();
document.addEventListener('ui-content-restored',mount);
load();
