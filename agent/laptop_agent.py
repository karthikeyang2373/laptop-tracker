import os,socket,uuid,time,requests
from dotenv import load_dotenv
load_dotenv()
SERVER=os.getenv('LAPTRACK_SERVER_URL','http://127.0.0.1:5000').rstrip('/')
TOKEN=os.getenv('AGENT_API_TOKEN','')
def mac_address():
 n=uuid.getnode(); return ':'.join(f'{(n>>s)&255:02X}' for s in range(40,-1,-8))
def send(event):
 payload={'system_name':socket.gethostname(),'mac_address':mac_address(),'event':event}
 r=requests.post(SERVER+'/api/agent/event',json=payload,headers={'X-Agent-Token':TOKEN},timeout=10); r.raise_for_status(); print(r.json().get('message','Event sent'))
def main():
 if not TOKEN: raise SystemExit('Configure AGENT_API_TOKEN before starting the agent')
 try:
  send('IN'); print('Agent running. Press Ctrl+C for graceful OUT event.')
  while True: time.sleep(30)
 except KeyboardInterrupt:
  try: send('OUT')
  except requests.RequestException as exc: print('OUT event delivery failed; staff must verify:',exc)
 except requests.RequestException as exc: raise SystemExit('Server connection failed: '+str(exc))
if __name__=='__main__': main()
