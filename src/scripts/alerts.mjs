// Network and notification helpers. No credentials in browser storage.
export async function api(base,path,data){
 const response=await fetch(base+'api/'+path,data===undefined?{cache:'no-store'}:{method:'POST',headers:{'Content-Type':'application/json','X-GSI-Local':'1'},body:JSON.stringify(data)});
 if(!response.headers.get('Content-Type')?.includes('application/json'))throw new Error('Local monitoring service unavailable');
 const body=await response.json();
 if(!response.ok)throw new Error(body.message||body.error||'Local operation failed');
 return body;
}
export function eligibleEvents(events,prefs,seen){
 if(!prefs?.enabled||!prefs.since)return [];
 return (events||[]).filter(e=>!seen.has(e.event_id)&&Date.parse(e.observed)>Date.parse(prefs.since)&&(prefs.importance!=='high'||e.importance==='High')&&(prefs.channel==='all'||e.channel===prefs.channel));
}
export async function showBrowserAlert(base,title,body,recordId,tag='gsi-test'){
 if(!('Notification' in globalThis)||Notification.permission!=='granted')throw new Error('Allow notifications in your browser first.');
 const url=base+(recordId?'details/?id='+encodeURIComponent(recordId):'notifications/');
 if('serviceWorker' in navigator){
  try{
   const registration=await navigator.serviceWorker.register(base+'notify-sw.js');
   await Promise.race([navigator.serviceWorker.ready,new Promise((_,reject)=>setTimeout(()=>reject(new Error('Service worker activation timed out')),5000))]);
   await registration.showNotification(title,{body,tag,data:{url},icon:base+'favicon.svg'});
   return;
  }catch(e){/* Desktop fallback if service worker is not available. */}
 }
 const notification=new Notification(title,{body,tag});
 notification.onclick=()=>{window.focus();location.href=url;notification.close()};
}
