import os
from datetime import datetime
from zoneinfo import ZoneInfo
from flask import Flask, jsonify, render_template, request
from dotenv import load_dotenv
import mysql.connector
from apscheduler.schedulers.background import BackgroundScheduler
from email_service import send_pending_alert

load_dotenv()
app=Flask(__name__,template_folder='../templates',static_folder='../static')
TZ=ZoneInfo(os.getenv('APP_TIMEZONE','Asia/Kolkata'))
TOKEN=os.getenv('AGENT_API_TOKEN','')
def now_local(): return datetime.now(TZ).replace(tzinfo=None,microsecond=0)
def db():
 return mysql.connector.connect(host=os.getenv('DB_HOST','127.0.0.1'),port=int(os.getenv('DB_PORT','3306')),user=os.getenv('DB_USER','laptrack_user'),password=os.getenv('DB_PASSWORD',''),database=os.getenv('DB_NAME','laptrack_db'))
def register(name,mac):
 key=mac.replace(':','').replace('-','').lower(); c=db(); q=c.cursor()
 q.execute('INSERT INTO devices(system_name,mac_address,device_key) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE system_name=VALUES(system_name),is_active=1',(name[:120],mac[:32],key)); c.commit()
 q.execute('SELECT id FROM devices WHERE device_key=%s',(key,)); ident=q.fetchone()[0]; q.close(); c.close(); return ident
def move(ident,event,source):
 c=db(); q=c.cursor()
 if event=='IN':
  q.execute('SELECT id FROM entries WHERE device_id=%s AND out_time IS NULL LIMIT 1',(ident,))
  if q.fetchone(): q.close(); c.close(); return False,'Already marked IN'
  q.execute('INSERT INTO entries(device_id,in_time,in_source) VALUES(%s,%s,%s)',(ident,now_local(),source))
 else:
  q.execute('SELECT id FROM entries WHERE device_id=%s AND out_time IS NULL ORDER BY in_time DESC LIMIT 1',(ident,))
  row=q.fetchone()
  if not row: q.close(); c.close(); return False,'No open IN entry'
  q.execute('UPDATE entries SET out_time=%s,out_source=%s WHERE id=%s',(now_local(),source,row[0]))
 c.commit(); q.close(); c.close(); return True,'Laptop checked '+event+' successfully'
@app.get('/')
def home(): return render_template('index.html')
@app.get('/api/health')
def health(): return jsonify(status='ok',project='LAPTRACK',timezone=str(TZ))
@app.get('/api/devices')
def devices():
 c=db(); q=c.cursor(dictionary=True); q.execute('SELECT d.id,d.system_name,d.mac_address,e.id AS open_entry_id,e.in_time FROM devices d LEFT JOIN entries e ON e.device_id=d.id AND e.out_time IS NULL WHERE d.is_active=1 ORDER BY d.system_name'); data=q.fetchall(); q.close(); c.close(); return jsonify(data)
@app.get('/api/summary')
def summary():
 c=db(); q=c.cursor(dictionary=True); q.execute('SELECT COUNT(*) total FROM devices WHERE is_active=1'); total=q.fetchone()['total']; q.execute('SELECT COUNT(*) inside FROM entries WHERE out_time IS NULL'); inside=q.fetchone()['inside']; q.execute('SELECT COUNT(*) exited FROM entries WHERE out_time IS NOT NULL AND DATE(in_time)=CURDATE()'); exited=q.fetchone()['exited']; q.close(); c.close(); return jsonify(total=total,inside=inside,exited_today=exited)
@app.get('/api/history')
def history():
 c=db(); q=c.cursor(dictionary=True); q.execute('SELECT e.id,d.system_name,d.mac_address,e.in_time,e.out_time,e.in_source,e.out_source FROM entries e JOIN devices d ON d.id=e.device_id ORDER BY e.in_time DESC LIMIT 200'); data=q.fetchall(); q.close(); c.close(); return jsonify(data)
@app.post('/api/web/<event>/<int:ident>')
def web_move(event,ident):
 event=event.upper()
 if event not in ('IN','OUT'): return jsonify(success=False,message='Invalid event'),400
 ok,msg=move(ident,event,'web'); return jsonify(success=ok,message=msg),(200 if ok else 409)
@app.post('/api/agent/event')
def agent_event():
 if not TOKEN or request.headers.get('X-Agent-Token','')!=TOKEN: return jsonify(success=False,message='Unauthorized agent'),401
 data=request.get_json(silent=True) or {}; name=str(data.get('system_name','')).strip(); mac=str(data.get('mac_address','')).strip(); event=data.get('event')
 if not name or not mac or event not in ('IN','OUT'): return jsonify(success=False,message='Invalid device event'),400
 ident=register(name,mac); ok,msg=move(ident,event,'agent'); return jsonify(success=ok,message=msg,device_id=ident),(200 if ok else 409)
def alert_job():
 recipient=os.getenv('ALERT_EMAIL_TO','').strip()
 if recipient: send_pending_alert(recipient,db,now_local)
scheduler=BackgroundScheduler(timezone=str(TZ))
scheduler.add_job(alert_job,'cron',hour=int(os.getenv('ALERT_HOUR','16')),minute=int(os.getenv('ALERT_MINUTE','30')),id='daily-pending-alert',replace_existing=True)
if __name__=='__main__':
 scheduler.start()
 app.run(host=os.getenv('FLASK_HOST','127.0.0.1'),port=int(os.getenv('FLASK_PORT','5000')),debug=os.getenv('FLASK_DEBUG','false').lower()=='true',use_reloader=False)
