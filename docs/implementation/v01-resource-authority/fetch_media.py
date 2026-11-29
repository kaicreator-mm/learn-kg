"""Fetch exactly two publicly listed Git blobs; do not copy them into the repository."""
import json,sys,hashlib,subprocess,base64
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2]
def main():
 assert len(sys.argv)==2
 d=Path(sys.argv[1]).resolve();assert not d.is_relative_to(ROOT)
 d.mkdir(parents=True,exist_ok=True)
 data=json.loads((HERE/'resources.json').read_text())['mirror'];repo=data['repo']
 tree=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/trees/{data["commit"]}?recursive=1']))
 assert not tree['truncated']
 paths={x['path']:x for x in tree['tree']}
 for item in data['items']:
  z=paths[item['path']];assert z['sha']==item['blob'] and z['size']==item['bytes']
  raw=base64.b64decode(json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/git/blobs/{item["blob"]}']))['content'])
  assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
  p=d/item['file'];assert not p.is_symlink();p.write_bytes(raw)
  print(item['id'],item['sha256'])
if __name__=='__main__':main()
