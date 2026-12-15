"""Verify pinned exact candidate and reproduce actual joint report, without mutating package."""
import argparse,pathlib,sys
import compare_joint as j
import disposition as disp
ROOT=j.ROOT
def main(a):
 m=j.read(ROOT/"release/candidate-manifest.json")
 assert m["status"]=="INDEPENDENT_ACCEPTANCE_PENDING" and m["schema"]=="learn-kg-dp05-delivery-1"
 assert m["base"]=="e1a1d49e265f523645efab96299a3ffe04b09bf1"
 files=m["package_files_sha256"]
 actual={str(p.relative_to(ROOT)) for p in ROOT.rglob("*") if p.is_file() and "__pycache__" not in p.parts and p!=ROOT/"release/candidate-manifest.json"}
 assert actual==set(files),(sorted(actual-set(files)),sorted(set(files)-actual))
 for f,h in files.items():j.c.checked(ROOT,f,h)
 assert j.sha(a.archive)==m["archive_sha256"]
 assert len(m["external_inputs"])==28
 for v in m["external_inputs"]:j.c.checked((a.aux if v["root"]=="aux" else a.history)/v["commit"],v["path"],v["sha256"])
 assert (ROOT/"manifest.json").read_bytes()==(ROOT/"content/validation-manifest.json").read_bytes()
 assert m["seal_sha256"]==j.SEAL_SHA and m["disposition_sha256"]==disp.PIN
 assert j.sha(ROOT/"release/joint-comparison-r2.json")==m["joint_report_sha256"]
 assert j.sha(ROOT/"release/joint-comparison-r2.negative.json")==m["joint_negative_sha256"]
 assert j.run(a)==0
 assert a.output.read_bytes()==(ROOT/"release/joint-comparison-r2.json").read_bytes()
 assert a.negative.read_bytes()==(ROOT/"release/joint-comparison-r2.negative.json").read_bytes()
 print("DP05_EXACT_RELEASE_RESTORE_PASS",len(files),len(m["external_inputs"]),j.sha(a.output),flush=True)
if __name__=="__main__":
 p=argparse.ArgumentParser()
 for k in ("archive","aux","history","output","negative"):p.add_argument(k,type=pathlib.Path)
 main(p.parse_args())
