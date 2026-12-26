# Sanal Android telefonda dokunma, yirtma, donme, geri tusu, internetsiz acilis, gun degisimi ve ana ekrana kurulum denemesi.
import subprocess as sp,sys,time,json,urllib.request,os,re,traceback
import websocket
API=sys.argv[1];C=f'sonuc/{API}/';os.makedirs(C,exist_ok=True);S=[];LOG=open(C+'rapor.txt','w')
def yaz(*a):print(*a,flush=True);print(*a,file=LOG,flush=True)
def ok(ad,x,ek=''):S.append(bool(x));yaz('  tamam ' if x else '  SORUN ',ad,ek)
def sh(*a,t=60):
    try:return sp.run(['adb',*a],capture_output=True,text=True,timeout=t).stdout.strip()
    except sp.TimeoutExpired:return 'ZAMAN'
def adb(k,t=60):return sh('shell',k,t=t)
def foto(ad):
    b=sp.run(['adb','exec-out','screencap','-p'],capture_output=True,timeout=60).stdout;open(C+ad+'.png','wb').write(b)
class Sekme:
    def __init__(s,ara,sure=60):
        sh('forward','tcp:9222','localabstract:chrome_devtools_remote');son=None
        for _ in range(sure):
            try:
                L=json.load(urllib.request.urlopen('http://localhost:9222/json',timeout=5));u=[x for x in L if x.get('type')=='page' and ara in x['url']]
                if u:s.w=websocket.create_connection(u[0]['webSocketDebuggerUrl'],timeout=40,suppress_origin=True);s.n=0;return
                son=[x.get('url') for x in L]
            except Exception as e:son=repr(e)
            time.sleep(1)
        raise Exception('sekme yok '+str(son))
    def ev(s,k):
        s.n+=1;s.w.send(json.dumps(dict(id=s.n,method='Runtime.evaluate',params=dict(expression=k,awaitPromise=True,returnByValue=True))))
        while True:
            m=json.loads(s.w.recv())
            if m.get('id')==s.n:
                r=m['result']
                if 'exceptionDetails' in r:raise Exception(str(r['exceptionDetails'])[:300])
                return r['result'].get('value')
    def bek(s,k,sure=30):
        for _ in range(sure*4):
            try:
                if s.ev(k):return True
            except Exception as e:s.h=e
            time.sleep(.25)
        return False
D='window.KABUK.app.durum()'
def olc(g):   # sayfanin ekrandaki yeri: gercek bir dokunusla olculur
    g.ev("window.__p=null;addEventListener('pointerdown',e=>{window.__p=[e.clientX,e.clientY];e.stopImmediatePropagation();e.preventDefault()},{capture:true,once:true});addEventListener('pointerup',e=>e.stopImmediatePropagation(),{capture:true,once:true});addEventListener('click',e=>{e.stopImmediatePropagation();e.preventDefault()},{capture:true,once:true})||1")
    adb('input tap 1000 1900');time.sleep(1);p=g.ev('window.__p');o=g.ev('devicePixelRatio');return 1000-p[0]*o,1900-p[1]*o,o
def yer(g,m,x,y):
    r=g.ev('(()=>{const r=telefon.getBoundingClientRect();return[r.left,r.top,r.width/411]})()');return round(m[0]+(r[0]+x*r[2])*m[2]),round(m[1]+(r[1]+y*r[2])*m[2])
def sakin(g):time.sleep(.3);return g.bek('!'+D+'.mesgul',12)
def dokun(g,m,x,y):a=yer(g,m,x,y);adb('input tap %d %d'%a);sakin(g)
def cek(g,m,x=300,y0=480,y1=800,ms=350):a,b=yer(g,m,x,y0),yer(g,m,x,y1);adb('input swipe %d %d %d %d %d'%(*a,*b,ms));sakin(g)
def ac(u):adb(f"am start -W -n com.android.chrome/com.google.android.apps.chrome.Main -a android.intent.action.VIEW -d '{u}'")
def dugme(*ad):   # ekrandaki sistem dugmesini adiyla bulup dokunur
    for _ in range(8):
        adb('uiautomator dump /sdcard/u.xml');x=adb('cat /sdcard/u.xml')
        for a in ad:
            m=re.search(r'<node[^>]*(?:text|content-desc)="'+a+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',x)
            if m:v=list(map(int,m.groups()));adb('input tap %d %d'%((v[0]+v[2])//2,(v[1]+v[3])//2));return x[m.start():].split('text="')[1].split('"')[0] or a
        time.sleep(2)
    yaz('   bulunamadi; ekrandakiler:',re.findall(r'text="([^"]{2,40})"',x)[:20]);return None
def kimlik(i):
    for _ in range(8):
        adb('uiautomator dump /sdcard/u.xml');m=re.search(r'resource-id="[^"]*'+i+r'"[^>]*bounds="\[(\d+),(\d+)\]\[(\d+),(\d+)\]"',adb('cat /sdcard/u.xml'))
        if m:v=list(map(int,m.groups()));adb('input tap %d %d'%((v[0]+v[2])//2,(v[1]+v[3])//2));return i
        time.sleep(2)
def yuzey():return adb("dumpsys window | grep -E 'mCurrentFocus|mFocusedApp' | head -2")
def hazirla():
    sh('root');time.sleep(3);sh('wait-for-device')
    adb('settings put global hide_error_dialogs 1');adb('setprop persist.sys.locale tr-TR');adb('stop');time.sleep(3);adb('start');time.sleep(8)
    for _ in range(60):
        if adb('getprop sys.boot_completed')=='1' and 'package:' in adb('pm list packages android'):break
        time.sleep(2)
    time.sleep(35);sh('root');time.sleep(2);adb('input keyevent 82');adb('wm size 1080x2400');adb('wm density 480');adb('setprop persist.sys.timezone Europe/Istanbul');adb('settings put system screen_off_timeout 1800000')
    adb("cmd overlay enable com.android.internal.display.cutout.emulation.hole")
    adb("echo 'chrome --disable-fre --no-default-browser-check --no-first-run' > /data/local/tmp/chrome-command-line");adb('am set-debug-app --persistent com.android.chrome')
    adb('pm grant com.android.chrome android.permission.POST_NOTIFICATIONS')
    yaz('dil',adb('getprop persist.sys.locale'));yaz('Android',adb('getprop ro.build.version.release'),'Chrome',adb('dumpsys package com.android.chrome | grep versionName | head -1').strip(),'saat',adb('date'))
def bolum(f):
    try:f()
    except Exception:S.append(False);yaz('  SORUN ',f.__name__,'yarida kaldi:',traceback.format_exc()[-700:]);foto('hata_'+f.__name__)
def tarayici():
    yaz('1. Tarayicida acilis ve dokunma');srv=sp.Popen([sys.executable,'-m','http.server','8080','-d','site'],stdout=sp.DEVNULL,stderr=sp.DEVNULL);sh('reverse','tcp:8080','tcp:8080')
    ac('http://localhost:8080/');g=Sekme('localhost:8080');ok('ilk ekran',g.bek('!!document.getElementById("k1")&&!document.getElementById("k").hidden'));time.sleep(2);foto('01_ilk')
    yaz('   pencere',g.ev('[innerWidth,innerHeight,devicePixelRatio,navigator.userAgent].join(" ")'))
    g.ev("document.getElementById('burada').click()");g.ev("document.getElementById('kod').value='SAHTE-DENE-2345';document.getElementById('tamam').click()")
    ok('kod kabul edildi, takvim acildi',g.bek('(async()=>!!(window.KABUK&&window.KABUK.app)&&await window.KABUK.app.hazir&&document.getElementById("k").hidden)()',60));time.sleep(1);foto('02_kapak')
    m=olc(g);yaz('   olcu',m);b=g.ev(D);yaz('   bugun',b)
    for _ in range(3):cek(g,m)
    ok('uc yirtis: kapak ve iki yaprak',g.ev(D)['ust']==3,g.ev(D)['ust']);foto('03_yirtildi')
    a,z=yer(g,m,300,480),yer(g,m,300,640);p=sp.Popen(['adb','shell','input swipe %d %d %d %d 2500'%(*a,*z)]);time.sleep(2);foto('04_yirtarken');p.wait();sakin(g);yaz('   yavas yarim cekis sonrasi',g.ev(D)['ust'])
    while g.ev(D)['ust']<b['bugun']:
        u=g.ev(D)['ust'];cek(g,m)
        if g.ev(D)['ust']==u:break
    ok('bugune gelindi',g.ev(D)['ust']==b['bugun'],g.ev(D)['ust']);cek(g,m);ok('bugunun yapragi yirtilmaz',g.ev(D)['ust']==b['bugun'],g.ev("document.getElementById('ipucu').textContent"));foto('05_bugun')
    dokun(g,m,200,350);ok('dokununca arka yuz',g.ev(D)['mod']=='arka');time.sleep(4);foto('06_arka')
    adb('input keyevent 4');sakin(g);time.sleep(1);ok('geri tusu on yuze doner',g.ev(D)['mod']=='duvar',g.ev(D)['mod'])
    dokun(g,m,200,860);ok('yirtilan yapraklar acilir',g.ev(D)['mod']=='arsiv',g.ev(D)['mod']);foto('07_arsiv');adb('input keyevent 4');sakin(g);time.sleep(1);ok('geri tusu duvara doner',g.ev(D)['mod']=='duvar',g.ev(D)['mod'])
    for _ in range(6):adb('input tap %d %d'%yer(g,m,200,350))
    sakin(g);time.sleep(1.5);sakin(g);ok('hizli dokunuslar bozmaz',g.ev(D)['mod'] in('duvar','arka') and g.ev(D)['ust']==b['bugun'],g.ev(D)['mod'])
    if g.ev(D)['mod']=='arka':adb('input keyevent 4');sakin(g)
    u=g.ev(D)['ust']
    adb('input keyevent 3');time.sleep(3);adb('am force-stop com.android.chrome');time.sleep(2);ac('http://localhost:8080/');g=Sekme('localhost:8080')
    ok('gunluk kullanim: ana ekrana donup kapatinca yerini hatirlar',g.bek('(async()=>!!(window.KABUK&&window.KABUK.app)&&await window.KABUK.app.hazir&&document.getElementById("k").hidden)()',40) and g.ev(D)['ust']==u,g.ev(D)['ust'])
    yaz('2. Internetsiz');srv.kill();sh('reverse','--remove-all');adb('svc wifi disable');adb('svc data disable');time.sleep(3);adb('input keyevent 3');time.sleep(2);adb('am force-stop com.android.chrome');time.sleep(2)
    ac('http://localhost:8080/');g=Sekme('localhost:8080');ok('internetsiz ve sunucusuz acildi, yerini hatirladi',g.bek('(async()=>!!(window.KABUK&&window.KABUK.app)&&await window.KABUK.app.hazir&&document.getElementById("k").hidden)()',40) and g.ev(D)['ust']==u);time.sleep(1);foto('08_internetsiz')
    yaz('3. Gun degisimi');adb('settings put global auto_time 0');adb('date 122723592026.40');time.sleep(2);yaz('   saat',adb('date'),'bugun',g.ev(D)['bugun'])
    n=g.ev(D)['bugun'];ok('gece yarisindan once',n==7);time.sleep(55);ok('gece yarisi gun ilerledi',g.ev(D)['bugun']==n+1,g.ev(D)['bugun'])
    m=olc(g)
    for _ in range(9):
        if g.ev(D)['ust']<n+1:cek(g,m)
    ok('yeni gunun yapragina gecildi',g.ev(D)['ust']==n+1,g.ev(D)['ust']);foto('09_yenigun')
    g.ev('window.KABUK.app.kur({ust:1})');time.sleep(1);g.ev('window.KABUK.app.kur({ust:2})');cek(g,m);w=g.ev(D)['ust'];adb('am force-stop com.android.chrome');time.sleep(2);ac('http://localhost:8080/');g=Sekme('localhost:8080');g.bek('(async()=>!!(window.KABUK&&window.KABUK.app)&&await window.KABUK.app.hazir&&document.getElementById("k").hidden)()',40);v=g.ev(D)['ust'];ok('sert kapatma: yirttiktan hemen sonra kapatilinca hatirlar',v==w,(w,v))
    adb('settings put global auto_time 1');adb('svc wifi enable');adb('svc data enable');time.sleep(12)
def kurulum(u,ad,ara):
    adb('am force-stop com.android.chrome');ac(u);g=Sekme(ara);g.bek('!!document.getElementById("k1")');ip=g.bek('!document.getElementById("kur").hidden',25);yaz('   kur dugmesi cikti:',ip,'|',g.ev('document.getElementById("nasil").textContent'));foto(ad+'1')
    if ip:
        m=olc(g);r=g.ev('(()=>{const r=document.getElementById("kur").getBoundingClientRect();return[r.left+r.width/2,r.top+r.height/2]})()');adb('input tap %d %d'%(m[0]+r[0]*m[2],m[1]+r[1]*m[2]))
    else:kimlik('menu_button');time.sleep(1);foto(ad+'menu');yaz('   menu',dugme('Uygulamay[^"]* y[^"]*kle','Ana ekrana ekle','Install app'))
    time.sleep(3);foto(ad+'2');yaz('   onay',dugme('Y[^"]?kle','Ekle','Install'));time.sleep(3);foto(ad+'2b')
    x=dugme('Ana ekrana ekle','Otomatik[^"]*','Ekle','Add to home screen') if not adb('pm list packages | grep webapk') else '-';yaz('   ikinci onay',x)
    for _ in range(12):
        w=adb('pm list packages | grep webapk')
        if w:break
        time.sleep(3)
    yaz('   kurulan paket',w);adb('input keyevent 3');time.sleep(3);foto(ad+'3_anaekran')
    if w:adb('monkey -p %s -c android.intent.category.LAUNCHER 1'%w.split(':')[1].split()[0])
    else:yaz('   simge',dugme('Takvim'))
    time.sleep(7);foto(ad+'4_acildi');yaz('   tam ekran uyarisi',dugme('Anlad[^"]*','Tamam','Got it'));time.sleep(2);foto(ad+'5_uyarisiz');yaz('   on planda',yuzey());return w
def canli():
    yaz('4. Ana ekrana kurulum (yayindaki sahte deneme)');kurulum('https://zmagrettpc.github.io/','20_','zmagrettpc');g=Sekme('zmagrettpc');k=g.ev('[matchMedia("(display-mode:fullscreen)").matches,matchMedia("(display-mode:standalone)").matches,innerWidth,innerHeight].join(" ")');yaz('   kip',k)
    ok('uygulama gibi, adres cubugu olmadan acildi',k.startswith('true') or ' true ' in k);ok('kod ekrani geldi',g.ev('!document.getElementById("k2").hidden'))
def tamekran():
    yaz('5. Yapraklar tam ekranda (yerel sahte paket)');sp.Popen([sys.executable,'-m','http.server','8080','-d','site'],stdout=sp.DEVNULL,stderr=sp.DEVNULL);sh('reverse','tcp:8080','tcp:8080')
    adb('pm clear com.android.chrome');adb('pm grant com.android.chrome android.permission.POST_NOTIFICATIONS');kurulum('http://localhost:8080/','30_','localhost:8080');g=Sekme('localhost:8080')
    yaz('   kip',g.ev('[matchMedia("(display-mode:fullscreen)").matches,matchMedia("(display-mode:standalone)").matches,innerWidth,innerHeight].join(" ")'))
    if g.ev('!!document.getElementById("k")&&document.getElementById("k2").hidden'):g.ev("document.getElementById('burada').click()")
    g.ev("document.getElementById('kod').value='SAHTE-DENE-2345';document.getElementById('tamam').click()");ok('takvim acildi',g.bek('(async()=>!!(window.KABUK&&window.KABUK.app)&&await window.KABUK.app.hazir&&document.getElementById("k").hidden)()',60));m=olc(g)
    for _ in range(4):cek(g,m)
    time.sleep(1);foto('31_tamekran_on');dokun(g,m,200,350);x=g.ev(D)['mod'];ok('tam ekranda dokununca arka yuz',x=='arka',x);time.sleep(4);foto('32_tamekran_arka');yaz('   olcu',m,g.ev('JSON.stringify([innerWidth,innerHeight,telefon.getBoundingClientRect()])'))
    adb('input keyevent 4');sakin(g);time.sleep(1);ok('tam ekranda geri tusu',g.ev(D)['mod']=='duvar')
hazirla()
for f in[x for x in(tarayici,canli,tamekran) if x.__name__ in os.environ.get('BOLUM','tarayici canli tamekran')]:bolum(f)
yaz('SONUC',sum(S),'/',len(S))
