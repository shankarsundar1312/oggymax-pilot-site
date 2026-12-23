import csv, hashlib, hmac, io, json, os, secrets, sqlite3, subprocess, tempfile, time, urllib.request, zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from functools import wraps
from PIL import Image, ImageOps
from flask import Flask, jsonify, request, abort, render_template, redirect, url_for, session, send_file

BASE=Path(__file__).resolve().parent
app=Flask(__name__)
app.secret_key=os.getenv('SECRET_KEY') or secrets.token_hex(32)
app.config.update(MAX_CONTENT_LENGTH=16*1024*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE='Lax',SESSION_COOKIE_SECURE=bool(os.getenv('RENDER')))
ADMIN_PASSWORD=os.getenv('ADMIN_PASSWORD','')
DB_URL=os.getenv('DATABASE_URL','')
PG=bool(DB_URL)
if os.getenv('RENDER') and (not PG or not ADMIN_PASSWORD or not os.getenv('SECRET_KEY')):
    raise RuntimeError('Production requires DATABASE_URL (persistent PostgreSQL), ADMIN_PASSWORD and SECRET_KEY')
DB_PATH=os.getenv('SQLITE_PATH',str(BASE/'oggmax.db'))
TOOLS={'image','conversion','games','news','drawing','calligraphy','time','calculator','story','search','feedback','about'}
FEATURES=['Advanced photo editing','More file types','Full Ludo and chess','Live bullion and fuel feeds','Multiplayer games','New drawing brushes','Smart product prices','Mobile improvements']
SEED=[
 ('gold','Gold 999','123641','₹ / 10 g','India','2026-12-22','IBJA PM benchmark; exclusive of GST; report 23 Dec 2026'),
 ('silver','Silver 999','143680','₹ / kg','India','2026-12-22','IBJA PM benchmark; exclusive of GST; report 23 Dec 2026'),
 ('petrol','Petrol','107.77','₹ / litre','Chennai','2026-12-23','NDTV fuel prices; indicative city rate'),
 ('diesel','Diesel','99.55','₹ / litre','Chennai','2026-12-23','NDTV fuel prices; indicative city rate')]
def connection():
    if PG:
        import psycopg
        return psycopg.connect(DB_URL)
    c=sqlite3.connect(DB_PATH, timeout=20)
    c.row_factory=sqlite3.Row
    return c
def db(query,values=(),fetch=False):
    with connection() as conn:
        c=conn.cursor()
        c.execute(query.replace('?', '%s') if PG else query, values)
        if fetch:
            rows=c.fetchall();names=[x[0] for x in c.description]
            return [dict(zip(names,row)) for row in rows]
        conn.commit()
def setup():
    key='BIGSERIAL PRIMARY KEY' if PG else 'INTEGER PRIMARY KEY AUTOINCREMENT'
    for q in [f'CREATE TABLE IF NOT EXISTS feedback(id {key},created TEXT,tool TEXT,rating INT,text TEXT)',f'CREATE TABLE IF NOT EXISTS bugs(id {key},created TEXT,tool TEXT,severity TEXT,text TEXT)', 'CREATE TABLE IF NOT EXISTS usage(day TEXT,tool TEXT,hits INT,PRIMARY KEY(day,tool))', 'CREATE TABLE IF NOT EXISTS votes(feature INT,visitor_hash TEXT,created TEXT,PRIMARY KEY(feature,visitor_hash))','CREATE TABLE IF NOT EXISTS rates(code TEXT PRIMARY KEY,label TEXT,value TEXT,unit TEXT,location TEXT,date TEXT,source TEXT)']:
        db(q)
    for row in SEED:db('INSERT INTO rates(code,label,value,unit,location,date,source) VALUES (?,?,?,?,?,?,?) ON CONFLICT(code) DO NOTHING',row)
setup()
def error(msg,status=400): return jsonify(error=msg),status
def form_text(d,k,limit=2000):
    v=d.get(k,'');return v.strip()[:limit] if isinstance(v,str) else ''
def payload():
    if not request.is_json:abort(415)
    return request.get_json(silent=True) or {}
def csrf_valid():return hmac.compare_digest(request.form.get('csrf',''),session.get('csrf','not-valid'))
@app.get('/')
def home():return render_template('index.html')
@app.get('/health')
def health():return jsonify(ok=True)
@app.get('/api/rates')
def rates():return jsonify(db('SELECT label,value,unit,location,date,source FROM rates ORDER BY CASE code WHEN \'gold\' THEN 1 WHEN \'silver\' THEN 2 WHEN \'petrol\' THEN 3 ELSE 4 END',fetch=True))
@app.get('/api/fx')
def fx():
    a=request.args.get('base','').upper();b=request.args.get('quote','').upper()
    allowed={'INR','AED','USD','EUR','GBP','JPY'}
    if a not in allowed or b not in allowed:return error('Unsupported currency')
    if a==b:return jsonify(rate=1,date=date.today().isoformat())
    url=f'https://api.frankfurter.dev/v2/rate/{a}/{b}'
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'OggyMax-student-pilot/3.0'})
        with urllib.request.urlopen(req,timeout=10) as r:data=json.load(r)
        if not isinstance(data.get('rate'),(int,float)) or data['rate']<=0:raise ValueError()
        return jsonify(rate=data['rate'], date=data.get('date','latest'))
    except Exception:return error('Reference exchange rate is temporarily unavailable',503)
@app.post('/api/usage')
def usage():
    v=form_text(payload(),'tool',50)
    if v not in TOOLS:return error('Invalid tool')
    db('INSERT INTO usage(day,tool,hits) VALUES (?,?,1) ON CONFLICT(day,tool) DO UPDATE SET hits=usage.hits+1',(date.today().isoformat(),v))
    return jsonify(ok=True)
@app.post('/api/feedback')
def feedback():
    d=payload();text=form_text(d,'text');tool=form_text(d,'tool',40)
    try:r=int(d.get('rating',0))
    except (ValueError,TypeError):r=0
    if tool not in TOOLS or r not in range(1,6) or len(text)<8:return error('Invalid rating, tool or feedback')
    db('INSERT INTO feedback(created,tool,rating,text) VALUES (?,?,?,?)',(datetime.now(timezone.utc).isoformat(),tool,r,text))
    return jsonify(ok=True),201
@app.post('/api/bugs')
def bugs():
    d=payload();text=form_text(d,'text');tool=form_text(d,'tool',40);severity=form_text(d,'severity',12)
    if tool not in TOOLS or severity not in ('Low','Medium','High') or len(text)<10:return error('Invalid bug report')
    db('INSERT INTO bugs(created,tool,severity,text) VALUES (?,?,?,?)',(datetime.now(timezone.utc).isoformat(),tool,severity,text))
    return jsonify(ok=True),201
@app.post('/api/vote')
def vote():
    d=payload()
    try:feature=int(d.get('feature',-1))
    except (TypeError,ValueError):return error('Bad feature')
    visitor=form_text(d,'visitor',100)
    if feature not in range(len(FEATURES)) or len(visitor)<10:return error('Bad vote')
    hashed=hmac.new(app.secret_key.encode(),visitor.encode(),hashlib.sha256).hexdigest()
    if db('SELECT feature FROM votes WHERE feature=? AND visitor_hash=?',(feature,hashed),True):return error('Already voted for this feature',409)
    try:db('INSERT INTO votes(feature,visitor_hash,created) VALUES (?,?,?)',(feature,hashed,datetime.now(timezone.utc).isoformat()))
    except Exception:return error('Already voted for this feature',409)
    return jsonify(ok=True),201

def pdf_from_image(src,dest):
    with Image.open(src) as sample:
        im=ImageOps.exif_transpose(sample).convert('RGB');im.save(dest,'PDF',resolution=120.0)
def png_from_image(src,dest):
    with Image.open(src) as sample:
        im=ImageOps.exif_transpose(sample);im.save(dest,'PNG')
def text_document(src,dest):
    from docx import Document
    text=src.read_text(encoding='utf-8-sig',errors='replace')
    doc=Document()
    for l in text.splitlines():doc.add_paragraph(l)
    doc.save(dest)
def libre_convert(src,outdir,extension,tempdir):
    profile=Path(tempdir)/'lo-profile';profile.mkdir(exist_ok=True)
    args=['libreoffice','-env:UserInstallation=file://'+str(profile),'--headless','--convert-to',extension,'--outdir',str(outdir),str(src)]
    try:p=subprocess.run(args,capture_output=True,text=True,timeout=70)
    except FileNotFoundError:raise ValueError('LibreOffice is missing on the server. Deploy using the supplied Dockerfile.')
    except subprocess.TimeoutExpired:raise ValueError('Document conversion timed out')
    result=outdir/(src.stem+'.'+extension)
    if p.returncode or not result.exists():raise ValueError('LibreOffice conversion failed. Please check the document format.')
    return result
def pdf_to_png(src,destdir):
    import fitz
    doc=fitz.open(src)
    if len(doc)>30:raise ValueError('Maximum 30 PDF pages per conversion')
    files=[]
    for i,page in enumerate(doc):
        pix=page.get_pixmap(matrix=fitz.Matrix(1.6,1.6),alpha=False)
        name=destdir/('page-'+str(i+1).zfill(2)+'.png');pix.save(str(name));files.append(name)
    doc.close();return files

def convert_service(upload,target,work):
    suffix=Path(upload.filename or '').suffix.lower();fmt=suffix.lstrip('.')
    inputs={'png','jpg','jpeg','webp','bmp','txt','pdf','docx','doc'}
    if fmt not in inputs or target not in {'pdf','png','docx'}:raise ValueError('Unsupported source or target file format')
    src=work/('upload'+suffix);upload.save(src)
    out=work/'out';out.mkdir()
    image=fmt in {'png','jpg','jpeg','webp','bmp'}
    if image and target=='pdf':
        result=out/'converted.pdf';pdf_from_image(src,result);return result
    if image and target=='png':
        result=out/'converted.png';png_from_image(src,result);return result
    if image and target=='docx':
        from docx import Document
        doc=Document();doc.add_picture(str(src));result=out/'converted.docx';doc.save(result);return result
    if fmt=='txt':
        if target=='docx':result=out/'converted.docx';text_document(src,result);return result
        temp=work/'upload.docx';text_document(src,temp)
        pdf=libre_convert(temp,out,'pdf',work)
        if target=='pdf':return pdf
        return package_png(pdf,out)
    if fmt in {'doc','docx'}:
        if target=='docx':
            if fmt=='docx':result=out/'converted.docx';result.write_bytes(src.read_bytes());return result
            return libre_convert(src,out,'docx',work)
        pdf=libre_convert(src,out,'pdf',work)
        if target=='pdf':return pdf
        return package_png(pdf,out)
    if fmt=='pdf':
        if target=='pdf':result=out/'converted.pdf';result.write_bytes(src.read_bytes());return result
        if target=='png':return package_png(src,out)
        if target=='docx':
            from pdf2docx import Converter
            result=out/'converted.docx';conv=Converter(str(src));
            try:conv.convert(str(result),start=0,end=None)
            finally:conv.close()
            if not result.exists():raise ValueError('PDF to Word could not extract document content')
            return result
    raise ValueError('Unsupported conversion')
def package_png(pdf,out):
    pics=pdf_to_png(pdf,out)
    if not pics:raise ValueError('No pages to convert')
    if len(pics)==1:return pics[0]
    result=out/'converted-pages.zip'
    with zipfile.ZipFile(result,'w',zipfile.ZIP_DEFLATED) as z:
        for p in pics:z.write(p,arcname=p.name)
    return result
@app.post('/api/convert')
def convert():
    file=request.files.get('file');target=request.form.get('target','')
    if not file or not file.filename:return error('Select a file')
    try:
        with tempfile.TemporaryDirectory(prefix='oggmax-') as tmp:
            result=convert_service(file,target,Path(tmp))
            # Bytes loaded before temporary directory cleanup
            raw=result.read_bytes();name='OggyMax-'+result.name
            return send_file(io.BytesIO(raw),as_attachment=True,download_name=name,mimetype='application/octet-stream')
    except ValueError as e:return error(str(e),422)
    except Exception:return error('Conversion could not complete; try a simpler document or another format.',422)

def admin_only(fn):
    @wraps(fn)
    def checked(*a,**kw):
        if not session.get('admin'):return redirect(url_for('admin'))
        return fn(*a,**kw)
    return checked
@app.route('/admin',methods=['GET','POST'])
def admin():
    if not ADMIN_PASSWORD:return 'Configure ADMIN_PASSWORD to enable the private dashboard.',503
    msg=''
    if request.method=='POST':
        if hmac.compare_digest(request.form.get('password',''),ADMIN_PASSWORD):
            session.clear();session['admin']=True;session['csrf']=secrets.token_urlsafe(32);return redirect('/admin')
        msg='Incorrect password'
    if not session.get('admin'):return render_template('login.html',message=msg)
    usage_rows=db('SELECT tool,SUM(hits) AS hits FROM usage GROUP BY tool ORDER BY hits DESC',fetch=True)
    feedback_rows=db('SELECT * FROM feedback ORDER BY id DESC LIMIT 150',fetch=True)
    bug_rows=db('SELECT * FROM bugs ORDER BY id DESC LIMIT 150',fetch=True)
    votes=db('SELECT feature,COUNT(*) AS votes FROM votes GROUP BY feature ORDER BY votes DESC',fetch=True)
    rankings=[{'name':FEATURES[r['feature']],'count':r['votes']} for r in votes if r['feature'] in range(len(FEATURES))]
    rates_rows=db('SELECT * FROM rates ORDER BY code',fetch=True)
    return render_template('dashboard.html',usage=usage_rows,feedback=feedback_rows,bugs=bug_rows,votes=rankings,rates=rates_rows,csrf=session['csrf'],notice=request.args.get('notice',''))
@app.post('/admin/rate')
@admin_only
def admin_rates():
    if not csrf_valid():abort(403)
    code=request.form.get('code','');value=request.form.get('value','').strip();when=request.form.get('date','').strip();source=request.form.get('source','').strip()[:180]
    if code not in {'gold','silver','petrol','diesel'}:return redirect('/admin?notice=Invalid+rate')
    try:val=float(value);date.fromisoformat(when)
    except (ValueError,TypeError):return redirect('/admin?notice=Invalid+number+or+date')
    if val<=0 or val>10000000 or len(source)<4:return redirect('/admin?notice=Please+enter+verified+source')
    db('UPDATE rates SET value=?,date=?,source=? WHERE code=?',(str(val),when,source,code))
    return redirect('/admin?notice=Rate+updated')
@app.post('/admin/logout')
@admin_only
def logout():
    if not csrf_valid():abort(403)
    session.clear();return redirect('/admin')
@app.get('/admin/export/<kind>')
@admin_only
def export(kind):
    cols={'feedback':['created','tool','rating','text'],'bugs':['created','tool','severity','text'],'usage':['day','tool','hits']}
    if kind not in cols:abort(404)
    keys=cols[kind];data=db('SELECT '+','.join(keys)+' FROM '+kind+' ORDER BY '+('day' if kind=='usage' else 'created')+' DESC',fetch=True)
    output=io.StringIO();w=csv.DictWriter(output,fieldnames=keys);w.writeheader()
    for r in data:w.writerow({k:("'"+str(r[k]) if isinstance(r[k],str) and r[k].lstrip().startswith(('=','+','-','@')) else r[k]) for k in keys})
    return send_file(io.BytesIO(('\ufeff'+output.getvalue()).encode('utf-8')),as_attachment=True,download_name='OggyMax-'+kind+'.csv',mimetype='text/csv')
if __name__=='__main__':app.run(host='127.0.0.1',port=int(os.getenv('PORT','5000')))
