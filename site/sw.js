/* Kabuğu internetsiz açar. Şifreli paketleri y.js kendisi saklar; burada tutulmaz. */
const S='kabuk-5',F=['./','y.js','manifest.webmanifest','s180.png','s192.png','s512.png','m512.png'];
addEventListener('install',e=>e.waitUntil(caches.open(S).then(c=>c.addAll(F.map(u=>new Request(u,{cache:'reload'})))).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('kabuk-')&&x!==S).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{const r=e.request,u=new URL(r.url);if(r.method!=='GET'||u.origin!==location.origin)return;
  const kok=new URL('./',location.href).pathname,ad=u.pathname.slice(kok.length);
  if(r.mode==='navigate'||F.includes(ad))e.respondWith(caches.open(S).then(c=>c.match(r.mode==='navigate'?'./':ad)).then(x=>x||fetch(r)))});
