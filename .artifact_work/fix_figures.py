from pathlib import Path
p=Path('.artifact_work/make_figures.py'); s=p.read_text(encoding='utf-8')
start=s.index("# panels\n")
end=s.index("im.save(P/'video_quality.png')")
new="""# panels\nfor x0,title,data,colors,is_fps in [(70,'Độ phân giải', [('1080p',13),('720p',2),('~480p',2),('360p',6)],[BLUE2,TEAL,GOLD,RED],False),(790,'Tốc độ khung hình', [('60 FPS',6),('30 FPS',16),('25 FPS',1)],[TEAL,BLUE2,ORANGE],True)]:\n    d.text((x0,125),title,font=font(28,True),fill=DARK); xbar=x0+(155 if is_fps else 145); maxw=360 if is_fps else 370; scale=16 if is_fps else 13\n    for i,(lab,val) in enumerate(data):\n        y=205+i*105; d.text((x0,y+14),lab,font=font(23),fill=DARK); w=maxw*val/scale\n        rounded(d,(xbar,y,xbar+w,y+54),colors[i],r=14,w=1)\n        label=f'{val} video | {val/23*100:.1f}%'\n        if w>180:\n            d.text((xbar+12,y+12),label,font=font(20,True),fill=WHITE)\n        else:\n            d.text((xbar+w+12,y+12),label,font=font(19,True),fill=DARK)\n    d.line((xbar,610,xbar+maxw,610),fill='#B7C6D4',width=2)\n    d.text((xbar,630),'0',font=font(17),fill=GRAY); d.text((xbar+maxw-25,630),'13' if not is_fps else '16',font=font(17),fill=GRAY)\n"""
s=s[:start]+new+s[end:]
p.write_text(s,encoding='utf-8')
p=Path('.artifact_work/create_report.py'); s=p.read_text(encoding='utf-8')
needle="bullet('Duy trì ánh sáng và nền tương phản; dùng FPS 30 trở lên nếu có thể, vì 25 FPS làm mốc thời gian thô hơn.')"
assert needle in s
s=s.replace(needle,needle+"\nfigure('camera_setup.png','Hình 4. Minh họa bố trí camera bên hông. Hình mô tả nguyên tắc đặt máy và không phải ảnh chụp từ bộ dữ liệu.',6.5)")
p.write_text(s,encoding='utf-8')
