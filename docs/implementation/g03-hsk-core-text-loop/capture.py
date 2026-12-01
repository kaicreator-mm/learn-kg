"""Isolated scripted text endpoint. Receives only public projection; no answer key or KG access."""
import json,sys,hashlib
def main():
 raw=sys.stdin.buffer.read(8193)
 if len(raw)>8192:raise SystemExit(2)
 p=json.loads(raw)
 if set(p)!={'id','modality','prompt','options','task_version'} or p['modality']!='TEXT':raise SystemExit(2)
 if len(sys.argv)!=2 or sys.argv[1] not in p['options']:raise SystemExit(2)
 print(json.dumps(dict(id=p['id'],received_sha256=hashlib.sha256(raw).hexdigest(),response=sys.argv[1],actor='SCRIPTED_SYNTHETIC_ENDPOINT'),ensure_ascii=False,sort_keys=True,separators=(',',':')))
if __name__=='__main__':main()
