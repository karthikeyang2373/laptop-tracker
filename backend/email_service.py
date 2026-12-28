import os, smtplib
from email.message import EmailMessage

def send_pending_alert(recipient, db_factory, now_func):
    conn = db_factory(); cur = conn.cursor(dictionary=True)
    cur.execute('SELECT d.system_name,d.mac_address,e.in_time FROM entries e JOIN devices d ON d.id=e.device_id WHERE e.out_time IS NULL ORDER BY e.in_time')
    pending = cur.fetchall()
    if not pending:
        cur.close(); conn.close(); return {'sent': False, 'pending': 0}
    today = now_func().date()
    cur.execute('SELECT id FROM alert_log WHERE alert_date=%s AND recipient=%s', (today, recipient))
    if cur.fetchone():
        cur.close(); conn.close(); return {'sent': False, 'pending': len(pending), 'reason': 'Already sent today'}
    host=os.getenv('SMTP_HOST',''); user=os.getenv('SMTP_USERNAME',''); password=os.getenv('SMTP_PASSWORD',''); sender=os.getenv('SMTP_FROM','') or user
    if not all([host,user,password,sender]):
        cur.close(); conn.close(); raise RuntimeError('SMTP settings are incomplete')
    lines=['LAPTRACK - Pending Laptop Exit Alert', 'Date: '+str(today), '', 'The following laptop(s) are still marked IN:', '']
    for item in pending:
        lines += ['System name: '+item['system_name'], 'MAC address: '+item['mac_address'], 'Entry time: '+str(item['in_time']), 'Status: NOT CHECKED OUT', '']
    msg=EmailMessage(); msg['Subject']=f'LAPTRACK: {len(pending)} laptop(s) pending OUT'; msg['From']=sender; msg['To']=recipient; msg.set_content('\n'.join(lines))
    with smtplib.SMTP(host,int(os.getenv('SMTP_PORT','587'))) as smtp:
        smtp.starttls(); smtp.login(user,password); smtp.send_message(msg)
    cur.execute('INSERT INTO alert_log(alert_date,recipient,pending_count) VALUES(%s,%s,%s)',(today,recipient,len(pending)))
    conn.commit(); cur.close(); conn.close()
    return {'sent': True, 'pending': len(pending)}
