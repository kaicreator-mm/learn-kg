#!/usr/bin/env python3
"""Restore B21AD materialized knowledge from the frozen v0.1.1 lineage.

This is a recovery tool, not an acceptance runner. Historical materialization
stops before the database import only when the resulting bytes match the
previously published manifest. B21J (ledger generated after import) and B21AD
run their unchanged complete builders. All artifacts are human-readable.
"""
import argparse
import ast
import hashlib
import json
import pathlib
import runpy
import subprocess
import sys

FROZEN_HEAD = "a524e9f2f4213b37266022119ef3c4af44389adf"
ARCHIVE_SHA = "336935d561a101b95469b9dd36749ba509c33397500932e3d8d43f8f87c6906f"
CHAIN = """b19a b20a b20b b20c b21a b21b b19b b22a b21c b21d b21f b19c
b20d b21g b21h b21j b21k b21l b21m b18a b21n b21o b21p b21q b21r b21s
b21t b18b b19d b21u b21v b21w b21x b21y b21z b21aa b21ab b21ac b21ad""".split()
# B21J writes its coverage ledger after running DB01, so it is replayed whole.
FULL_REPLAY = {"b21j", "b21ad"}
INDEX = None
REL = pathlib.Path("docs/implementation/v0.1.1/full-source")
K = pathlib.Path("knowledge/v0.1.1")


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def original(root, path):
    if INDEX is not None:
        b = (root / path).read_bytes()
        got = hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest()
        require(got == INDEX[path.as_posix()], str(path) + ": frozen blob mismatch")
        return b
    return git(root, "show", FROZEN_HEAD + ":" + path.as_posix())


def receipt(root, batch):
    # Read frozen Git objects, not receipts potentially overwritten by replay.
    r = json.loads(original(root, REL / (batch + "-import-receipt.json")))
    require("manifest_sha256" in r, batch + ": receipt has no manifest pin")
    return r


def verify(root, batch, r):
    pkg = root / K / ("chinese-integrated-" + batch)
    mp = pkg / "chinese.manifest.json"
    require(mp.is_file() and sha(mp) == r["manifest_sha256"], batch + ": manifest mismatch")
    m = json.loads(mp.read_text())
    count = 0
    for f in m["files"]:
        p = pkg / f["path"]
        require(p.resolve().is_relative_to(pkg.resolve()), "unsafe manifest path")
        require(p.is_file() and sha(p) == f["sha256"], str(p) + ": blob mismatch")
        if f["format"] == "JSONL_RECORDS":
            n = sum(1 for _ in p.open("rb"))
            require(n == f["record_count"], str(p) + ": count mismatch")
            count += n
    if "total_chinese_records" in r:
        require(count == r["total_chinese_records"], batch + ": total mismatch")
    if "ledger_sha256" in r:
        require(sha(pkg / "coverage-ledger.jsonl") == r["ledger_sha256"], batch + ": ledger mismatch")
    # Every external evidence dependency must match the manifest pin.
    for dep in m.get("dependencies", []):
        matches = []
        for p in (root / K).glob("*/evidence.manifest.json"):
            d = json.loads(p.read_text())
            if (d["package_id"], d["version"]) == (dep["package_id"], dep["version"]):
                matches.append(p)
        require(len(matches) == 1 and sha(matches[0]) == dep["manifest_sha256"],
                batch + ": dependency manifest mismatch")
        for f in json.loads(matches[0].read_text())["files"]:
            p = matches[0].parent / f["path"]
            require(p.resolve().is_relative_to(matches[0].parent.resolve()), "unsafe evidence path")
            require(p.is_file() and sha(p) == f["sha256"], str(p) + ": evidence blob mismatch")
    return count


def importer_line(path):
    tree = ast.parse(path.read_text(), filename=str(path))
    calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
             and ((isinstance(n.func, ast.Name) and n.func.id == "Importer")
                  or (isinstance(n.func, ast.Attribute) and n.func.attr == "Importer"))]
    require(len(calls) == 1, str(path) + ": expected one importer boundary")
    return calls[0].lineno


class Materialized(BaseException):
    pass


def materialize(path, archive, full):
    code = path.read_text()
    argv = [str(path)]
    if "--source-archive" in code:
        argv += ["--source-archive", str(archive)]
    if full:
        subprocess.run([sys.executable, *argv], check=True)
        return
    line = importer_line(path)
    # No modifications to the historical builder, no simulated database result.
    # Stop precisely before importer construction; independent byte checks
    # below are mandatory. Never label this as a fresh SQLite acceptance.
    old_argv = sys.argv
    prev_trace = sys.gettrace()
    old_path = sys.path[:]
    filename = str(path.resolve())

    def trace(frame, event, arg):
        if frame.f_code.co_filename != filename:
            return None
        if event == "line" and frame.f_lineno == line:
            raise Materialized
        return trace

    stopped = False
    try:
        sys.argv = argv
        sys.settrace(trace)
        runpy.run_path(filename, run_name="__main__")
    except Materialized:
        stopped = True
    finally:
        sys.settrace(prev_trace)
        sys.argv = old_argv
        sys.path[:] = old_path
    require(stopped, str(path) + ": materialization boundary not reached")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--root", type=pathlib.Path, required=True)
    p.add_argument("--source-archive", type=pathlib.Path, required=True)
    p.add_argument("--through", choices=CHAIN, default="b21ad")
    p.add_argument("--plan", action="store_true")
    p.add_argument("--frozen-index", type=pathlib.Path)
    p.add_argument("--receipt", type=pathlib.Path)
    a = p.parse_args()
    global INDEX
    root = a.root.resolve()
    if a.frozen_index:
        i = json.loads(a.frozen_index.read_text())
        require(i["frozen_head"] == FROZEN_HEAD and i["tree"] == "588a23830f90664f65f5a582d9c7b0eb46623697", "index identity")
        INDEX = i["blobs"]
        for name in INDEX:
            original(root, pathlib.Path(name))
    archive = a.source_archive.resolve()
    require(sha(archive) == ARCHIVE_SHA, "B17 source archive mismatch")
    # Exact frozen builder and receipt identity, even if the current branch
    # contains a later recovery-tool-only commit.
    stages = CHAIN[:CHAIN.index(a.through) + 1]
    receipts = {}
    for b in stages:
        path = REL / ("build-" + b + ".py")
        require((root / path).read_bytes() == original(root, path), b + ": builder differs from frozen Git")
        receipts[b] = receipt(root, b)
        print("PLAN", b, "FULL_IMPORT" if b in FULL_REPLAY else "MATERIALIZE_VERIFY_BYTES",
              receipts[b]["manifest_sha256"], flush=True)
    if a.plan:
        return
    base = root / K / "chinese-integrated-b17b" / "chinese.manifest.json"
    require(sha(base) == "0503a73a2857f0970ca72040eda42cc2129b53a200454833fb01c28eea18c6ee",
            "B17B base mismatch")
    results = []
    for b in stages:
        r = receipts[b]
        try:
            n = verify(root, b, r)
            mode = "EXISTING_BYTES_VERIFIED"
        except (OSError, ValueError, RuntimeError, KeyError):
            materialize(root / REL / ("build-" + b + ".py"), archive, b in FULL_REPLAY)
            n = verify(root, b, r)
            mode = "FULL_IMPORT_AND_BYTES" if b in FULL_REPLAY else "RESTORED_BYTES_ONLY"
        # Latest requested stage must have its real complete builder run if it
        # is the final B21AD, including when restored bytes already existed.
        if b == "b21ad":
            if mode == "EXISTING_BYTES_VERIFIED":
                materialize(root / REL / ("build-" + b + ".py"), archive, True)
                n = verify(root, b, r)
                mode = "FULL_IMPORT_AND_BYTES"
            rp = root / REL / (b + "-import-receipt.json")
            require(rp.read_bytes() == original(root, REL / rp.name), "B21AD import receipt differs")
        results.append({"batch": b, "mode": mode, "records": n, "manifest_sha256": r["manifest_sha256"]})
        print("VERIFIED", b, mode, n, flush=True)
    if a.receipt:
        a.receipt.write_text(json.dumps({"frozen_head": FROZEN_HEAD, "source_archive_sha256": ARCHIVE_SHA,
                                       "stages": results}, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()

