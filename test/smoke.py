"""Browser smoke test. Uses simulated stations, so it needs no network.
Set CHROME to use an installed browser instead of Playwright's."""
import functools,io,os,random,threading,wave
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse,parse_qs
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
PAGE=(ROOT/'dist/index.html').as_uri()
random.seed(4)
C=[('Casablanca','MA',33.57,-7.59),('Nouakchott','MR',18.08,-15.97),('Paris','FR',48.85,2.35),('Berlin','DE',52.5,13.4),('Lagos','NG',6.5,3.4),('New York','US',40.7,-74),('Sao Paulo','BR',-23.5,-46.6),('Tokyo','JP',35.7,139.7),('Mumbai','IN',19,72.8),('Madrid','ES',40.4,-3.7),('Cairo','EG',30,31.2),('London','GB',51.5,-.1),('Sydney','AU',-33.8,151.2)]
S=[]
for i in range(12000):
  c=random.choice(C);sp=5
  S.append(dict(stationuuid=f'id{i}',name=(f'Radio {c[0]} {i}' if i!=1 else '<img src=x onerror=window.XSS=1> FM'),url='',url_resolved=('https://s.test/dead' if i%10==3 else 'http://s.test/ok.wav' if i%10==4 else 'https://s.test/ok.wav'),hls=0,homepage='https://x.test',favicon='',tags=random.choice(['jazz,soul','news,talk','pop']),countrycode=c[1],country=c[1],state=c[0],language='english',bitrate=128,clickcount=12000-i,geo_lat=c[2]+random.gauss(0,sp),geo_long=c[3]+random.gauss(0,sp)))
b=io.BytesIO();w=wave.open(b,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*8000*60);w.close()
def h(r):
  u=urlparse(r.request.url);q={k:v[0] for k,v in parse_qs(u.query).items()};H={'Access-Control-Allow-Origin':'*'}
  if u.scheme in('file','data','blob'):return r.continue_()
  if u.hostname=='site.test':
    n=ROOT/'dist'/(u.path.strip('/').split('/')[-1] if '.' in u.path else 'index.html');return r.fulfill(path=n) if n.exists() else r.fulfill(status=404)
  if u.hostname=='s.test':return r.fulfill(status=200,content_type='audio/wav',body=b.getvalue()) if 'ok' in u.path else r.abort()
  if 'radio-browser' not in u.hostname:return r.abort()
  if u.hostname.startswith('de1'):return r.abort() # exercise mirror fallback
  if 'search' in u.path:
    a=[s for s in S if (q.get('is_https')!='true' or s['url_resolved'].startswith('https:')) and q.get('name','').lower() in s['name'].lower() and q.get('tag','') in s['tags'] and q.get('countrycode',s['countrycode'])==s['countrycode']]
    o=int(q['offset']);return r.fulfill(json=a[o:o+int(q['limit'])],headers=H)
  if 'stats' in u.path:return r.fulfill(json={'stations':12000},headers=H)
  if 'countries' in u.path:return r.fulfill(json=[dict(name=c[1],iso_3166_1=c[1],stationcount=900) for c in C],headers=H)
  r.fulfill(json={},headers=H)
with sync_playwright() as p:
  br=p.chromium.launch(executable_path=os.environ.get('CHROME'),args=['--no-sandbox','--autoplay-policy=user-gesture-required'])
  pg=br.new_page(viewport=dict(width=1360,height=820));errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.route('**/*',h)
  pg.goto(PAGE);pg.wait_for_timeout(5000)
  T=lambda i:pg.inner_text('#'+i)
  print(T('count'),'|',pg.locator('#list li').count(),'countries',pg.locator('#country option').count(),'xss',pg.evaluate('window.XSS'))
  pg.click('#list li:nth-child(1) .row');pg.wait_for_timeout(1800);print('play:',T('name'),'|',T('where'),'|',pg.get_attribute('#go','aria-label'));assert T('where').startswith('Berlin')
  pg.click('#next');pg.click('#next');pg.wait_for_timeout(200);pg.click('#next');pg.wait_for_timeout(1500);print('dead:',T('name'),'|',T('where'));assert 'answering' in T('where')
  pg.mouse.click(*pg.evaluate("(()=>{const a=document.querySelector('aside').getBoundingClientRect(),f=document.querySelector('footer').getBoundingClientRect();return[(a.right+innerWidth)/2,f.top/2]})()"));pg.wait_for_timeout(2000);print('globe:',T('name'),'|',T('where'),'|',pg.inner_text('#list li:first-child'))
  pg.click('#love');pg.click('[data-t=fav]');print('fav',pg.locator('#list li .row').count())
  pg.keyboard.press('r');pg.wait_for_timeout(2500);print('lucky:',T('name'),'|',T('where'))
  pg.select_option('#country','JP');pg.fill('#q','tokyo');pg.wait_for_timeout(2200);print('search:',pg.inner_text('#list li:first-child'));assert 'Tokyo' in pg.inner_text('#list li:first-child')
  t=pg.evaluate("()=>new Promise(r=>{let n=0,t=performance.now();const f=()=>++n<40?requestAnimationFrame(f):r((performance.now()-t)/40);f()})");print('ms/frame',t)
  pg.reload();pg.wait_for_timeout(1500);print('cached map',pg.inner_text('#onmap'));assert 'on the globe' in pg.inner_text('#onmap')
  m=br.new_page(viewport=dict(width=390,height=844));m.on('pageerror',lambda e:errs.append(str(e)));m.route('**/*',h);m.goto(PAGE);m.wait_for_timeout(4000);m.click('#list li:nth-child(1) .row');m.wait_for_timeout(1500);print('mobile overflow',m.evaluate('document.documentElement.scrollWidth'))
  # Place names: on by default, L hides them, and the choice is remembered
  pg.click('h1');shot=lambda:(pg.wait_for_timeout(700),pg.evaluate("document.getElementById('globe').toDataURL().length"))[1]
  on=lambda:pg.get_attribute('#names','aria-pressed');assert on()=='true';a=shot();pg.keyboard.press('l');b_=shot();print('names on/off',a,b_);assert on()=='false' and a>b_
  pg.reload();pg.wait_for_timeout(500);assert on()=='false';pg.keyboard.press('l');assert on()=='true'
  # Phone: enough list rows, tabs stay put while scrolling, one launch screen matches
  mc=br.new_context(viewport=dict(width=393,height=852),device_scale_factor=3,is_mobile=True,has_touch=True);k=mc.new_page();k.on('pageerror',lambda e:errs.append(str(e)));k.route('**/*',h);k.goto(PAGE);k.wait_for_timeout(3500)
  assert k.inner_text('#name').startswith('Tap')
  k.evaluate("document.querySelector('aside').scrollTop=400");k.wait_for_timeout(200)
  q=k.evaluate("(()=>{const a=document.querySelector('aside').getBoundingClientRect(),n=document.getElementById('tabs').getBoundingClientRect();return[Math.round(n.top-a.top),[...document.querySelectorAll('#list li')].filter(l=>{const r=l.getBoundingClientRect();return r.top>=n.bottom-1&&r.bottom<=a.bottom+1}).length,[...document.querySelectorAll('[rel=apple-touch-startup-image]')].filter(l=>matchMedia(l.media).matches).map(l=>l.getAttribute('href'))]})()");print('phone: tabs at',q[0],'rows',q[1],q[2])
  assert q[0]<=1 and q[1]>=4 and q[2]==['splash-393-852-3.png']
  # Hosted over https: http-only stations are hidden. From disk they are listed.
  names="[...document.querySelectorAll('#list .row b')].map(b=>b.textContent)"
  pg.wait_for_timeout(500);assert any(n.endswith(' 4') for n in pg.evaluate(names)),'http station missing from disk version'
  w=br.new_context(service_workers='block').new_page();w.on('pageerror',lambda e:errs.append(str(e)));w.route('**/*',h);w.goto('https://site.test/globe-radio/');w.wait_for_timeout(4000)
  got=w.evaluate(names);print('hosted list',len(got),'map',w.evaluate("new Promise(r=>{const o=indexedDB.open('globe-radio');o.onsuccess=()=>{const q=o.result.transaction('kv').objectStore('kv').get('geo');q.onsuccess=()=>r(q.result.a.length+' stations, http: '+q.result.a.filter(s=>s.u.startsWith('http:')).length)}})"))
  assert len(got)==80 and not any(n.endswith('4') and n!='4' for n in got),'http station listed on https'
  # Installed: opens offline from the service worker
  srv=ThreadingHTTPServer(('127.0.0.1',0),functools.partial(SimpleHTTPRequestHandler,directory=str(ROOT/'dist')));threading.Thread(target=srv.serve_forever,daemon=True).start()
  c=br.new_context();o=c.new_page();o.on('pageerror',lambda e:errs.append(str(e)));o.goto(f'http://localhost:{srv.server_port}/')
  assert o.evaluate('Promise.race([navigator.serviceWorker.ready.then(()=>1),new Promise(r=>setTimeout(r,8000))])'),'service worker did not install';o.wait_for_timeout(800);print('install errors',c.new_cdp_session(o).send('Page.getInstallabilityErrors'),'caches',o.evaluate('caches.keys()'))
  srv.shutdown();srv.server_close();c.set_offline(True);o.reload();o.wait_for_timeout(2500);print('offline:',o.inner_text('h1'),'|',o.inner_text('#list'));assert 'connection' in o.inner_text('#list')
  print('errors',errs);assert not errs and pg.evaluate('window.XSS') is None;br.close()
