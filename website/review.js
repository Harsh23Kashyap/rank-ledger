export function createPacket(data,reviews){
 return {schema:'rank-ledger-review-v1',source_sha256:data.source_sha256,protocol_sha256:data.protocol_sha256,reviews:reviews.map(r=>({...r}))};
}
export function validPacket(value,data){
 if(!value || Object.keys(value).sort().join(',')!=='protocol_sha256,reviews,schema,source_sha256' || value.schema!=='rank-ledger-review-v1' || value.source_sha256!==data.source_sha256 || value.protocol_sha256!==data.protocol_sha256 || !Array.isArray(value.reviews))return false;
 const ids=new Set(data.cases.map(r=>r.id)),seen=new Set();
 return value.reviews.every(r=>{if(!r || Object.keys(r).sort().join(',')!=='decision,id,note' || !ids.has(r.id) || seen.has(r.id) || !['unreviewed','inspect','retain','explained'].includes(r.decision) || typeof r.note!=='string' || [...r.note].length>2000)return false;seen.add(r.id);return true;});
}
