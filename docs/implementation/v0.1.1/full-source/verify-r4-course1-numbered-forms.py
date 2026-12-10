import json,pathlib,hashlib,collections,sys
root=pathlib.Path(sys.argv[1]);here=root/'docs/implementation/v0.1.1/full-source';p=root/'knowledge/v0.1.1/chinese-integrated-r4-owner-c15'
r=json.loads((here/'r4-course1-appendix-reconciliation.json').read_text());ledger={x['form']:x for x in map(json.loads,(p/'coverage-ledger.jsonl').read_text().splitlines()) if x['level']=='1'}
aliases={w:w+'1' for w in ('本','点','和','会','两','喂')}
for x in r['rows']:
 if x['form'] in aliases:
  y=ledger[aliases[x['form']]];assert set(x['sense_ids'])&set(y['linked_ids']);x['numbered_form_support']={k:y[k] for k in ('form','level','membership_id','linked_ids')};x['reconciled_status']='NUMBERED_LEVEL1_FORM'
 elif x['status']=='EXACT_LEVEL1_FORM_LEDGER' or x['status']=='PROPER_NAME_CONTEXT' and '1' in x['ledger_levels']:x['reconciled_status']='EXACT_LEVEL1_FORM'
 else:x['reconciled_status']=x['status']
matched={x['numbered_form_support']['form'] if 'numbered_form_support' in x else x['form'] for x in r['rows'] if x['reconciled_status'] in ('EXACT_LEVEL1_FORM','NUMBERED_LEVEL1_FORM')}
assert matched==set(ledger) and len(matched)==300
counts=collections.Counter(x['reconciled_status'] for x in r['rows'])
out={k:v for k,v in r.items() if k not in ('rows','exceptions','stars')}
out.update(normalized_counts=dict(counts),all_level1_ledger_forms_matched=True,matched_count=len(matched),numbered=[x for x in r['rows'] if 'numbered_form_support' in x],remaining=[x for x in r['rows'] if x['reconciled_status']=='UNMARKED_NO_EXACT_LEDGER_FORM'],stars=r['stars'],proper_name_rows=[x for x in r['rows'] if x['kind']=='PROPER_NAME'],full_initial_reconciliation_sha256=hashlib.sha256((here/'r4-course1-appendix-reconciliation.json').read_bytes()).hexdigest(),decision='Explicit six numbered source labels only; 4 named forms are in L1 ledger; all 300 source forms have appendix surface support. Three unmarked additional forms remain: 杯/没/前边. No grade or sense promotion.')
print(json.dumps(out,ensure_ascii=False))
