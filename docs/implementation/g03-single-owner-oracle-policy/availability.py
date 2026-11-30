"""Hash exact sealed archives without exposing expected cases. No storage/ACL assertion."""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent
pins=[
 ('SC89_ORIGINAL','/tmp/learn89-standard-oracle.NRFQCo.tar',1341440,'dccc7b5a82ecf2f562501d238dfa983148387adf4af6f83baff3a979dec09944',7277235715),
 ('SC89_SUCCESSOR','/tmp/learn93-author.Xg0rwr/sc89.tar',1443840,'71e06fc842f30379a4d2c9dd14a45977cbebfdd3b681df12c2acca98e1472ceb',7282656735),
 ('C1_SUCCESSOR','/tmp/learn93-author.Xg0rwr/c1.tar',583680,'2e792baad39cb0a277d8876afaec8045d7191e96d16e26cee0517b2ece68a658',7282656735),
 ('HSK_CQ_SUCCESSOR','/tmp/learn99-oracle.d6eldX.tar',2693120,'3fa450d91d92e6b38681106d2a3efa0e45856b4165ef6c2c3cd4ca0b5ab8b44a',7286241098)]
rows=[]
for id,path,n,h,r in pins:
 p=Path(path)
 assert p.is_file(),('MISSING',id)
 b=p.read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==h,('PIN_MISMATCH',id)
 rows.append(dict(id=id,bytes=n,sha256=h,receipt=r,availability='ACTUAL_HASH_MATCH_AT_RUN'))
out=dict(status='ACTUAL_EXACT_ARCHIVES_AVAILABLE_AT_RUN',archives=rows,archive_contents_disclosed=False,permanent_retention_verified=False,storage_acl_required=False,owner_disposition='OWNER_SUPERSEDED_PROCESS_REQUIREMENT',sc89_implementation_admission='ACCEPT_SCOPED_OWNER_POLICY_SUPERSESSION',c1_implementation_admission='ACCEPT_SCOPED_OWNER_POLICY_SUPERSESSION',hsk_cq_implementation_admission='HOLD_INDEPENDENT_SEMANTIC_ADMISSION',actual_target_pass='NOT_RUN',release='NOT_GRANTED')
(H/'availability-results.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print('EXACT_ARCHIVES',len(rows),'TOTAL_BYTES',sum(x['bytes'] for x in rows))
