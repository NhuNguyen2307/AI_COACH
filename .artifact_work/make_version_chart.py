from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
P=Path('.artifact_work/figures')
def f(n,b=False):
 p='C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf'
 try:return ImageFont.truetype(p,n)
 except:return ImageFont.load_default()
vals=[35.7,52.2,26.0,41.7,40.9]; tols=[3,6,3,3,3]; clips=[23,23,30,23,23]
im=Image.new('RGB',(1300,640),'white'); d=ImageDraw.Draw(im)
d.text((50,30),'Lịch sử chỉ số OOF của mô hình phân pha',font=f(36,True),fill='#1F4E79')
d.text((50,85),'Biên đúng trung bình trên clip; xem chú thích dung sai và quy mô mẫu',font=f(22),fill='#536779')
x0=220; maxw=750
for i,(v,t,c) in enumerate(zip(vals,tols,clips)):
 y=165+i*85; d.text((55,y+12),f'v{i+1}',font=f(24,True),fill='#203040'); w=maxw*v/60
 col='#2A9D8F' if t==3 else '#E9C46A'
 d.rounded_rectangle((x0,y,x0+w,y+50),radius=12,fill=col)
 d.text((x0+w+15,y+10),f'{v:.1f}%   |   ±{t} frame   |   {c} clip/người',font=f(20,True),fill='#203040')
d.rounded_rectangle((55,595,1245,628),radius=12,fill='#EEF4F8')
d.text((75,596),'Không so trực tiếp v2 (dung sai ±6) hoặc v3 (n=30) với các phiên bản ±3 frame, n=23.',font=f(18,True),fill='#1F4E79')
im.save(P/'model_versions.png')
