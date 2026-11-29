"""Pinned official consult-only scanned PDF acquisition and finite page evidence.
Actual manual visual adjudication remains separate from machine identity checks.
"""
import sys,json,hashlib,io
from pathlib import Path
import pypdfium2 as pdfium
from PIL import Image
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=Path(sys.argv[1]);assert p.stat().st_size==51104405 and sha(p)=='e451fdf0899d9267bbd122db66e7e75bdd2851ad1e6732e47b6e960290d73a63'
 d=pdfium.PdfDocument(p);assert len(d)==260 and str(pdfium.PYPDFIUM_INFO)=='4.30.0'
 loc=[]
 for n in (0,6,7):
  page=d[n];t=page.get_textpage().get_text_bounded();assert not t.strip()
  b=io.BytesIO();page.render(scale=0.85).to_pil().convert('RGB').save(b,format='JPEG',quality=65)
  loc.append(dict(pdf_page_index_zero_based=n,pdf_page_number_one_based=n+1,printed_label=None if n==0 else str(n-5),render_sha256=hashlib.sha256(b.getvalue()).hexdigest(),embedded_text_sha256=hashlib.sha256(t.encode()).hexdigest(),visual_review='AUTHOR_MANUAL_LIMITED_VISUAL_CHECK'))
 # New source evidence for existing scoped knowledge, not new normative approval.
 claims=[
 dict(requirement='H07.05.02.RQ01',locator=[0,6],statement='该查阅版封面明确标识GF 0025—2021、发布及实施日期；正文第1节将该规范用于国际中文教育教学、学习、测试与评价的参考。规范身份与某次HSK考试版本身份不可自动等同。',negative='本次仅核验规范自身及适用范围；没有建立任意考试版本的等级换算或完整映射。'),
 dict(requirement='H07.02.03.RQ01',locator=[6,7],statement='正文术语及初等一级描述分别组织语言交际能力、话题任务内容和量化指标；话题与任务结合具体交际情境，指标不等于已观察到的任务表现。',negative='不以话题或数量指标推出学习者能力、实际评分或跨场景泛化。'),
 dict(requirement='H07.01.03.RQ01',locator=[0,6],statement='该规范采用三等九级；语言基本要素指标与交际技能描述分别记录。以规范编号、出版日期、实施日期和精确文件摘要标识本次查阅副本。',negative='三等九级不等于任意HSK版本或CEFR的同号等级；未核验其他版本正文。')]
 out=dict(status='AUTHOR_EXACT_SOURCE_ACQUIRED_LIMITED_VISUAL_SCOPE',source_url='https://www.moe.gov.cn/jyb_xwfb/gzdt_gzdt/s5987/202103/W020210329527301787356.pdf',sha256=sha(p),bytes=p.stat().st_size,pdf_pages=len(d),render_engine='pypdfium2 4.30.0 / Pillow 11.3.0',render_scale=0.85,cover=dict(normative_id='GF 0025—2021',published='2021-03-24',effective='2021-07-01',issuer=['中华人民共和国教育部','国家语言文字工作委员会'],watermark='仅供查阅'),locators=loc,source_predicates=claims,qualification='PENDING_INDEPENDENT_VISUAL_REVIEW',rights='HOLD_CONSULT_ONLY_NOT_PUBLICATION_GRANT',full_RQ_closure=0,prior_source_replacement='NOT_PERFORMED',raw_pdf_and_render_committed=False)
 (H/'source-receipt.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
 print('SOURCE',len(d),len(loc),len(claims),sha(p))
if __name__=='__main__':main()
