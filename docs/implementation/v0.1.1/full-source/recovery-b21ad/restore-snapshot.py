#!/usr/bin/env python3
"""Verify and extract the frozen B21AD recovery snapshot into a new directory."""
import argparse
import hashlib
import json
import pathlib
import zipfile

SHA256 = "30e7796a89b69b73c859c72051f76ae5e2190eef2ec37ac4e564473d19d81a25"
HEAD = "a524e9f2f4213b37266022119ef3c4af44389adf"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=pathlib.Path)
    p.add_argument("destination", type=pathlib.Path)
    a = p.parse_args()
    require(hashlib.sha256(a.archive.read_bytes()).hexdigest() == SHA256, "archive hash mismatch")
    require(not a.destination.exists(), "destination must not exist")
    with zipfile.ZipFile(a.archive) as z:
        require(z.testzip() is None, "corrupt ZIP")
        m = json.loads(z.read("snapshot-manifest.json"))
        require(m["frozen_head"] == HEAD and m["batch"] == "b21ad", "snapshot identity mismatch")
        names = [e["path"] for e in m["files"]]
        require(len(names) == len(set(names)), "duplicate manifest path")
        require(len(z.namelist()) == len(names) + 1 and set(z.namelist()) == set(names) | {"snapshot-manifest.json"}, "ZIP contents mismatch")
        for e in m["files"]:
            name = e["path"]
            path = pathlib.PurePosixPath(name)
            require(not path.is_absolute() and all(x not in ("", ".", "..") for x in name.split("/")) and chr(92) not in name, "unsafe path")
            b = z.read(name)
            require(len(b) == e["bytes"] and hashlib.sha256(b).hexdigest() == e["sha256"], name + ": digest mismatch")
        a.destination.mkdir(parents=True)
        for name in names + ["snapshot-manifest.json"]:
            dst = a.destination / name
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(z.read(name))
    print("RESTORED", len(names), "files", HEAD)

if __name__ == "__main__":
    main()
