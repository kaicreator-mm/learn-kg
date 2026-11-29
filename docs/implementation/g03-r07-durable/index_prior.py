import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;P=H.parent/'g03-r07-text-session'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=P/'results.json';assert sha(p)=='a21ea2c99cc361946a7aa3d79a6a7ed2e5925d8a129599a56524b8be3f41e093'
 a=json.loads(p.read_text());rows=[]
 for i,c in enumerate(a['cases']):
  id=c['id'];value=None
  if id=='request:grant_id':
   n=sum(r['prior_id']==id for r in rows);assert n<2
   value=[[],None][n];id+=(':list' if n==0 else ':null')
  rows.append(dict(id=id,prior_id=c['id'],prior_index=i,prior_case_sha256=hashlib.sha256(json.dumps(c,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest(),**({'input_field':'grant_id','input_value':value} if c['id']=='request:grant_id' else {})))
 assert len(rows)==len({x['id'] for x in rows})==51
 out=dict(status='INDEX_ONLY_ORIGINAL_REVIEWED_RESULT_UNCHANGED',original_result_sha256=sha(p),original_script_sha256=sha(P/'run.py'),review_comment=7258696716,occurrences=51,original_unique_ids=50,successor_unique_ids=51,index=rows)
 (H/'prior-index.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('INDEX',len(rows))
if __name__=='__main__':main()
