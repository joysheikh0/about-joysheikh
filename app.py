import os, json, sqlite3, secrets, hmac, re, time, io, base64, hashlib
from pathlib import Path
from contextlib import contextmanager
from urllib.parse import urlsplit
from html import escape
from uuid import uuid4
from xml.sax.saxutils import escape as xml_escape
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response, RedirectResponse
from fastapi.staticfiles import StaticFiles
from bs4 import BeautifulSoup
from itsdangerous import URLSafeTimedSerializer, BadSignature
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / '.env')
SITE = os.getenv('SITE_URL', 'https://about-joysheikh.vercel.app').rstrip('/')
DB = os.getenv('DATABASE_URL', '')
APP_PASSWORD = os.getenv('ADMIN_PASSWORD', '')
SECRET = os.getenv('SESSION_SECRET', '')
CLOUD = bool(os.getenv('VERCEL'))
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PAGES = {'home':'index.html', 'blog':'blog/index.html','travel':'travel/index.html','projects':'projects/index.html'}
CATEGORIES = {'blog':['personal','technology','travel'], 'travel':['bangladesh','international'], 'projects':['web','design','other']}
LISTS = {'focus':('.focus-grid','.focus-card',['.focus-icon','h3','p']), 'experience':('.experience-list','.experience-card',['.experience-year','h3','p']), 'updates':('.updates-list','.update-card',['span','h3','p'])}
# Text-only edits preserve the original CSS, classes and navigation.
FIELDS = {'name':('.profile-info h1',0),'subtitle':('.profile-info p',0),'hero_title':('#home h2',0),'hero_subtitle':('.hero-subtitle',0),'hero_intro':('#home .container > p',2),'tagline':('.hero-tagline',0),'about_title':('.about-content h2',0),'about_1':('.about-content > p',0),'about_2':('.about-content > p',1),'about_3':('.about-content > p',2),'footer':('.footer p',0)}

def template(page):
    return BeautifulSoup((BASE/'templates'/PAGES[page]).read_text(encoding='utf-8'), 'html.parser')

def norm(s): return ' '.join(s.split())

def default_settings():
    soup=template('home'); data={}
    for key,(sel,i) in FIELDS.items():
        nodes=soup.select(sel)
        if len(nodes)>i: data[key]=norm(nodes[i].get_text(' ',strip=True))
    for key,(parent,card,fields) in LISTS.items():
        data[key]=[[norm(n.select_one(f).get_text(' ',strip=True)) for f in fields] for n in soup.select(card)]
    for key,sel in [('profile_image','.profile-image img'),('about_image','.about-image img')]:
        data[key]='/'+soup.select_one(sel)['src'].lstrip('./')
    data['socials']=[{'url':a['href'],'label':a.select_one('small').get_text(strip=True)} for a in soup.select('.social-card')]
    data['contact_links']=[a['href'] for a in soup.select('#contactMenu a')]
    data['seo']={p:{'title':template(p).title.get_text(), 'description':template(p).select_one('meta[name=description]')['content']} for p in PAGES}
    return data

@contextmanager
def db():
    if DB:
        import psycopg
        conn=psycopg.connect(DB,connect_timeout=10)
    else:
        if CLOUD: raise HTTPException(503,'Persistent DATABASE_URL required on Vercel')
        conn=sqlite3.connect(os.getenv('SQLITE_PATH',str(BASE/'site.sqlite3')),timeout=15)
    try:
        conn.execute('CREATE TABLE IF NOT EXISTS cms_settings (id INTEGER PRIMARY KEY, payload TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS cms_entries (id TEXT PRIMARY KEY, kind TEXT NOT NULL, payload TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS cms_media (id TEXT PRIMARY KEY, payload TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS cms_login_attempts (key TEXT PRIMARY KEY, count INTEGER NOT NULL, expires INTEGER NOT NULL)')
        conn.commit()
        yield conn
        conn.commit()
    finally: conn.close()

def sql(c,query,args=()): return c.execute(query.replace('?', '%s') if DB else query,args)
def settings():
    with db() as c: row=sql(c,'SELECT payload FROM cms_settings WHERE id=1').fetchone()
    return json.loads(row[0]) if row else default_settings()
def entries(kind, all=False):
    with db() as c: rows=sql(c,'SELECT payload FROM cms_entries WHERE kind=?',(kind,)).fetchall()
    return sorted([x for r in rows if (x:=json.loads(r[0])) and (all or x.get('published'))],key=lambda x:(x.get('date',''),x['id']),reverse=True)

def textval(v,maxlen=5000):
    if not isinstance(v,str) or len(v)>maxlen: raise HTTPException(422,'Invalid text field')
    return v.strip()
def safe_url(v, optional=False, contact=False):
    v=textval(v,2048)
    if not v and optional: return ''
    if re.search(r'[\x00-\x20\\]',v): raise HTTPException(422,'Invalid URL')
    u=urlsplit(v)
    if (u.scheme=='https' and u.netloc and not u.username) or (not u.scheme and not u.netloc and v.startswith('/') and not v.startswith('//')) or (contact and u.scheme=='mailto' and u.path): return v
    raise HTTPException(422,'Use an HTTPS URL or a local /path')

def clean_entry(kind,raw,id):
    if not isinstance(raw,dict): raise HTTPException(422,'Expected object')
    x={k:textval(raw.get(k,''),limit) for k,limit in [('title',200),('description',2000),('body',30000),('date',30),('location',200),('category',50)]}
    if not x['title'] or x['category'] not in CATEGORIES[kind]: raise HTTPException(422,'Title and valid category required')
    x['image']=safe_url(raw.get('image') or '/cover.jpg')
    for k in ['demoUrl','githubUrl']: x[k]=safe_url(raw.get(k,''),True)
    tech=raw.get('technologies',[])
    if not isinstance(tech,list) or len(tech)>30: raise HTTPException(422,'Invalid technologies')
    x['technologies']=[textval(t,100) for t in tech]
    x.update(id=id,published=raw.get('published') is True,url=f'/{kind}/post/{id}/',detailsUrl=f'/{kind}/post/{id}/')
    return x

def auth_config():
    if len(APP_PASSWORD)<12 or len(SECRET)<32: raise HTTPException(503,'Set ADMIN_PASSWORD (12+ chars) and SESSION_SECRET (32+ chars)')
    return URLSafeTimedSerializer(SECRET,salt='portfolio-admin-v1')
def authorize(req,write=False):
    serializer=auth_config()
    try: token=serializer.loads(req.cookies.get('cms_session',''),max_age=3600)
    except BadSignature: raise HTTPException(401,'Please sign in')
    if write and not hmac.compare_digest(str(token.get('csrf','')),req.headers.get('x-csrf-token','')): raise HTTPException(403,'Invalid CSRF token')
    return token

@app.middleware('http')
async def headers(req,call_next):
    res=await call_next(req)
    res.headers['X-Content-Type-Options']='nosniff'
    res.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    if req.url.path.startswith(('/admin','/api/admin')):
        res.headers['Cache-Control']='no-store'; res.headers['X-Robots-Tag']='noindex, nofollow'; res.headers['X-Frame-Options']='DENY'
    return res

@app.post('/api/admin/login')
async def login(req:Request):
    serializer=auth_config(); raw=await req.json()
    key=hashlib.sha256((req.client.host if req.client else 'unknown').encode()).hexdigest(); now=int(time.time())
    with db() as c:
        sql(c,'DELETE FROM cms_login_attempts WHERE expires < ?',(now,))
        sql(c,'INSERT INTO cms_login_attempts(key,count,expires) VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET count=cms_login_attempts.count+1',(key,now+900))
        count=sql(c,'SELECT count FROM cms_login_attempts WHERE key=?',(key,)).fetchone()[0]
    if count>10: raise HTTPException(429,'Too many attempts. Try again later.')
    if not isinstance(raw,dict) or not hmac.compare_digest(str(raw.get('password','')).encode(),APP_PASSWORD.encode()): raise HTTPException(401,'Invalid password')
    with db() as c: sql(c,'DELETE FROM cms_login_attempts WHERE key=?',(key,))
    csrf=secrets.token_urlsafe(32); res=JSONResponse({'csrf':csrf})
    res.set_cookie('cms_session',serializer.dumps({'csrf':csrf}),httponly=True,secure=CLOUD or req.url.scheme=='https',samesite='strict',max_age=3600,path='/api/admin')
    return res
@app.get('/api/admin/session')
def session(req:Request): return authorize(req)
@app.post('/api/admin/logout')
def logout(req:Request):
    authorize(req,True); res=JSONResponse({'ok':True}); res.delete_cookie('cms_session',path='/api/admin'); return res
@app.get('/api/admin/settings')
def get_settings(req:Request): authorize(req); return settings()
@app.put('/api/admin/settings')
async def put_settings(req:Request):
    authorize(req,True); raw=await req.json(); old=settings()
    for k in FIELDS: old[k]=textval(raw.get(k,old.get(k,'')))
    for k in LISTS:
        rows=raw.get(k,old[k]);
        if not isinstance(rows,list) or len(rows)>100 or any(not isinstance(r,list) or len(r)!=3 for r in rows): raise HTTPException(422,'Invalid card list')
        old[k]=[[textval(v) for v in r] for r in rows]
    for k in ['profile_image','about_image']: old[k]=safe_url(raw.get(k,old[k]))
    socials=raw.get('socials',old['socials']); contacts=raw.get('contact_links',old['contact_links'])
    if not isinstance(socials,list) or len(socials)!=len(old['socials']) or not isinstance(contacts,list) or len(contacts)!=len(old['contact_links']): raise HTTPException(422,'Invalid links')
    old['socials']=[{'url':safe_url(r['url']),'label':textval(r['label'],200)} for r in socials]
    old['contact_links']=[safe_url(v,contact=True) for v in contacts]
    for p in PAGES:
        row=raw.get('seo',{}).get(p,old['seo'][p]); old['seo'][p]={k:textval(row[k],500) for k in ['title','description']}
    with db() as c: sql(c,'INSERT INTO cms_settings(id,payload) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload',(json.dumps(old),))
    return old

def check_kind(kind):
    if kind not in CATEGORIES: raise HTTPException(404)
@app.get('/api/content/{kind}')
def public_entries(kind:str): check_kind(kind); return entries(kind)
@app.get('/api/admin/content/{kind}')
def admin_entries(kind:str,req:Request): authorize(req); check_kind(kind); return entries(kind,True)
@app.post('/api/admin/content/{kind}')
async def create_entry(kind:str,req:Request):
    authorize(req,True); check_kind(kind); x=clean_entry(kind,await req.json(),uuid4().hex)
    with db() as c: sql(c,'INSERT INTO cms_entries(id,kind,payload) VALUES(?,?,?)',(x['id'],kind,json.dumps(x)))
    return x
@app.put('/api/admin/content/{kind}/{id}')
async def update_entry(kind:str,id:str,req:Request):
    authorize(req,True); check_kind(kind); x=clean_entry(kind,await req.json(),id)
    with db() as c:
        if not sql(c,'UPDATE cms_entries SET payload=? WHERE id=? AND kind=?',(json.dumps(x),id,kind)).rowcount: raise HTTPException(404)
    return x
@app.delete('/api/admin/content/{kind}/{id}')
def delete_entry(kind:str,id:str,req:Request):
    authorize(req,True); check_kind(kind)
    with db() as c: sql(c,'DELETE FROM cms_entries WHERE id=? AND kind=?',(id,kind))
    return {'ok':True}

@app.post('/api/admin/media')
async def upload_media(req:Request):
    authorize(req,True)
    from PIL import Image, ImageOps
    raw=await req.body()
    if len(raw)>2800000: raise HTTPException(413,'Image must be under 2 MB')
    try:
        data=base64.b64decode(json.loads(raw)['data'],validate=True)
        if len(data)>2000000: raise ValueError()
        with Image.open(io.BytesIO(data)) as img:
            if img.width*img.height>16000000: raise ValueError()
            img=ImageOps.exif_transpose(img).convert('RGB'); img.thumbnail((1600,1600))
            out=io.BytesIO(); img.save(out,format='JPEG',quality=85,optimize=True)
        payload=base64.b64encode(out.getvalue()).decode('ascii')
    except Exception: raise HTTPException(422,'Upload a valid image under 2 MB and 16 megapixels')
    id=uuid4().hex
    with db() as c: sql(c,'INSERT INTO cms_media(id,payload) VALUES(?,?)',(id,payload))
    return {'url':'/media/'+id+'.jpg'}
@app.get('/media/{id}.jpg')
def media(id:str):
    with db() as c: row=sql(c,'SELECT payload FROM cms_media WHERE id=?',(id,)).fetchone()
    if not row: raise HTTPException(404)
    return Response(base64.b64decode(row[0]),media_type='image/jpeg',headers={'Cache-Control':'public, max-age=86400'})

def render(page):
    soup=template(page); s=settings()
    # Original markup is left intact until a field is actually changed.
    defaults=default_settings()
    for key,(sel,i) in FIELDS.items():
        nodes=soup.select(sel)
        if len(nodes)>i and s.get(key)!=defaults.get(key): nodes[i].string=s[key]
    for key,sel in [('profile_image','.profile-image img'),('about_image','.about-image img')]:
        node=soup.select_one(sel)
        if node and s[key]!=defaults[key]: node['src']=s[key]
    for key,(parent,card,fields) in LISTS.items():
        container=soup.select_one(parent)
        if not container or s[key]==defaults[key]: continue
        original=container.select_one(card)
        if not original: continue
        fragment=str(original); container.clear()
        for row in s[key]:
            n=BeautifulSoup(fragment,'html.parser').select_one(card)
            for f,val in zip(fields,row): n.select_one(f).string=val
            container.append(n)
    for a,row in zip(soup.select('.social-card'),s['socials']):
        a['href']=row['url']; label=a.select_one('small')
        if label: label.string=row['label']
    for a,url in zip(soup.select('#contactMenu a'),s['contact_links']): a['href']=url
    seo=s['seo'][page]; soup.title.string=seo['title']
    for selector in ['meta[property="og:image"]','meta[name="twitter:image"]']:
        node=soup.select_one(selector)
        if node: node['content']=SITE+s['profile_image'] if s['profile_image'].startswith('/') else s['profile_image']
    if page=='home':
        node=soup.select_one('script[type="application/ld+json"]')
        if node:
            schema=json.loads(node.string); schema['name']=s['name']; schema['image']=SITE+s['profile_image'] if s['profile_image'].startswith('/') else s['profile_image']; schema['sameAs']=[r['url'] for r in s['socials']]; schema['url']=SITE+'/'; schema['@id']=SITE+'/#person'; node.string=json.dumps(schema,ensure_ascii=True).replace('<','\\u003c')
    for selector,value in [('meta[name=description]',seo['description']),('meta[property="og:title"]',seo['title']),('meta[property="og:description"]',seo['description']),('meta[name="twitter:title"]',seo['title']),('meta[name="twitter:description"]',seo['description'])]:
        node=soup.select_one(selector)
        if node: node['content']=value
    for selector,attr in [('link[rel=canonical]','href'),('meta[property="og:url"]','content')]:
        node=soup.select_one(selector)
        if node: node[attr]=SITE+('/' if page=='home' else '/'+page+'/')
    return str(soup)

@app.get('/',response_class=HTMLResponse)
def home(): return render('home')
@app.get('/index.html')
def home_old(): return RedirectResponse('/',301)
@app.get('/{kind}/',response_class=HTMLResponse)
def section(kind:str):
    if kind=='admin': return RedirectResponse('/admin',307)
    if kind not in CATEGORIES: raise HTTPException(404)
    return render(kind)
@app.get('/{kind}/index.html')
def section_old(kind:str): check_kind(kind); return RedirectResponse('/'+kind+'/',301)
@app.get('/{kind}/post/{id}/',response_class=HTMLResponse)
def detail(kind:str,id:str):
    check_kind(kind); x=next((r for r in entries(kind) if r['id']==id),None)
    if not x: raise HTTPException(404)
    title=escape(x['title']); desc=escape(x['description']); body=''.join('<p>'+escape(p)+'</p>' for p in x['body'].splitlines() if p.strip())
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><meta name="description" content="{desc}"><link rel="canonical" href="{escape(SITE+x["url"])}"><link rel="stylesheet" href="/style.css"></head><body><main><section class="section"><div class="container"><a href="/{kind}/">← Back</a><h1>{title}</h1><p>{desc}</p><img style="max-width:100%;height:auto" src="{escape(x["image"])}" alt="{title}">{body}</div></section></main></body></html>'
@app.get('/sitemap.xml')
def sitemap():
    paths=['/','/blog/','/travel/','/projects/']+[x['url'] for k in CATEGORIES for x in entries(k)]
    return Response('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join('<url><loc>'+xml_escape(SITE+p)+'</loc></url>' for p in paths)+'</urlset>',media_type='application/xml')
@app.get('/robots.txt')
def robots(): return Response(f'User-agent: *\nAllow: /\nDisallow: /admin\nDisallow: /api/admin\nSitemap: {SITE}/sitemap.xml\n',media_type='text/plain')
@app.get('/admin',response_class=HTMLResponse)
def admin(): return (BASE/'templates'/'admin.html').read_text(encoding='utf-8')
@app.get('/health')
def health():
    with db() as c: sql(c,'SELECT 1').fetchone()
    return {'ok':True}
# Vercel serves public/ through its CDN; mount only for local development.
if not CLOUD:
    app.mount('/', StaticFiles(directory=BASE/'public'), name='assets')
