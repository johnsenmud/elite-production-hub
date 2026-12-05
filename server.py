import os, json, sqlite3, secrets, hashlib, hmac, time, mimetypes
from contextlib import contextmanager
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from http.cookies import SimpleCookie
from pathlib import Path
ROOT=Path(__file__).parent; DB=Path(os.environ.get('ELITE_DB',str(ROOT/'elite.db'))); PORT=int(os.environ.get('PORT','8080'))
DB.parent.mkdir(parents=True, exist_ok=True)
@contextmanager
def conn():
 c=sqlite3.connect(DB, timeout=30)
 c.row_factory=sqlite3.Row
 c.execute('PRAGMA busy_timeout=30000')
 try:
  yield c
  c.commit()
 except:
  c.rollback()
  raise
 finally:
  c.close()
def init():
 with conn() as c:
  c.execute('PRAGMA journal_mode=WAL')
  c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,salt TEXT NOT NULL,hash TEXT NOT NULL,role TEXT NOT NULL);CREATE TABLE IF NOT EXISTS sessions(tokenhash TEXT PRIMARY KEY,user_id INTEGER NOT NULL,expires INTEGER NOT NULL);CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY,client TEXT NOT NULL,product TEXT NOT NULL,qty INTEGER NOT NULL DEFAULT 1,assignee INTEGER,deadline TEXT,status TEXT NOT NULL DEFAULT 'Received',notes TEXT DEFAULT '',updated_at INTEGER NOT NULL,updated_by INTEGER,created_at INTEGER NOT NULL);CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY,order_id INTEGER NOT NULL,user_id INTEGER,description TEXT NOT NULL,created_at INTEGER NOT NULL);''')
def hashpass(p,s):return hashlib.scrypt(p.encode(),salt=bytes.fromhex(s),n=16384,r=8,p=1).hex()
def obj(row):return dict(row) if row else None
class H(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,status=200,data=None,cookie=None):
  body=json.dumps(data if data is not None else {}).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; connect-src 'self'");
  if cookie:self.send_header('Set-Cookie',cookie)
  self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def readbody(self):
  if int(self.headers.get('Content-Length','0'))>100000:return None
  try:return json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
  except:return None
 def user(self):
  cookies=SimpleCookie()
  try:cookies.load(self.headers.get('Cookie',''))
  except:return None
  token=cookies.get('elite_session')
  if not token:return None
  with conn() as c:return obj(c.execute('SELECT users.id,users.name,users.email,users.role FROM sessions JOIN users ON users.id=sessions.user_id WHERE tokenhash=? AND expires>?',(hashlib.sha256(token.value.encode()).hexdigest(),int(time.time()))).fetchone())
 def do_GET(self):
  p=urlparse(self.path).path
  if p=='/':p='/index.html'
  if p in ['/index.html','/app.js','/style.css']:
   f=ROOT/p.lstrip('/');data=f.read_bytes();self.send_response(200);self.send_header('Content-Type',mimetypes.guess_type(str(f))[0] or 'text/plain');self.send_header('Content-Length',str(len(data)));self.send_header('Cache-Control','no-cache');self.end_headers();self.wfile.write(data);return
  if p=='/api/setup':
   with conn() as c:n=c.execute('SELECT count(*) FROM users').fetchone()[0]
   return self.send(data={'needsSetup':n==0})
  u=self.user()
  if not u:return self.send(401,{'error':'Sign in required'})
  if p=='/api/me':return self.send(data=u)
  if p=='/api/users':
   with conn() as c:rows=c.execute('SELECT id,name,role FROM users ORDER BY name').fetchall()
   return self.send(data=[dict(x) for x in rows])
  if p=='/api/orders':
   with conn() as c:rows=c.execute('SELECT orders.*,users.name AS assignee_name FROM orders LEFT JOIN users ON users.id=orders.assignee ORDER BY CASE WHEN orders.status IN (\'Collected\',\'Delivered\') THEN 1 ELSE 0 END,orders.deadline,orders.id DESC').fetchall()
   return self.send(data=[dict(x) for x in rows])
  if p.startswith('/api/history/'):
   try:oid=int(p.rsplit('/',1)[1])
   except:return self.send(400,{'error':'Bad ID'})
   with conn() as c:rows=c.execute('SELECT history.description,history.created_at,users.name FROM history LEFT JOIN users ON users.id=history.user_id WHERE order_id=? ORDER BY history.id DESC',(oid,)).fetchall()
   return self.send(data=[dict(x) for x in rows])
  self.send(404,{'error':'Not found'})
 def do_POST(self):
  p=urlparse(self.path).path
  origin=self.headers.get('Origin')
  host=self.headers.get('X-Forwarded-Host',self.headers.get('Host',''))
  if origin and urlparse(origin).netloc!=host:return self.send(403,{'error':'Cross-site request blocked'})
  d=self.readbody()
  if not isinstance(d,dict):return self.send(400,{'error':'Invalid request'})
  if p=='/api/setup':
   with conn() as c:
    if c.execute('SELECT count(*) FROM users').fetchone()[0]:return self.send(403,{'error':'Already configured'})
    if len(str(d.get('password','')))<10:return self.send(400,{'error':'Password must be at least 10 characters'})
    s=secrets.token_hex(16);c.execute('INSERT INTO users(name,email,salt,hash,role) VALUES(?,?,?,?,?)',(str(d.get('name','')).strip(),str(d.get('email','')).strip().lower(),s,hashpass(d['password'],s),'Admin'))
   return self.send(data={'ok':True})
  if p=='/api/login':
   with conn() as c:r=c.execute('SELECT * FROM users WHERE email=?',(str(d.get('email','')).strip().lower(),)).fetchone()
   if not r or not hmac.compare_digest(hashpass(str(d.get('password','')),r['salt']),r['hash']):return self.send(401,{'error':'Incorrect email or password'})
   token=secrets.token_urlsafe(40)
   with conn() as c:c.execute('INSERT INTO sessions VALUES(?,?,?)',(hashlib.sha256(token.encode()).hexdigest(),r['id'],int(time.time())+60*60*24*30))
   return self.send(data={'ok':True},cookie=f'elite_session={token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=2592000'+('; Secure' if self.headers.get('X-Forwarded-Proto','').split(',')[0].strip()=='https' else ''))
  u=self.user()
  if not u:return self.send(401,{'error':'Sign in required'})
  if p=='/api/logout':
   ck=SimpleCookie();ck.load(self.headers.get('Cookie',''));tok=ck.get('elite_session')
   if tok:
    with conn() as c:c.execute('DELETE FROM sessions WHERE tokenhash=?',(hashlib.sha256(tok.value.encode()).hexdigest(),))
   return self.send(data={'ok':True},cookie='elite_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax')
  if p=='/api/users':
   if u['role']!='Admin':return self.send(403,{'error':'Admin only'})
   name=str(d.get('name','')).strip();email=str(d.get('email','')).strip().lower();password=str(d.get('password',''));role=str(d.get('role','Employee'))
   if not name or '@' not in email or len(password)<10 or role not in ('Admin','Employee'):return self.send(400,{'error':'Enter a name, email and password (10+ characters)'})
   try:
    with conn() as c:
     s=secrets.token_hex(16);c.execute('INSERT INTO users(name,email,salt,hash,role) VALUES(?,?,?,?,?)',(name,email,s,hashpass(password,s),role))
   except sqlite3.IntegrityError:return self.send(409,{'error':'Email already exists'})
   return self.send(data={'ok':True})
  if p=='/api/orders':
   client=str(d.get('client','')).strip();product=str(d.get('product','')).strip();status=str(d.get('status','Received'))
   statuses=('Received','Design','Printing','Finishing','QC','Ready','Collected','Delivered','On Hold')
   if not client or not product or status not in statuses:return self.send(400,{'error':'Client and product required'})
   try:qty=max(1,int(d.get('qty',1)));assignee=int(d['assignee']) if d.get('assignee') else None
   except:return self.send(400,{'error':'Invalid quantity or assignee'})
   now=int(time.time())
   with conn() as c:
    cur=c.execute('INSERT INTO orders(client,product,qty,assignee,deadline,status,notes,updated_at,updated_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)',(client,product,qty,assignee,str(d.get('deadline','')),status,str(d.get('notes','')),now,u['id'],now));oid=cur.lastrowid
    c.execute('INSERT INTO history(order_id,user_id,description,created_at) VALUES(?,?,?,?)',(oid,u['id'],'Order created',now))
   return self.send(data={'ok':True,'id':oid})
  if p.startswith('/api/orders/'):
   try:oid=int(p.rsplit('/',1)[1])
   except:return self.send(400,{'error':'Bad ID'})
   allowed={'Received','Design','Printing','Finishing','QC','Ready','Collected','Delivered','On Hold'};status=d.get('status')
   if status not in allowed:return self.send(400,{'error':'Invalid status'})
   with conn() as c:
    old=c.execute('SELECT status FROM orders WHERE id=?',(oid,)).fetchone()
    if not old:return self.send(404,{'error':'Order not found'})
    now=int(time.time());c.execute('UPDATE orders SET status=?,updated_at=?,updated_by=? WHERE id=?',(status,now,u['id'],oid));c.execute('INSERT INTO history(order_id,user_id,description,created_at) VALUES(?,?,?,?)',(oid,u['id'],f"Status: {old['status']} → {status}",now))
   return self.send(data={'ok':True})
  self.send(404,{'error':'Not found'})
if __name__=='__main__':
 init();print(f'Elite Tracker running at http://localhost:{PORT}',flush=True);ThreadingHTTPServer(('0.0.0.0',PORT),H).serve_forever()
