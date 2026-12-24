self.addEventListener('install',()=>self.skipWaiting());
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('notificationclick',e=>{
 e.notification.close();
 const url=new URL(e.notification.data?.url||'./',self.location.href);
 if(url.origin!==self.location.origin)return;
 e.waitUntil((async()=>{
  const all=await self.clients.matchAll({type:'window',includeUncontrolled:true});
  const existing=all.find(c=>new URL(c.url).origin===url.origin);
  if(existing){await existing.navigate(url.href);await existing.focus();}
  else await self.clients.openWindow(url.href);
 })());
});
