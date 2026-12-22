import os, sqlite3, secrets, hmac, hashlib, csv, io
from datetime import date, datetime, timezone
from pathlib import Path
from functools import wraps
from flask import Flask, jsonify, request, abort, render_template, redirect, url_for, session, send_from_directory, Response
app=Flask(__name__)
app.secret_key=os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=16000,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=bool(os.getenv('RENDER')))
PASSWORD=os.getenv('ADMIN_PASSWORD','')
DATABASE_URL=os.getenv('DATABASE_URL','')
PG=bool(DATABASE_URL)
if os.getenv('RENDER') and (not PG or not PASSWORD or not os.getenv('SECRET_KEY')):
    raise RuntimeError('For hosted use set DATABASE_URL, ADMIN_PASSWORD and SECRET_KEY')
DB_FILE=os.getenv('SQLITE_PATH',str(Path(__file__).with_name('pilot.db')))
FEATURES=['Advanced image editing','Full PDF/Word conversion','Full chess and Ludo rules','Live news, gold and fuel rates','Multiplayer games','More drawing/calligraphy templates','Automatic shopping prices','Better mobile experience']
TOOLS=set('image conversion games news drawing calligraphy time calculator writing shopping anime feedback about'.split())
def connection():
    if PG:
        import psycopg
        return psycopg.connect(DATABASE_URL)
    con=sqlite3.connect(DB_FILE,timeout=20)
    con.row_factory=sqlite3.Row
    return con
def db(q,a=(),fetch=False):
    with connection() as c:
        cur=c.cursor();cur.execute(q.replace('?', '%s') if PG else q,a)
        if fetch:
            rows=cur.fetchall();cols=[v[0] for v in cur.description];return [dict(zip(cols,row)) for row in rows]
        c.commit()
def init():
    key='BIGSERIAL PRIMARY KEY' if PG else 'INTEGER PRIMARY KEY AUTOINCREMENT'
    for q in [
      f'CREATE TABLE IF NOT EXISTS feedback(id {key},created TEXT,code TEXT,tool TEXT,rating INT,device TEXT,liked TEXT,issue TEXT,wish TEXT)',
      f'CREATE TABLE IF NOT EXISTS bugs(id {key},created TEXT,tool TEXT,severity TEXT,steps TEXT)',
      'CREATE TABLE IF NOT EXISTS usage(day TEXT,tool TEXT,hits INT,PRIMARY KEY(day,tool))',
      'CREATE TABLE IF NOT EXISTS votes(feature INT,visitor_hash TEXT,created TEXT,PRIMARY KEY(feature,visitor_hash))']:
        db(q)
init()
def jsondata():
    if not request.is_json:abort(415)
    return request.get_json(silent=True) or {}
def txt(d,k,n):
    v=d.get(k,'')
    return v.strip()[:n] if isinstance(v,str) else ''
def err(m,status=400):return jsonify(error=m),status
@app.get('/')
def home():return send_from_directory('static','OggyMax.html')
@app.get('/health')
def health():return jsonify(ok=True)
@app.post('/api/usage')
def usage():
    d=jsondata();t=txt(d,'tool',40)
    if t not in TOOLS:return err('Unknown tool')
    db('INSERT INTO usage(day,tool,hits) VALUES (?,?,1) ON CONFLICT(day,tool) DO UPDATE SET hits=usage.hits+1',(date.today().isoformat(),t))
    return jsonify(ok=True)
@app.post('/api/feedback')
def feedback():
    d=jsondata();distance={k:txt(d,k,n) for k,n in [('code',30),('tool',50),('device',50),('liked',2000),('issue',2000),('wish',2000)]}
    try:rating=int(d.get('rating',0))
    except (ValueError,TypeError):rating=0
    if rating not in range(1,6):return err('Rating must be between 1 and 5')
    if not any(distance[k] for k in ('liked','issue','wish')):return err('Write at least one comment')
    db('INSERT INTO feedback(created,code,tool,rating,device,liked,issue,wish) VALUES (?,?,?,?,?,?,?,?)',(datetime.now(timezone.utc).isoformat(),distance['code'],distance['tool'],rating,distance['device'],distance['liked'],distance['issue'],distance['wish']))
    return jsonify(ok=True),201
@app.post('/api/bugs')
def bugs():
    d=jsondata();tool=txt(d,'tool',50);severity=txt(d,'severity',12);steps=txt(d,'steps',2000)
    if len(steps)<10 or severity not in ('Low','Medium','High'):return err('Provide problem details and severity')
    db('INSERT INTO bugs(created,tool,severity,steps) VALUES (?,?,?,?)',(datetime.now(timezone.utc).isoformat(),tool,severity,steps))
    return jsonify(ok=True),201
@app.post('/api/vote')
def vote():
    d=jsondata()
    try:feature=int(d.get('feature',-1))
    except (TypeError,ValueError):return err('Invalid feature')
    visitor=txt(d,'visitor',100)
    if feature not in range(len(FEATURES)) or len(visitor)<10:return err('Invalid vote')
    hashed=hmac.new(app.secret_key.encode(),visitor.encode(),hashlib.sha256).hexdigest()
    if db('SELECT feature FROM votes WHERE feature=? AND visitor_hash=?',(feature,hashed),True):return err('Already voted for this feature',409)
    db('INSERT INTO votes(feature,visitor_hash,created) VALUES (?,?,?)',(feature,hashed,datetime.now(timezone.utc).isoformat()))
    return jsonify(ok=True),201
def admin_only(fn):
    @wraps(fn)
    def checked(*a,**kw):
        if not session.get('admin'):return redirect(url_for('admin'))
        return fn(*a,**kw)
    return checked
@app.route('/admin',methods=['GET','POST'])
def admin():
    if not PASSWORD:return 'Set ADMIN_PASSWORD on the server.',503
    error=''
    if request.method=='POST':
        if hmac.compare_digest(request.form.get('password',''),PASSWORD):
            session.clear();session['admin']=True;return redirect(url_for('admin'))
        error='Incorrect password.'
    if not session.get('admin'):return render_template('login.html',error=error)
    feedback=db('SELECT * FROM feedback ORDER BY id DESC LIMIT 250',fetch=True)
    bugs=db('SELECT * FROM bugs ORDER BY id DESC LIMIT 250',fetch=True)
    usage=db('SELECT tool,SUM(hits) as hits FROM usage GROUP BY tool ORDER BY hits DESC',fetch=True)
    votes=db('SELECT feature,COUNT(*) as votes FROM votes GROUP BY feature ORDER BY votes DESC',fetch=True)
    voting=[{'name':FEATURES[x['feature']],'votes':x['votes']} for x in votes if x['feature'] in range(len(FEATURES))]
    return render_template('dashboard.html',feedback=feedback,bugs=bugs,usage=usage,voting=voting)
@app.post('/admin/logout')
@admin_only
def logout():session.clear();return redirect(url_for('admin'))
@app.get('/admin/export/<kind>')
@admin_only
def export(kind):
    maps={'feedback':['created','code','tool','rating','device','liked','issue','wish'],'bugs':['created','tool','severity','steps'],'usage':['day','tool','hits']}
    if kind not in maps:abort(404)
    cols=maps[kind];sort='day' if kind=='usage' else 'created'
    rows=db('SELECT '+','.join(cols)+' FROM '+kind+' ORDER BY '+sort+' DESC',fetch=True)
    out=io.StringIO();w=csv.DictWriter(out,fieldnames=cols);w.writeheader()
    for item in rows:
        # mitigate spreadsheet formula execution on CSV open
        w.writerow({k:("'"+str(item[k]) if isinstance(item[k],str) and item[k].strip().startswith(('=','+','-','@')) else item[k]) for k in cols})
    return Response('\ufeff'+out.getvalue(),mimetype='text/csv',headers={'Content-Disposition':f'attachment; filename="oggmax-{kind}.csv"'})
if __name__=='__main__':app.run(port=int(os.getenv('PORT','5000')))
