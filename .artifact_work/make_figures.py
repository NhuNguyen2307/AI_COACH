from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
P=Path('.artifact_work/figures'); P.mkdir(parents=True,exist_ok=True)
BLUE='#1F4E79'; BLUE2='#4472C4'; TEAL='#2A9D8F'; GOLD='#E9C46A'; ORANGE='#F4A261'; RED='#E76F51'; PALE='#F2F6FA'; DARK='#203040'; GRAY='#607080'; WHITE='#FFFFFF'
def font(sz,bold=False):
    path='C:/Windows/Fonts/arialbd.ttf' if bold else 'C:/Windows/Fonts/arial.ttf'
    try:return ImageFont.truetype(path,sz)
    except:return ImageFont.load_default()
def rounded(d,xy,fill,outline=None,r=18,w=3): d.rounded_rectangle(xy,radius=r,fill=fill,outline=outline,width=w)
def centered(d,xy,text,f,fill=DARK,spacing=6):
    x1,y1,x2,y2=xy; bb=d.multiline_textbbox((0,0),text,font=f,spacing=spacing,align='center'); tw=bb[2]-bb[0]; th=bb[3]-bb[1]
    d.multiline_text((x1+(x2-x1-tw)/2,y1+(y2-y1-th)/2),text,font=f,fill=fill,spacing=spacing,align='center')
# quality chart
im=Image.new('RGB',(1500,720),WHITE); d=ImageDraw.Draw(im); d.text((60,35),'Chất lượng video HLV (n = 23)',font=font(38,True),fill=BLUE)
# panels
for x0,title,data,colors,is_fps in [(70,'Độ phân giải', [('1080p',13),('720p',2),('~480p',2),('360p',6)],[BLUE2,TEAL,GOLD,RED],False),(790,'Tốc độ khung hình', [('60 FPS',6),('30 FPS',16),('25 FPS',1)],[TEAL,BLUE2,ORANGE],True)]:
    d.text((x0,125),title,font=font(28,True),fill=DARK); xbar=x0+(155 if is_fps else 145); maxw=360 if is_fps else 370; scale=16 if is_fps else 13
    for i,(lab,val) in enumerate(data):
        y=205+i*105; d.text((x0,y+14),lab,font=font(23),fill=DARK); w=maxw*val/scale
        rounded(d,(xbar,y,xbar+w,y+54),colors[i],r=14,w=1)
        label=f'{val} video | {val/23*100:.1f}%'
        if w>180:
            d.text((xbar+12,y+12),label,font=font(20,True),fill=WHITE)
        else:
            d.text((xbar+w+12,y+12),label,font=font(19,True),fill=DARK)
    d.line((xbar,610,xbar+maxw,610),fill='#B7C6D4',width=2)
    d.text((xbar,630),'0',font=font(17),fill=GRAY); d.text((xbar+maxw-25,630),'13' if not is_fps else '16',font=font(17),fill=GRAY)
im.save(P/'video_quality.png')
# pipeline flow
W,H=1600,680; im=Image.new('RGB',(W,H),WHITE); d=ImageDraw.Draw(im); d.text((55,30),'Dòng chảy dữ liệu AI Coach',font=font(38,True),fill=BLUE)
items=[('1','Video +\nmetadata'),('2','Pose theo\nkhung hình'),('3','Phân pha +\nngười duyệt'),('4','Đặc trưng\ntheo pha'),('5','YAML +\nquality gate'),('6','Điểm +\nphản hồi'),('7','Lưu phiên /\nTXT / PDF')]
xs=[40,265,490,715,940,1165,1390]; y=180; bw=175; bh=165
for i,(n,label) in enumerate(items):
    x=xs[i]; col=[BLUE2,TEAL,'#6A8CAF',GOLD,ORANGE,RED,BLUE][i]
    rounded(d,(x,y,x+bw,y+bh),PALE,outline=col,r=22,w=4)
    d.ellipse((x+65,y-24,x+110,y+21),fill=col)
    centered(d,(x+65,y-24,x+110,y+21),n,font(22,True),WHITE)
    centered(d,(x+10,y+35,x+bw-10,y+bh-10),label,font(23,True),DARK)
    if i<len(items)-1:
        x1=x+bw+8; yy=y+bh//2; d.line((x1,yy,xs[i+1]-15,yy),fill=GRAY,width=6); d.polygon([(xs[i+1]-15,yy-12),(xs[i+1],yy),(xs[i+1]-15,yy+12)],fill=GRAY)
# lower notes
for i,tx in enumerate(['MP4/MOV + FPS','COCO17 + confidence','*.phases.json','góc, tỉ lệ, sự kiện','min/max, tolerance, weights','điểm, confidence, cờ','video_id + phiên bản cấu hình']):
    x=xs[i]; centered(d,(x-10,385,x+bw+10,470),tx,font(17),GRAY)
rounded(d,(95,535,1505,630),'#EEF4F8',outline='#CCD9E4',r=18,w=2)
centered(d,(115,545,1485,620),'Video nguồn  →  dữ liệu dẫn xuất có thể truy vết: pose  →  nhãn pha  →  đặc trưng  →  điểm',font(24,True),BLUE)
im.save(P/'data_flow.png')
# camera illustration
W,H=1300,700; im=Image.new('RGB',(W,H),WHITE); d=ImageDraw.Draw(im); d.text((50,30),'Minh họa bố trí quay bên hông',font=font(38,True),fill=BLUE)
# ground & direction
d.line((95,570,1210,570),fill='#7D8B99',width=5); d.line((880,620,1130,620),fill=TEAL,width=7); d.polygon([(1130,605),(1160,620),(1130,635)],fill=TEAL); d.text((905,640),'Hướng chạy',font=font(21,True),fill=TEAL)
# runner stick figure at x 770; head/torso
# head
d.ellipse((750,180,810,240),outline=BLUE,width=8)
# body running lean
d.line((775,240,735,360),fill=BLUE,width=12)
# arms
d.line((755,275,680,305),fill=BLUE,width=10); d.line((680,305,640,270),fill=BLUE,width=10)
d.line((750,280,825,300),fill=BLUE,width=10); d.line((825,300,860,265),fill=BLUE,width=10)
# legs
d.line((738,350,670,430),fill=BLUE,width=12); d.line((670,430,610,500),fill=BLUE,width=12)
d.line((740,350,815,405),fill=BLUE,width=12); d.line((815,405,875,480),fill=BLUE,width=12)
# camera tripod left
rounded(d,(160,260,310,360),PALE,outline=TEAL,r=14,w=5); d.rectangle((290,290,335,330),fill=TEAL); d.line((245,360,245,520),fill=GRAY,width=9); d.line((245,505,195,570),fill=GRAY,width=8); d.line((245,505,295,570),fill=GRAY,width=8); d.line((245,505,245,570),fill=GRAY,width=8)
# view line
for yy in [276,348]: d.line((335,yy,715,260 if yy<300 else 365),fill='#90B4A8',width=3)
# labels
d.text((105,205),'Camera cố định',font=font(26,True),fill=TEAL)
d.text((520,510),'Lấy trọn người, chừa lề khung',font=font(22,True),fill=DARK)
# right angle marker
# note box
rounded(d,(875,115,1210,300),'#F2F6FA',outline='#CCD9E4',r=18,w=2)
centered(d,(895,130,1190,285),'Ưu tiên góc gần\nvuông góc với hướng chạy\nTránh che khuất và ngược sáng',font(21,True),BLUE)
im.save(P/'camera_setup.png')
# phase timeline
W,H=1500,480; im=Image.new('RGB',(W,H),WHITE); d=ImageDraw.Draw(im); d.text((55,30),'Biên pha xác định khoảng frame được phân tích',font=font(36,True),fill=BLUE)
x0,x1=100,1400; yy=235; total=x1-x0; widths=[220,300,280,500]; cols=['#4472C4','#2A9D8F','#E9C46A','#F4A261']; names=['Vào chỗ\nvao_cho','Tĩnh / Sẵn sàng\nstatic','Xuất phát / Bộc phát\nsprint_start','Tăng tốc / Chạy lao\ndrive_phase']
x=x0
for w,c,n in zip(widths,cols,names):
    d.rectangle((x,yy,x+w,yy+105),fill=c); centered(d,(x+4,yy+5,x+w-4,yy+100),n,font(21,True),WHITE if c!='#E9C46A' else DARK); x+=w
# boundaries labels
bounds=[x0,x0+widths[0],x0+sum(widths[:2]),x0+sum(widths[:3]),x1]
for i,bx in enumerate(bounds):
    d.line((bx,yy-45,bx,yy+145),fill=DARK,width=3); d.ellipse((bx-9,yy-55,bx+9,yy-37),fill=RED)
    lab=['f0','b1','b2','b3','fN'][i]; d.text((bx-18,yy-95),lab,font=font(20,True),fill=RED)
d.line((x0,yy+155,x1,yy+155),fill=GRAY,width=4); d.polygon([(x1,yy+145),(x1+18,yy+155),(x1,yy+165)],fill=GRAY)
d.text((100,420),'Đặt / kéo biên trên timeline để duyệt đoạn phân tích; thao tác này không tạo video con mới.',font=font(21),fill=GRAY)
im.save(P/'phase_timeline.png')
print('created',*[str(x) for x in P.glob('*.png')])

