from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
P=Path('.artifact_work/figures'); P.mkdir(parents=True,exist_ok=True)
def f(n,b=False):
 p='C:/Windows/Fonts/arialbd.ttf' if b else 'C:/Windows/Fonts/arial.ttf'
 try:return ImageFont.truetype(p,n)
 except:return ImageFont.load_default()
blue='#1F4E79'; gray='#536779'; green='#2A9D8F'; gold='#E9C46A'; red='#E76F51'; white='#FFFFFF'; dark='#203040'
labels=['Bắt đầu: Vào chỗ','Bắt đầu: Tĩnh','Bắt đầu: Bộc phát','Bắt đầu: Chạy lao','Kết thúc pha cuối']
vals=[13.0,52.2,47.8,60.9,30.4]
im=Image.new('RGB',(1450,680),white); d=ImageDraw.Draw(im)
d.text((55,30),'Đánh giá phân pha tự động v5',font=f(38,True),fill=blue)
d.text((55,88),'Tỷ lệ biên nằm trong dung sai ±3 frame, đánh giá ngoài fold theo người',font=f(23),fill=gray)
x0=430; maxw=710
for i,(lab,v) in enumerate(zip(labels,vals)):
 y=175+i*90; d.text((55,y+12),lab,font=f(22,True),fill=dark); w=maxw*v/100
 color=green if v>=60 else gold if v>=40 else red
 d.rounded_rectangle((x0,y,x0+w,y+52),radius=12,fill=color)
 d.text((x0+w+16,y+11),f'{v:.1f}%',font=f(22,True),fill=dark)
d.text((55,645),'Tổng hợp theo clip: 40,9% biên đúng trong dung sai (bootstrap CI 95%: 31,3–51,3%).',font=f(20,True),fill=blue)
im.save(P/'phase_model_eval.png')
# training path
W,H=1500,640; im=Image.new('RGB',(W,H),white); d=ImageDraw.Draw(im)
d.text((50,30),'Dữ liệu huấn luyện và triển khai mô hình phân pha',font=f(36,True),fill=blue)
rows=[
('TẬP NHÃN','*.phases.json\nmanual / đã duyệt'),('POSE CACHE','COCO-17 theo frame\n+ FPS / confidence'),('ĐẶC TRƯNG','Góc, vận tốc, tỉ lệ\n+ cửa sổ thời gian'),('HUẤN LUYỆN','LightGBM 6 lớp\n+ trọng số gần biên'),('GIẢI MÃ','HSMM + prior thời lượng\n+ confidence biên'),('ĐÁNH GIÁ','LOPO theo người\n+ bootstrap CI'),('PHÁT HÀNH','models/phase_segmenter\nregistry v5')]
xs=[25,235,445,655,865,1075,1285]; y=180; bw=180; bh=180
for i,(title,sub) in enumerate(rows):
 x=xs[i]; col=['#4472C4','#2A9D8F','#6A8CAF','#E9C46A','#F4A261','#E76F51','#1F4E79'][i]
 d.rounded_rectangle((x,y,x+bw,y+bh),radius=18,fill='#F2F6FA',outline=col,width=4)
 d.text((x+12,y+25),title,font=f(20,True),fill=col)
 for j,line in enumerate(sub.split('\n')):d.text((x+12,y+75+j*36),line,font=f(18),fill=dark)
 if i<6:
  xx=x+bw+3; yy=y+bh//2; d.line((xx,yy,xs[i+1]-13,yy),fill=gray,width=5);d.polygon([(xs[i+1]-13,yy-9),(xs[i+1],yy),(xs[i+1]-13,yy+9)],fill=gray)
d.rounded_rectangle((80,450,1420,590),radius=18,fill='#EEF4F8',outline='#CCD9E4',width=2)
d.text((115,475),'Tập metadata v5 ghi nhận: 23 clip, 23 người, nhãn nguồn manual, backend LightGBM.',font=f(23,True),fill=blue)
d.text((115,525),'Kết quả OOF là đánh giá chéo theo người; model cuối cùng sau đó được fit lại trên toàn bộ nhãn được duyệt.',font=f(20),fill=dark)
im.save(P/'phase_model_training.png')
