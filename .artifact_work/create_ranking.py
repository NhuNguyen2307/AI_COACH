from pathlib import Path
import re
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.formatting.rule import ColorScaleRule
from openpyxl.utils import get_column_letter

BASE = Path(r'C:\Users\FPTSHOP\Desktop\KLTN_AI_COACH\output\bao_cao_23_HLV\report')
SOURCE = BASE / 'tonghop.txt'
OUT = BASE / 'ranking_chi_tiet_HLV.xlsx'
TEXT = SOURCE.read_text(encoding='utf-8-sig')
phase_defs = {
    'vao_cho': ('Pha 1 - Vào chỗ', [('knee_front_angle','Góc gối chân trước','30–65°',12),('knee_back_angle','Góc gối chân sau','30–65°',12),('wrist_width_ratio','Độ rộng hai cổ tay / vai','0.60–1.20',0.25),('elbow_left','Góc khuỷu tay trái','155–180°',10),('elbow_right','Góc khuỷu tay phải','155–180°',10),('head_trunk_alignment','Độ thẳng hàng đầu–thân','100–170°',20)]),
    'static': ('Pha 2 - Sẵn sàng (static)', [('knee_front_angle','Góc gối chân trước','100–135°',12),('knee_back_angle','Góc gối chân sau','100–135°',12),('hip_above_shoulder_norm','Hông cao hơn vai (tỉ lệ theo thân)','0.22–0.44',0.12),('elbow_left','Góc khuỷu tay trái','155–180°',10),('elbow_right','Góc khuỷu tay phải','155–180°',10)]),
    'sprint_start': ('Pha 3 - Bộc phát', [('at_trunk_angle_vertical','Góc thân tại mốc bật so với phương đứng','40–95° (YAML hiện tại)',15),('leg_ground_angle','Góc chân–mặt đất khi kết thúc đạp','20–65°',15),('at_knee_front_angle','Góc gối chân trước tại mốc bật','80–180°',25)]),
    'drive_phase': ('Pha 4 - Chạy lao (tham khảo)', [('step_length_trend','Xu hướng độ dài bước','−1.0 đến 1.0',0.5),('cadence_trend','Xu hướng tần số bước','−1.0 đến 1.0',0.5),('contact_position_convergence','Hội tụ vị trí tiếp đất','−1.0 đến 1.0',0.5),('trunk_angle_vertical_trend','Xu hướng góc thân (độ/bước)','−15 đến 10',3)])}
records=[]
for block in re.split(r'(?=^===== coach_.*?\.txt =====\s*$)', TEXT, flags=re.M):
    mi=re.search(r'BAO CAO coach_(HLV\d+)_running_v001', block); mt=re.search(r'Diem tong:\s*([\d.]+)\s+do tin cay:\s*(\w+)', block)
    if not (mi and mt): continue
    rec={'coach':mi.group(1),'total':float(mt.group(1)),'confidence':{'high':'Cao','medium':'Trung bình','low':'Thấp'}.get(mt.group(2),mt.group(2)),'phase_scores':{},'features':{}}
    for ph in phase_defs:
        pm=re.search(rf'PHA {ph}\s+\(trong so [^)]+\)\s+\| cham diem: (True|False)\s+\| diem pha: ([\d.]+|n/a)',block)
        rec['phase_scores'][ph]=float(pm.group(2)) if pm and pm.group(2)!='n/a' else None
        start=block.find(f'PHA {ph} ')
        if start<0: continue
        end=block.find('\n====',start+1)
        if end<0: end=block.find('\nLuu y:',start)
        section=block[start:end if end>=0 else len(block)]
        for line in section.splitlines():
            m=re.match(r'\s*([a-z][a-z0-9_]*)\s+(PRIMARY|SECONDARY)\s+(-?[\d.]+-[\d.]+)\s+([\d.]+)\s+(NaN|[\d.]+)\s+(-|[\d.]+)\s*(TRONG|NGOAI(?:\s+[+-][\d.]+)?|KHONG DO)?',line)
            if not m: continue
            key,level,rng,tol,val,score,status=m.groups()
            rec['features'][(ph,key)]={'level':level,'range':rng,'tolerance':float(tol),'value':None if val=='NaN' else float(val),'score':None if score=='-' else float(score),'status':status or ('KHÔNG ĐO' if val=='NaN' else 'Trong khoảng')}
    records.append(rec)
records.sort(key=lambda r:(-r['total'],int(r['coach'][3:])))
rank=0; last=None
for i,r in enumerate(records,1):
    if last is None or abs(r['total']-last)>1e-9: rank=i
    r['rank']=rank; last=r['total']

wb=Workbook(); ws=wb.active; ws.title='Xếp hạng'; ws.sheet_view.showGridLines=False
ws['A1']='XẾP HẠNG HUẤN LUYỆN VIÊN'; ws['A1'].font=Font(name='Arial',size=14,bold=True,color='17365D')
ws.merge_cells('A2:L2'); ws['A2']='Xếp theo điểm tổng trong báo cáo nguồn. HLV bằng điểm được đồng hạng. Pha 4 có trọng số 0.00, chỉ để tham khảo.'; ws['A2'].font=Font(name='Arial',size=10,italic=True,color='555555'); ws['A2'].alignment=Alignment(wrap_text=True)
headers=['Hạng','Huấn luyện viên','Điểm tổng (/100)','Độ tin cậy']
for ph,(name,_) in phase_defs.items(): headers += [name+' - điểm pha',name+' - tình trạng']
ws.append([]); ws.append(headers)
for r in records:
    row=[r['rank'],r['coach'],r['total'],r['confidence']]
    for ph in phase_defs:
        score=r['phase_scores'][ph]; row += [score,'Đã chấm' if score is not None else 'Không được chấm / không có dữ liệu']
    ws.append(row)
for c in ws[4]: c.fill=PatternFill('solid',fgColor='1F4E78'); c.font=Font(name='Arial',size=10,bold=True,color='FFFFFF'); c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
for row in ws.iter_rows(min_row=5,max_row=4+len(records)):
    for c in row: c.font=Font(name='Arial',size=10,color='222222'); c.alignment=Alignment(vertical='center',wrap_text=True)
    row[2].number_format='0.00'
    for i in (4,6,8,10): row[i].number_format='0.00'
for i,w in enumerate([8,16,17,15,25,30,32,30,25,30,30,30],1): ws.column_dimensions[get_column_letter(i)].width=w
ws.row_dimensions[4].height=44; ws.freeze_panes='C5'; ws.auto_filter.ref=f'A4:L{4+len(records)}'
ws.conditional_formatting.add(f'C5:C{4+len(records)}',ColorScaleRule(start_type='min',start_color='F8696B',mid_type='percentile',mid_value=50,mid_color='FFEB84',end_type='max',end_color='63BE7B'))

det=wb.create_sheet('Chi tiết tiêu chí'); det.sheet_view.showGridLines=False
det['A1']='CHI TIẾT ĐIỂM THEO TIÊU CHÍ VÀ PHA'; det['A1'].font=Font(name='Arial',size=14,bold=True,color='17365D')
det.merge_cells('A2:J2'); det['A2']='Điểm tiêu chí (/100) được lấy từ báo cáo. Hàng không có điểm ghi rõ thiếu dữ liệu hoặc pha không được chấm. Các tiêu chí INFO không tính điểm không đưa vào bảng điểm.'; det['A2'].font=Font(name='Arial',size=10,italic=True,color='555555'); det['A2'].alignment=Alignment(wrap_text=True)
det.append([]); det.append(['Hạng','Huấn luyện viên','Pha','Tiêu chí','Mức','Khoảng cần đạt','Tolerance','Giá trị đo','Điểm tiêu chí (/100)','Trạng thái'])
for r in records:
    for ph,(phase_name,items) in phase_defs.items():
        for key,name,rng,tol in items:
            x=r['features'].get((ph,key)); measured=x['value'] if x else None; score=x['score'] if x else None
            status=(x['status'].replace('TRONG','Trong khoảng').replace('KHONG DO','Không đo') if x else ('Pha không được chấm' if r['phase_scores'][ph] is None else 'Không có dữ liệu tiêu chí'))
            primary=key in {'knee_front_angle','knee_back_angle','hip_above_shoulder_norm','at_trunk_angle_vertical','leg_ground_angle'}
            level=x['level'] if x else ('PRIMARY' if primary else 'SECONDARY')
            det.append([r['rank'],r['coach'],phase_name,name,level,rng,tol,measured,score,status])
for c in det[4]: c.fill=PatternFill('solid',fgColor='1F4E78'); c.font=Font(name='Arial',size=10,bold=True,color='FFFFFF'); c.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
for row in det.iter_rows(min_row=5,max_row=det.max_row):
    for c in row: c.font=Font(name='Arial',size=10,color='222222'); c.alignment=Alignment(vertical='center',wrap_text=True)
    for idx in (6,7,8): row[idx].number_format='0.00'
for col,w in {'A':8,'B':16,'C':30,'D':40,'E':14,'F':24,'G':14,'H':14,'I':22,'J':36}.items(): det.column_dimensions[col].width=w
det.row_dimensions[4].height=36; det.freeze_panes='C5'; det.auto_filter.ref=f'A4:J{det.max_row}'
det.conditional_formatting.add(f'I5:I{det.max_row}',ColorScaleRule(start_type='min',start_color='F8696B',mid_type='percentile',mid_value=50,mid_color='FFEB84',end_type='max',end_color='63BE7B'))
for sheet in (ws,det):
    sheet.sheet_properties.pageSetUpPr.fitToPage=True; sheet.page_setup.orientation='landscape'; sheet.page_setup.fitToWidth=1; sheet.page_setup.fitToHeight=0; sheet.print_title_rows='1:4'
wb.save(OUT)
check=load_workbook(OUT,read_only=True,data_only=True)
assert len(records)==23, len(records)
assert check['Xếp hạng'].max_row==4+23, check['Xếp hạng'].max_row
assert check['Chi tiết tiêu chí'].max_row==4+23*18, check['Chi tiết tiêu chí'].max_row
print(f'CREATED {OUT} | coaches={len(records)} | detailed_rows={23*18}')
print('TOP:',[(r['coach'],round(r['total'],2),r['rank']) for r in records[:6]])
