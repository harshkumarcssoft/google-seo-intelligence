export const esc=(v='')=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export const safeUrl=v=>{try{const u=new URL(v);return u.protocol==='https:'&&!u.username&&!u.password?u.href:'#'}catch{return '#'}};
const fmt=(v,options)=>new Date(v).toLocaleDateString('en-GB',{...options,timeZone:'UTC'});
export const day=v=>!v?'Not confirmed':String(v).length===7?fmt(v+'-01',{month:'short',year:'numeric'})+' (month only)':fmt(v,{day:'numeric',month:'short',year:'numeric'});
export const stamp=v=>!v?'Not available':String(v).length<=10?day(v):new Date(v).toLocaleString('en-GB',{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',timeZone:'UTC'})+' UTC';
export function dateBounds(d,precision){if(precision==='week'&&d){const end=new Date(d.slice(0,10)+'T00:00:00Z');end.setUTCDate(end.getUTCDate()+6);return [d.slice(0,10),end.toISOString().slice(0,10)];}if(!d)return ['',''];if(d.length!==7)return [d.slice(0,10),d.slice(0,10)];let [y,m]=d.split('-').map(Number);return [d+'-01',new Date(Date.UTC(y,m,0)).toISOString().slice(0,10)];}
const hayCache=new WeakMap();
function searchHay(r){let hay=hayCache.get(r);if(hay===undefined){hay=[r.title,r.summary,r.source_what,r.source_why,r.kind,r.status,r.source,r.source_name,r.channel,r.verification,...(r.topics||[])].join(' ').toLowerCase();hayCache.set(r,hay)}return hay}
export function filterRecords(records,filters={}){
 const {q='',topic='',kind='',source='',status='',change_type='',importance='',channel='',verification='',from='',to='',sort='newest',period='',anchor}=filters;
 const terms=q.toLowerCase().trim().split(/\s+/).filter(Boolean);
 const cutoff=period&&anchor?new Date(new Date(anchor).getTime()-Number(period)*86400000).toISOString().slice(0,10):'';
 return records.filter(r=>{
  const hay=terms.length?searchHay(r):'',[first,last]=dateBounds(r.date,r.date_precision);
  return terms.every(t=>hay.includes(t))&&(!topic||r.topics.includes(topic))&&(!kind||r.kind===kind)&&(!source||r.source===source||(r.also_sources||[]).includes(source))&&(!status||r.status===status)&&(!change_type||r.change_type===change_type)&&(!importance||r.importance===importance)&&(!channel||r.channel===channel)&&(!verification||r.verification===verification)&&(!from||last>=from)&&(!to||first<=to)&&(!cutoff||last>=cutoff);
 }).sort((a,b)=>sort==='oldest'?a.date.localeCompare(b.date):sort==='title'?a.title.localeCompare(b.title):b.date.localeCompare(a.date));
}
export function exactPeriod(records,anchor,period){return filterRecords(records.filter(r=>r.date?.length!==7&&r.date_precision!=='week'),{period,anchor});}
export function monthSeries(records,anchor,count=6){
 const end=new Date(anchor),arr=[];
 for(let offset=count-1;offset>=0;offset--){
  const d=new Date(Date.UTC(end.getUTCFullYear(),end.getUTCMonth()-offset,1)),key=d.toISOString().slice(0,7),counts={algorithm:0,announcement:0,documentation:0,incident:0};
  records.forEach(r=>{if(r.date?.slice(0,7)===key&&Object.hasOwn(counts,r.kind))counts[r.kind]++});
  arr.push({key,label:d.toLocaleDateString('en',{month:'short',timeZone:'UTC'}),...counts,total:Object.values(counts).reduce((a,b)=>a+b,0)});
 }return arr;
}
export function toCsv(records){
 const rows=[['Date as published','Date precision','Date evidence','Title','Type','Topics','Channel','Source','Verification','Status','Importance (editorial)','Rollout start','Start evidence','Start notice timestamp','Rollout completion','Completion evidence','Completion notice timestamp','Incident status','First collected','Last verified','URL','Source excerpt','Suggested next step','Source-stated reason evidence','Source-stated action evidence','Official What field','Official Why field','Supplementary official link'],...records.map(r=>[r.date,r.date_precision,r.date_basis,r.title,r.kind,r.topics?.join('; '),r.channel,r.source_name||r.source,r.verification,r.status,r.importance,r.start,r.start_basis,r.start_notice_at,r.end,r.end_basis,r.end_notice_at,r.incident_status,r.first_seen,r.last_checked,r.url,r.summary,r.next_step,r.why_evidence,r.action_evidence,r.source_what,r.source_why,r.supplementary_url])];
 return rows.map(row=>row.map(v=>{let s=String(v??'');if(/^[\s]*[=+\-@]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"';}).join(',')).join('\r\n');
}
export const publishedDay=r=>r.date_precision==='week'?'Week of '+day(r.date):day(r.date);
const STOP=new Set('google search new update updates latest announced announcement the a an for to with from your and of on in this what how is are about more'.split(' '));
const tokens=s=>new Set(String(s||'').toLowerCase().match(/[a-z0-9]{3,}/g)?.filter(t=>!STOP.has(t))||[]);
export function relatedRecords(record,records,limit=5){
 const useful=u=>{try{const x=new URL(u);if(['/search/updates','/search/blog','/search/docs','/my-business/content/latest-updates','/analytics/answer/9164320','/analytics/answer/13420269','/google-ads/announcements/9048695'].includes(x.pathname.replace(/\/$/,'')))return null;return x.origin+x.pathname}catch{return null}};
 const terms=tokens(record.title),urls=new Set([record.url,...(record.related||[])].map(useful).filter(Boolean));
 return records.filter(x=>x.id!==record.id).map(x=>{
  const common=[...tokens(x.title)].filter(t=>terms.has(t));
  const refs=[x.url,...(x.related||[])].map(useful).filter(Boolean);
  const direct=refs.filter(u=>urls.has(u)&&u!==useful(record.url)).length+(useful(x.url)&&(record.related||[]).includes(x.url)?4:0)+(useful(record.url)&&(x.related||[]).includes(record.url)?4:0);
  const topic=(x.topics||[]).filter(t=>record.topics.includes(t)&&t!=='Search').length;
  const score=direct*8+common.length*4+topic*1.5+(x.channel===record.channel?0.5:0);
  return {record:x,score,reason:direct?'Shared linked official resource':common.length?'Shared subject: '+common.slice(0,3).join(', '):'Specific shared topic'};
 }).filter(x=>x.score>=4).sort((a,b)=>b.score-a.score||b.record.date.localeCompare(a.record.date)).slice(0,limit);
}
export function updateScope(records,section,topic){
 if(section==='algorithms')return records.filter(r=>r.kind==='algorithm'||(r.channel==='Organic SEO'&&r.topics.includes('Algorithm')));
 if(section==='marketing')return records.filter(r=>r.channel!=='Organic SEO');
 if(section==='documentation')return records.filter(r=>r.kind==='documentation'&&r.channel==='Organic SEO');
 if(section==='ai')return records.filter(r=>['Organic SEO','Measurement'].includes(r.channel)&&r.topics.includes('AI Search'));
 if(topic)return records.filter(r=>r.channel==='Organic SEO'&&r.topics.includes(topic));
 return records;
}
