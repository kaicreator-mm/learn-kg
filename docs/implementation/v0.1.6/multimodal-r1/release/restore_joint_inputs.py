"""Restore MM05 exact inputs, without relying on a prior worker's temporary cache.
Run on an authorized CPU host; no runtime comparison or learner qualification.
Only the three already-scoped WAV files are retrieved. No credentials are managed here.
"""
import argparse, hashlib, json, pathlib, shutil, subprocess
P = pathlib.Path
ROOT = P(__file__).resolve().parents[1]
REPO = ROOT.parents[3]
MANIFEST = REPO/"docs/implementation/v0.1.5/decision-r1/release/candidate-manifest.json"
MANIFEST_SHA = "fbdff9a75332d806b1679975c2b4c3b612ca4a86d2cb938de0018fe8e6af2a0d"
AUDIO_PATHS = {
    "LKGA-0001":"G01/audio/LKGA-0001.wav",
    "LKGA-0002":"G01/audio/LKGA-0002.wav",
    "LKGA-0011":"G03/audio/LKGA-0011.wav",
}
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def require(ok, why):
    if not ok:
        raise ValueError(why)
def exact_file(src, expected):
    data = src.read_bytes()
    require(sha(data)==expected, "hash mismatch: "+str(src))
    return data
def safe_rel(p):
    x = P(p)
    require(not x.is_absolute() and ".." not in x.parts and bool(x.parts), "unsafe relative path")
    return x
def put(dst, raw, expected):
    require(sha(raw)==expected, "source digest mismatch: "+str(dst))
    if dst.exists():
        exact_file(dst,expected)
        return
    dst.parent.mkdir(parents=True,exist_ok=True)
    with dst.open("xb") as f:
        f.write(raw)
def git(src,*args):
    return subprocess.check_output(["git","-C",str(src),*args])
def runtime_external_pins(manifest, prior):
    """Derive the transitive history pins from the frozen selected-evidence contract."""
    original = manifest["external_inputs"]
    require(len(original)==28,"original external denominator")
    pins = {}
    def add(root, commit, path, digest):
        safe_rel(path)
        require(root in ("aux","history") and len(commit)==40 and all(q in "0123456789abcdef" for q in commit),"invalid source commit")
        require(len(digest)==64 and all(q in "0123456789abcdef" for q in digest),"invalid digest")
        k = (root,commit,path)
        require(k not in pins or pins[k]==digest,"conflicting external pin: "+path)
        pins[k] = digest
    for x in original:
        add(x["root"],x["commit"],x["path"],x["sha256"])
    require(len(pins)==28,"duplicate original external identity")
    selected = "intake/selected-evidence.json"
    ev = json.loads(exact_file(prior/selected,manifest["package_files_sha256"][selected]))
    require(len(ev["anchors"])==18,"selected historical anchor denominator")
    history = set()
    for anchor in ev["anchors"]:
        for q in [anchor["locator"],*[x["locator"] for x in anchor["direct_dependencies"]],*anchor["authoring_provenance"]]:
            digest = q.get("file_sha256",q.get("sha256"))
            add("history",q["commit"],q["path"],digest)
            history.add(("history",q["commit"],q["path"]))
    require(len(history)==24 and len(pins)==48,"transitive external denominator")
    return [dict(root=k[0],commit=k[1],path=k[2],sha256=v) for k,v in sorted(pins.items())]

def restore(a):
    m = json.loads(exact_file(MANIFEST,MANIFEST_SHA))
    require(len(m["package_files_sha256"])==65 and len(m["external_inputs"])==28,"manifest denominator")
    prior=MANIFEST.parent.parent
    for rel,h in m["package_files_sha256"].items():
        exact_file(prior/safe_rel(rel),h)
    a.output.mkdir(parents=True,exist_ok=True)
    require(a.output.resolve()!=REPO.resolve() and REPO.resolve() not in a.output.resolve().parents,"output must be outside checkout")
    archive=a.output/"archive.zip"
    put(archive,exact_file(a.archive,m["archive_sha256"]),m["archive_sha256"])
    external = runtime_external_pins(m,prior)
    fetched=set()
    for x in external:
        rel=safe_rel(x["path"]); c=x["commit"]
        require(x["root"] in ("aux","history") and len(c)==40 and all(q in "0123456789abcdef" for q in c),"invalid pin")
        dst=a.output/"inputs"/x["root"]/c/rel
        if dst.exists():
            exact_file(dst,x["sha256"])
            continue
        try:
            data=git(a.git_source,"cat-file","blob",c+":"+x["path"])
        except subprocess.CalledProcessError:
            require(a.fetch_missing and c not in fetched,"missing pinned Git object: "+c)
            subprocess.run(["git","-C",str(a.git_source),"fetch","--no-tags","--depth=1","origin",c],check=True)
            fetched.add(c)
            data=git(a.git_source,"cat-file","blob",c+":"+x["path"])
        put(dst,data,x["sha256"])
    ref=json.loads((ROOT/"reference/reference-r1.json").read_bytes())
    audio={c["inputs"]["identity"]["asset_id"]:c["expected"]["actual_sha256"] for c in ref["cases"] if c["kind"]=="actual_audio"}
    require(set(audio)==set(AUDIO_PATHS),"audio scope changed")
    md=a.output/"media";md.mkdir(exist_ok=True)
    for asset,h in audio.items():
        dst=md/(h+".wav")
        if dst.exists():
            exact_file(dst,h)
            continue
        if a.media_source:
            src=a.media_source/(h+".wav")
            if not src.exists():
                src=a.media_source/(asset+".wav")
            put(dst,exact_file(src,h),h)
        else:
            require(a.drive_root is not None,"supply media source or authorized rclone root")
            tmp=md/(h+".download")
            require(not tmp.exists(),"partial download exists: "+str(tmp))
            try:
                subprocess.run(["rclone","copyto",a.drive_root.rstrip("/")+"/"+AUDIO_PATHS[asset],str(tmp),"--contimeout","8s","--timeout","20s","--retries","1","--low-level-retries","1"],check=True)
                put(dst,exact_file(tmp,h),h)
            finally:
                tmp.unlink(missing_ok=True)
    require({p.name for p in md.glob("*.wav")}=={h+".wav" for h in audio.values()},"unexpected audio file")
    for x in external:
        exact_file(a.output/"inputs"/x["root"]/x["commit"]/safe_rel(x["path"]),x["sha256"])
    print(json.dumps({"status":"INPUT_RESTORE_PASS","package_pins":65,"external_pins":28,"transitive_history_pins":20,"total_external_pins":48,"archive_sha256":m["archive_sha256"],"media_pins":audio,"runtime_comparison":"NOT_RUN","output":str(a.output.resolve())},sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=P,required=True)
    p.add_argument("--git-source",type=P,default=REPO)
    p.add_argument("--fetch-missing",action="store_true")
    p.add_argument("--media-source",type=P)
    p.add_argument("--drive-root")
    p.add_argument("--output",type=P,required=True)
    restore(p.parse_args())
