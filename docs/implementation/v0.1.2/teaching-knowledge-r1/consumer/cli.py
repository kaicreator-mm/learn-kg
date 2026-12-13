#!/usr/bin/env python3
"""Offline CLI for exact teaching / relation queries and material preflight."""
import argparse,json,pathlib
from runtime import Consumer,materialize_git_aux
def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument("--package",type=pathlib.Path,default=pathlib.Path(__file__).resolve().parents[1])
 sub=p.add_subparsers(dest="command",required=True)
 prep=sub.add_parser("prepare-aux");prep.add_argument("--checkout",required=True);prep.add_argument("--output",required=True)
 for name in ("teaching","explain","preflight","relation","canonical"):
  s=sub.add_parser(name)
  s.add_argument("--archive",required=True);s.add_argument("--aux-root",required=True);s.add_argument("--audio")
  s.add_argument("--request",required=True,type=pathlib.Path,help="UTF-8 JSON file with exact request fields")
 a=p.parse_args()
 if a.command=="prepare-aux":materialize_git_aux(a.package,a.checkout,a.output);return
 with Consumer(a.archive,a.package,a.aux_root,a.audio) as c:
  r=c.tc.strict_json(a.request.read_bytes())
  if a.command in ("teaching","explain","preflight"):
   if set(r)!={"goal","category","level","context"}:raise ValueError("request fields")
   f={"teaching":c.teaching,"explain":c.explain,"preflight":c.execution_preflight}[a.command]
   result=f(**r)
  elif a.command=="relation":
   if set(r)!={"typ","from_ref","to_ref","context"}:raise ValueError("request fields")
   result=c.relation(**r)
  else:
   if set(r)!={"ref"}:raise ValueError("request fields")
   result=c.canonical_record(r["ref"])
 print(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2))
if __name__=="__main__":main()
