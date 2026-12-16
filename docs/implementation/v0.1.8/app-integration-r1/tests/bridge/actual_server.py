"""Actual installed SDK local server for AP02 independent Node probe."""
import argparse
import json
import pathlib
import os
from learn_kg_consumer import configured, build_server, CAPABILITY_HEADER

def main():
    p=argparse.ArgumentParser()
    for k in ("repo","restored","catalog","ready"):p.add_argument("--"+k,type=pathlib.Path,required=True)
    a=p.parse_args()
    sdk=configured(a.repo,a.restored,a.catalog,delivery_timeout=2)
    srv,token=build_server(sdk.command)
    # Ready file is a temporary local transport bootstrap, not a persistent consumer progress file.
    fd=os.open(a.ready,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:json.dump(dict(endpoint="http://127.0.0.1:"+str(srv.server_port)+"/command",headers={CAPABILITY_HEADER:token}),f)
    try:srv.serve_forever()
    finally:srv.server_close()

if __name__=="__main__":main()
