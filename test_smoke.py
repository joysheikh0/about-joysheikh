import os,tempfile,unittest,base64
from pathlib import Path
os.environ.update(ADMIN_PASSWORD='local-test-password-only',SESSION_SECRET='local-test-secret-only-32-characters',SQLITE_PATH=str(Path(tempfile.mkdtemp())/'test.sqlite3'),DATABASE_URL='')
from fastapi.testclient import TestClient
from app import app
class CMS(unittest.TestCase):
    def test_workflow(self):
        with TestClient(app) as c:
            for path in ['/','/blog/','/travel/','/projects/','/style.css','/profile.jpg','/admin','/sitemap.xml','/robots.txt','/health']:
                self.assertEqual(c.get(path).status_code,200,path)
            self.assertIn('google-site-verification',c.get('/').text)
            self.assertEqual(c.get('/api/admin/settings').status_code,401)
            self.assertEqual(c.post('/api/admin/login',json={'password':'bad'}).status_code,401)
            token=c.post('/api/admin/login',json={'password':os.environ['ADMIN_PASSWORD']}).json()['csrf']; h={'X-CSRF-Token':token}
            s=c.get('/api/admin/settings').json(); s['hero_title']='Test headline <script>bad</script>'
            self.assertEqual(c.put('/api/admin/settings',json=s).status_code,403)
            self.assertEqual(c.put('/api/admin/settings',json=s,headers=h).status_code,200)
            self.assertIn('&lt;script&gt;',c.get('/').text)
            for kind,category in [('blog','personal'),('travel','bangladesh'),('projects','web')]:
                raw={'title':'Test item','category':category,'body':'Test body','published':False}
                x=c.post('/api/admin/content/'+kind,json=raw,headers=h).json(); id=x['id']; url=x['url']; self.assertEqual(c.get(url).status_code,404)
                self.assertEqual(c.get('/api/content/'+kind).json(),[])
                raw['published']=True; self.assertEqual(c.put('/api/admin/content/'+kind+'/'+id,json=raw,headers=h).status_code,200)
                self.assertEqual(c.get(url).status_code,200); self.assertIn(url,c.get('/sitemap.xml').text)
                self.assertEqual(c.delete('/api/admin/content/'+kind+'/'+id,headers=h).status_code,200); self.assertEqual(c.get(url).status_code,404)
            image=base64.b64encode((Path(__file__).parent/'public'/'cover.jpg').read_bytes()).decode(); r=c.post('/api/admin/media',json={'data':image},headers=h); self.assertEqual(r.status_code,200,r.text); self.assertEqual(c.get(r.json()['url']).status_code,200)
            self.assertEqual(c.post('/api/admin/logout',headers=h).status_code,200); self.assertEqual(c.get('/api/admin/settings').status_code,401)
if __name__=='__main__':unittest.main()
