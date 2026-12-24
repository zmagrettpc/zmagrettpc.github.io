/* Kabuk: şifreli paketleri indirir, denetler, telefonda saklar ve açar.
   liste.json -> {n:sıra, s:tuz, k:kod paketi, a:[içerik paketleri]}; her paket d/<sha256> adıyla durur. */
(()=>{
'use strict';
const $=i=>document.getElementById(i),DEPO='paket',K='kurulu',TUR=600000;
const LS={al(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}},yaz(k,v){try{v==null?localStorage.removeItem(k):localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
const goster=(...a)=>{$('k').hidden=!a.length;for(const x of['k1','k2','k3'])$(x).hidden=!a.includes(x)};
const uyari=t=>{$('uyari').textContent=t||''};
const onaltilik=b=>[...new Uint8Array(b)].map(x=>x.toString(16).padStart(2,'0')).join('');

/* ---- anahtar: koddan bir kez türetilir, dışarı verilemez biçimde saklanır ---- */
const ambar=is=>new Promise((ol,red)=>{const r=indexedDB.open('kasa',1);r.onupgradeneeded=()=>r.result.createObjectStore('a');r.onerror=()=>red(r.error);
  r.onsuccess=()=>{const t=r.result.transaction('a','readwrite'),q=is(t.objectStore('a'));t.oncomplete=()=>{r.result.close();ol(q.result)};t.onerror=t.onabort=()=>{r.result.close();red(t.error)}}});
async function turet(kod,tuz){
  const h=await crypto.subtle.importKey('raw',new TextEncoder().encode(kod),'PBKDF2',false,['deriveKey']);
  return crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:Uint8Array.from(atob(tuz),c=>c.charCodeAt(0)),iterations:TUR},h,{name:'AES-GCM',length:256},false,['decrypt'])}
async function coz(b,a){const u=new Uint8Array(b);return JSON.parse(new TextDecoder().decode(await crypto.subtle.decrypt({name:'AES-GCM',iv:u.subarray(0,12)},a,u.subarray(12))))}

/* ---- depo ---- */
const yol=h=>new URL('d/'+h,location.href.split(/[?#]/)[0]).href;
const kuruluOku=async()=>{const r=await(await caches.open(DEPO)).match(yol(K));return r?r.json():null};
const kuruluYaz=async v=>(await caches.open(DEPO)).put(yol(K),new Response(JSON.stringify(v)));
/* telefon bir paketi silmişse internetten yeniden alır */
async function paket(h,a){const c=await caches.open(DEPO);let r=await c.match(yol(h));if(!r){await indir(h,a);r=await c.match(yol(h))}return coz(await r.arrayBuffer(),a)}
const listeAl=async()=>{const r=await fetch('liste.json?'+Date.now(),{cache:'no-store'});if(!r.ok)throw Error('liste '+r.status);const l=await r.json();if(!l.s||!l.k||!Array.isArray(l.a))throw Error('liste bozuk');return l};
/* indir, özetini karşılaştır, şifresini çöz; ancak ondan sonra depoya koy */
async function indir(h,a){
  const c=await caches.open(DEPO);if(await c.match(yol(h)))return;
  const r=await fetch('d/'+h,{cache:'no-store'});if(!r.ok)throw Error('indirme '+r.status);
  const b=await r.arrayBuffer();if(onaltilik(await crypto.subtle.digest('SHA-256',b))!==h)throw Error('eksik indi');
  await coz(b,a);await c.put(yol(h),new Response(b))}
async function temizle(v){const c=await caches.open(DEPO),t=new Set([K,v.k,...v.a,...(v.eski?[v.eski.k,...v.eski.a]:[])].map(yol));for(const q of await c.keys())if(!t.has(q.url))await c.delete(q)}

/* ---- açılış ---- */
let anahtar=null,kurulu=null,app=null,bekleyen=false,yenileniyor=false,gizlendi=0;
async function baslat(){
  /* yeni kod iki kez üst üste açılamadıysa bir önceki sürüme dönülür */
  const s=LS.al('acilis');
  if(s&&s.k===kurulu.k&&s.n>=2&&kurulu.eski){const kotu=[...(kurulu.kotu||[]),kurulu.k];kurulu={...kurulu.eski,kotu};await kuruluYaz(kurulu);LS.yaz('acilis',null)}
  LS.yaz('acilis',{k:kurulu.k,n:s&&s.k===kurulu.k?s.n+1:1});
  const kod=await paket(kurulu.k,anahtar);
  window.KABUK={aylar:()=>Promise.all(kurulu.a.map(h=>paket(h,anahtar)))};
  const st=document.createElement('style');st.textContent=kod.css;document.head.append(st);
  const y=document.createElement('div');y.innerHTML=kod.html;document.body.append(y);
  const sc=document.createElement('script');sc.textContent=kod.js;document.body.append(sc);
  app=window.KABUK.app;if(!app||!(await app.hazir))throw Error('açılamadı');
  LS.yaz('acilis',null);goster();uyari();
}
async function guvenliBaslat(){
  try{await baslat()}catch(e){console.error(e);
    if(kurulu.eski){LS.yaz('acilis',{k:kurulu.k,n:9});if(!LS.al('dondu')){LS.yaz('dondu',1);location.reload();return}}
    LS.yaz('dondu',null);goster('k3');uyari('Takvim açılamadı.');$('yeniden').hidden=false;$('yeniden').onclick=()=>location.reload();return}
  LS.yaz('dondu',null);temizle(kurulu).catch(()=>{});yenile();
}

/* ---- kendiliğinden yenilenme: her açılışta, ekrana her dönüşte, internet gelince ---- */
async function yenile(){
  if(yenileniyor||!app||navigator.onLine===false)return;yenileniyor=true;   /* internet yokken sunucuya bakılmaz: iPad uyarı penceresi açıyordu */
  try{
    const l=await listeAl();
    if(l.n>(kurulu.n||0)&&l.s===kurulu.s&&!(kurulu.kotu||[]).includes(l.k)){
      for(const h of[l.k,...l.a])await indir(h,anahtar);
      const once=kurulu,ek=l.k===once.k&&once.a.every((h,i)=>l.a[i]===h);
      kurulu={n:l.n,s:l.s,k:l.k,a:l.a,kotu:once.kotu,eski:l.k===once.k?once.eski:{n:once.n,s:once.s,k:once.k,a:once.a}};
      await kuruluYaz(kurulu);
      if(ek)for(const h of l.a.slice(once.a.length))app.ekle(await paket(h,anahtar));else bekleyen=true;
    }
  }catch(e){/* internet yok ya da yarım kaldı: eldekiyle sürer, sonra yeniden dener */}
  yenileniyor=false;
}
addEventListener('online',yenile);
document.addEventListener('visibilitychange',()=>{if(document.hidden){gizlendi=Date.now();return}
  if(bekleyen&&app&&app.durum().mod==='duvar'&&!app.durum().mesgul&&Date.now()-gizlendi>1500){location.reload();return}yenile()});
setInterval(yenile,6*36e5);

/* ---- ilk kurulum ---- */
async function kur(){
  const kod=$('kod').value.toUpperCase().replace(/[^A-Z0-9]/g,'');if(!kod){uyari('Kodu yaz ya da yapıştır.');return}
  $('tamam').disabled=true;uyari();goster('k3');let l;
  try{l=await listeAl()}catch(e){$('tamam').disabled=false;goster('k2');uyari('İnternete bağlanılamadı. Bağlantıyı denetleyip yeniden dene.');return}
  try{
    const a=await turet(kod,l.s);
    try{await indir(l.k,a)}catch(e){if(e.name==='OperationError'){goster('k2');uyari('Kod tutmadı. Yeniden dene.');$('tamam').disabled=false;return}throw e}
    for(const h of l.a)await indir(h,a);
    await ambar(s=>s.put(a,'anahtar'));kurulu={n:l.n,s:l.s,k:l.k,a:l.a};await kuruluYaz(kurulu);anahtar=a;
    if(navigator.storage&&navigator.storage.persist)navigator.storage.persist().catch(()=>{});
    if(navigator.serviceWorker)await Promise.race([navigator.serviceWorker.ready,new Promise(r=>setTimeout(r,8000))]);
  }catch(e){console.error(e);$('tamam').disabled=false;goster('k2');uyari('Yapraklar inemedi. Yeniden dene.');return}
  await guvenliBaslat();
}
$('tamam').onclick=kur;$('kod').addEventListener('keydown',e=>{if(e.key==='Enter')kur()});
let istem=null;addEventListener('beforeinstallprompt',e=>{e.preventDefault();istem=e;$('kur').hidden=false;$('nasil').hidden=true});
$('kur').onclick=async()=>{if(istem){istem.prompt();await istem.userChoice;istem=null;$('kur').hidden=true}};
$('burada').onclick=()=>goster('k2');
(async()=>{
  if('serviceWorker'in navigator&&!(navigator.onLine===false&&navigator.serviceWorker.controller))navigator.serviceWorker.register('sw.js').catch(e=>console.error(e));
  try{[anahtar,kurulu]=await Promise.all([ambar(s=>s.get('anahtar')),kuruluOku()])}catch(e){console.error(e)}
  if(anahtar&&kurulu){await guvenliBaslat();return}
  const tek=matchMedia('(display-mode:standalone),(display-mode:fullscreen)').matches||navigator.standalone;
  $('nasil').textContent=/Android/.test(navigator.userAgent)?'Sağ üstteki üç noktaya, sonra “Ana ekrana ekle”ye dokun.':'Paylaş düğmesine (yukarı oklu kare), sonra “Ana Ekrana Ekle”ye dokun. Takvimi oradaki simgesinden aç.';
  goster(tek?'k2':'k1');
})();
})();
