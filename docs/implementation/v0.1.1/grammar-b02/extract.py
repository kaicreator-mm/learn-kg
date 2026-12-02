"""Extract owner-local source PDFs with pypdf==5.9.0. Keep all PDF/page text local."""
import argparse, hashlib, json, pathlib
from pypdf import PdfReader, __version__
p=argparse.ArgumentParser();p.add_argument('--inputs',type=pathlib.Path,required=True);a=p.parse_args()
assert __version__=='5.9.0'
manifest=json.loads((a.inputs/'manifest.json').read_text()); assert len(manifest)==5
pins=json.loads((pathlib.Path(__file__).parent/'build-results.json').read_text())['pdfs']
for x,pin in zip(manifest,pins):
 f=a.inputs/x['file']; assert hashlib.sha256(f.read_bytes()).hexdigest()==x['sha256']==pin['source_sha256']; pages=[pg.extract_text() or '' for pg in PdfReader(f).pages]; assert len(pages)==pin['pages']; assert sum(bool(s.strip()) for s in pages)==pin['text_pages']; assert sum(map(len,pages))==pin['chars']; (a.inputs/(x['file']+'.text.json')).write_text(json.dumps(pages,ensure_ascii=False),encoding='utf8')
 print(x['file'],len(pages),sum(bool(s.strip()) for s in pages))
