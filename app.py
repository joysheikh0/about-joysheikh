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
if not CLOUD:
    app.mount('/',StaticFiles(directory=BASE/'public'),name='assets')
