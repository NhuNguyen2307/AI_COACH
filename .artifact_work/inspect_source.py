from docx import Document
from docx.oxml.ns import qn
from zipfile import ZipFile
from pathlib import Path
from PIL import Image
src=Path('C:/Users/FPTSHOP/Desktop/TAILIEUJDATADUAN.docx')
d=Document(src)
for i,p in enumerate(d.paragraphs[:50]):
    text=p.text.strip().replace('\n',' ')[:250]
    drawings=len(p._p.xpath('.//w:drawing'))
    if text or drawings: print(i,repr(text),'drawings=',drawings)
out=Path('.artifact_work/source_images');out.mkdir(parents=True,exist_ok=True)
with ZipFile(src) as z:
 for name in z.namelist():
  if name.startswith('word/media/'):
   dest=out/Path(name).name; dest.write_bytes(z.read(name))
   try:
    im=Image.open(dest); print('IMAGE',dest,im.size,im.format)
   except Exception as e: print('IMAGE',dest,e)
