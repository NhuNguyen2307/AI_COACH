from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

out = Path('reports/Bao_cao_tong_hop_du_lieu_AI_Coach.docx')
out.parent.mkdir(exist_ok=True)
doc = Document()
sec = doc.sections[0]
sec.top_margin = Inches(.7); sec.bottom_margin = Inches(.7); sec.left_margin = Inches(.8); sec.right_margin = Inches(.8)

# Theme
for stylename in ['Normal','Title','Heading 1','Heading 2','Heading 3']:
    st=doc.styles[stylename]
    st.font.name='Times New Roman'; st._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman')
doc.styles['Normal'].font.size=Pt(10.5)
doc.styles['Normal'].paragraph_format.space_after=Pt(5)
doc.styles['Normal'].paragraph_format.line_spacing=1.08
doc.styles['Title'].font.size=Pt(20); doc.styles['Title'].font.bold=True; doc.styles['Title'].font.color.rgb=RGBColor(31,78,121)
doc.styles['Heading 1'].font.size=Pt(15); doc.styles['Heading 1'].font.bold=True; doc.styles['Heading 1'].font.color.rgb=RGBColor(31,78,121)
doc.styles['Heading 2'].font.size=Pt(12); doc.styles['Heading 2'].font.bold=True; doc.styles['Heading 2'].font.color.rgb=RGBColor(47,84,150)

# header/footer
header=sec.header.paragraphs[0]; header.text='ĐỒ ÁN AI COACH  |  BÁO CÁO DỮ LIỆU VÀ LUỒNG XỬ LÝ'; header.alignment=WD_ALIGN_PARAGRAPH.RIGHT
for r in header.runs: r.font.name='Times New Roman'; r.font.size=Pt(8); r.font.color.rgb=RGBColor(100,100,100)
footer=sec.footer.paragraphs[0]; footer.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=footer.add_run('AI Coach • '); r.font.name='Times New Roman'; r.font.size=Pt(9)
fld=OxmlElement('w:fldSimple'); fld.set(qn('w:instr'),'PAGE'); footer._p.append(fld)

def shade(cell, fill):
    tcPr=cell._tc.get_or_add_tcPr(); shd=OxmlElement('w:shd'); shd.set(qn('w:fill'),fill); tcPr.append(shd)
def set_cell(cell, text, bold=False, color=None, size=9):
    cell.text=''
    p=cell.paragraphs[0]; p.paragraph_format.space_after=Pt(1); p.paragraph_format.line_spacing=1.0
    r=p.add_run(str(text)); r.bold=bold; r.font.name='Times New Roman'; r._element.rPr.rFonts.set(qn('w:eastAsia'),'Times New Roman'); r.font.size=Pt(size)
    if color: r.font.color.rgb=RGBColor(*color)
    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER

def table(headers, rows, widths=None, size=8.5):
    t=doc.add_table(rows=1, cols=len(headers)); t.alignment=WD_TABLE_ALIGNMENT.CENTER; t.style='Table Grid'; t.autofit=False
    for i,h in enumerate(headers): set_cell(t.rows[0].cells[i],h,True,(255,255,255),size); shade(t.rows[0].cells[i],'1F4E79')
    trPr=t.rows[0]._tr.get_or_add_trPr(); rep=OxmlElement('w:tblHeader'); rep.set(qn('w:val'),'true'); trPr.append(rep)
    for ri,row in enumerate(rows):
        cells=t.add_row().cells
        for i,val in enumerate(row):
            set_cell(cells[i],val,False,None,size)
            if ri%2==1: shade(cells[i],'EAF1F8')
    if widths:
        for row in t.rows:
            for i,w in enumerate(widths): row.cells[i].width=Inches(w)
    doc.add_paragraph().paragraph_format.space_after=Pt(1)
    return t

def p(txt='', boldlead=None):
    para=doc.add_paragraph()
    if boldlead and txt.startswith(boldlead):
        para.add_run(boldlead).bold=True; para.add_run(txt[len(boldlead):])
    else: para.add_run(txt)
    return para

def bullet(txt):
    q=doc.add_paragraph(style='List Bullet'); q.paragraph_format.space_after=Pt(2); q.add_run(txt)

def heading(txt, level=1): doc.add_heading(txt, level=level)

def figure(filename, caption, width=6.8):
    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after=Pt(2)
    para.add_run().add_picture(str(Path('.artifact_work/figures')/filename), width=Inches(width))
    cap=doc.add_paragraph(); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER; cap.paragraph_format.space_after=Pt(8)
    run=cap.add_run(caption); run.italic=True; run.font.name='Times New Roman'; run.font.size=Pt(9); run.font.color.rgb=RGBColor(89,101,113)

# Title page
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_before=Pt(72)
r=para.add_run('BÁO CÁO DỮ LIỆU VÀ\nDÒNG CHẢY XỬ LÝ'); r.bold=True; r.font.name='Times New Roman'; r.font.size=Pt(23); r.font.color.rgb=RGBColor(31,78,121)
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=para.add_run('Đồ án AI Coach phân tích kỹ thuật chạy xuất phát thấp'); r.font.name='Times New Roman'; r.font.size=Pt(14)
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_before=Pt(24)
r=para.add_run('Phạm vi: video HLV và học viên, nhãn pha, ước lượng tư thế, đặc trưng kỹ thuật, cấu hình chấm điểm và giao diện vận hành'); r.italic=True; r.font.size=Pt(10.5)
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_before=Pt(100)
r=para.add_run('Tài liệu tổng hợp từ mô tả dữ liệu của người thực hiện và kiểm tra cấu trúc/mã nguồn dự án'); r.font.size=Pt(9); r.font.color.rgb=RGBColor(90,90,90)
doc.add_page_break()

heading('Tóm tắt điều hành')
p('Đồ án AI Coach nhận video chạy xuất phát thấp, xác định bốn pha kỹ thuật, trích các điểm khớp cơ thể theo từng khung hình, tính đặc trưng sinh cơ học 2D rồi so sánh với cấu hình tham chiếu để tạo điểm và phản hồi cho học viên. Video HLV là nguồn hiệu chuẩn tham chiếu; video học viên là dữ liệu cần phân tích. Nhãn pha thủ công hoặc đề xuất của mô hình phân pha xác định khoảng khung hình mà từng nhóm tiêu chí được đo.')
p('Kho dữ liệu HLV trong data/raw_videos/COACH có 23 video MP4 H.264 theo video_quality_report.csv, cùng một tệp CSV báo cáo chất lượng (24 tệp tổng cộng). Bảng phân bố độ phân giải được cung cấp và manifest phù hợp với 13 video 1080p, 2 video 720p, 2 video xấp xỉ 480p, 6 video 360p. Bộ chuẩn hiệu chuẩn gồm HLV01, HLV02, HLV03, HLV04, HLV05, HLV07, HLV08 và HLV023.')
p('Đầu ra người dùng nhận được gồm điểm tổng, mức tin cậy, trạng thái từng pha/chỉ số và cờ chất lượng. Cấu hình hiện tại cho trọng số 0,30 / 0,40 / 0,30 cho ba pha tính điểm; Chạy lao có trọng số 0 và chỉ tham khảo. Các hướng dẫn hiện diện trong mã về bố trí/góc quay và thao tác tải video; giao diện có xem video, chọn YAML, duyệt/chỉnh biên pha trên timeline. Mã giao diện đang xem không cho thấy chức năng cắt và lưu thành một tệp video con; thao tác tương đương hiện có là giới hạn khoảng pha bằng biên frame.')

heading('1. Mục tiêu và phạm vi báo cáo')
p('Báo cáo giải thích dữ liệu nào đi vào đồ án, dữ liệu được tạo ra ở mỗi bước, cách chúng liên kết và cách kết quả chấm được hình thành. Phần mô tả giao diện nêu các bước đã có trong mã hiện tại, đồng thời phân biệt với hướng dẫn quay và cắt khoảng thời gian mà người vận hành cần biết.')
p('Số liệu kỹ thuật video và lựa chọn 8 HLV được lấy từ nội dung người thực hiện cung cấp, đối chiếu với data/raw_videos/COACH/video_quality_report.csv và config/sport_configs/sprint_start.yaml. Mô tả luồng chạy được đối chiếu với core/pipeline.py, stage1_data, stage2_pose, stage3_features, stage4_scoring và gui_app. Thư mục cá nhân/đường dẫn cụ thể được dẫn theo tên tương đối trong dự án để tài liệu dùng được khi chuyển máy.')

heading('2. Các nhóm dữ liệu của đồ án')
heading('2.1 Video thô và thông tin kỹ thuật',2)
p('Video thô được tổ chức dưới data/raw_videos/COACH và data/raw_videos/TRAINEE. Quy ước tên dạng vai trò_mã người_môn_mã clip giúp hệ thống nhận biết coach/trainee, người, môn và phiên bản video. Các tệp có thể mang đuôi MP4/MOV/AVI theo bộ nhận diện tên tệp; thư mục HLV được kiểm kê hiện có MP4. Metadata thường dùng gồm chiều rộng, chiều cao, FPS, số frame, thời lượng, codec, bitrate và dung lượng. Metadata được đọc bằng OpenCV khi tải video; FPS dùng để quy đổi đơn vị thời gian và xây dựng đặc trưng theo thời gian.')
table(['Nhóm','Số lượng/định dạng','Vai trò'],[
('Video HLV','23 video; H.264; MP4','Làm nhóm tham chiếu và kiểm tra cách cấu hình phản ánh kỹ thuật HLV.'),
('Video học viên','Tệp MOV/MP4 trong TRAINEE','Đầu vào đánh giá kỹ thuật; kết quả gắn với mã học viên và phiên ghi hình.'),
('Báo cáo chất lượng','video_quality_report.csv','Tóm tắt codec, độ phân giải, FPS, bitrate, thời lượng, dung lượng của video HLV.'),
('Manifest','DOCUMENT/video_manifest_hien_tai.csv','Liên kết video_id, vai trò, đường dẫn, tệp pha và cache; không thay thế dữ liệu video gốc.')], [1.35,2.0,3.9])
heading('2.2 Phân bố chất lượng video HLV',2)
p('Bảng dưới đây phân loại hai thuộc tính riêng: màu ở cột độ phân giải và màu ở cột FPS là chú giải theo từng tiêu chí, không phải một điểm tổng hợp duy nhất.')
table(['Màu','Độ phân giải','FPS','Diễn giải'],[
('Xanh lá đậm','Từ 1080p','60','Độ phân giải tốt; FPS rất tốt.'),
('Xanh lá nhạt','Không quy định riêng','30','FPS đạt chuẩn.'),
('Vàng','720p','25','Độ phân giải chấp nhận được; FPS hơi thấp.'),
('Cam','Khoảng 480p','Không quy định','Độ phân giải thấp.'),
('Đỏ','360p','Không quy định','Độ phân giải kém.')],[1.1,1.7,1.3,2.8],8.2)
table(['Nhóm độ phân giải','Số video','Tỷ lệ','Mã HLV'],[
('1920×1080 – tốt','13','56,5%','01, 02, 04, 05, 06, 08, 09, 10, 011, 012, 013, 014, 023'),
('1280×720 – chấp nhận','2','8,7%','03, 022'),
('Khoảng 480p – thấp','2','8,7%','07 (854×480), 015 (716×480)'),
('640×360 – kém','6','26,1%','016–021'),
('Tổng','23','100%','')], [1.65,.7,.7,4.2],8)
p('Theo FPS: 6 video ở 60 FPS (26,1%), 16 video ở 30 FPS (69,6%) và 1 video ở 25 FPS (4,3%). Độ phân giải và FPS thấp làm giảm lượng chi tiết/tần suất quan sát khớp; do đó cần được phản ánh trong cờ chất lượng và diễn giải kết quả, không nên mặc nhiên hiểu là lỗi kỹ thuật của người tập. Mã GUI cảnh báo khi FPS thấp hơn ngưỡng YAML nhưng cho phép tiếp tục.')
figure('video_quality.png','Hình 1. Phân bố độ phân giải và tốc độ khung hình trong 23 video HLV.',6.7)
table(['STT','Tên video (mã clip)','Độ phân giải','FPS','Phân loại'],[
('1', 'coach_HLV01_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('2', 'coach_HLV02_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('3', 'coach_HLV03_running_v001', '1280×720', '25', 'Chấp nhận, 720p'),
('4', 'coach_HLV04_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('5', 'coach_HLV05_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('6', 'coach_HLV06_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('7', 'coach_HLV07_running_v001', '854×480', '30', 'Thấp, ~480p'),
('8', 'coach_HLV08_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('9', 'coach_HLV09_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('10', 'coach_HLV10_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('11', 'coach_HLV011_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('12', 'coach_HLV012_running_v001', '1920×1080', '60', 'Tốt, 1080p'),
('13', 'coach_HLV013_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('14', 'coach_HLV014_running_v001', '1920×1080', '30', 'Tốt, 1080p'),
('15', 'coach_HLV015_running_v001', '716×480', '30', 'Thấp, ~480p'),
('16', 'coach_HLV016_running_v001', '640×360', '30', 'Kém, 360p'),
('17', 'coach_HLV017_running_v001', '640×360', '30', 'Kém, 360p'),
('18', 'coach_HLV018_running_v001', '640×360', '30', 'Kém, 360p'),
('19', 'coach_HLV019_running_v001', '640×360', '30', 'Kém, 360p'),
('20', 'coach_HLV020_running_v001', '640×360', '30', 'Kém, 360p'),
('21', 'coach_HLV021_running_v001', '640×360', '30', 'Kém, 360p'),
('22', 'coach_HLV022_running_v001', '1280×720', '30', 'Chấp nhận, 720p'),
('23', 'coach_HLV023_running_v001', '1920×1080', '30', 'Tốt, 1080p')
],[.42,2.9,1.25,.55,1.45],7.3)
p('Bảng chi tiết đối chiếu theo danh mục video_quality_report.csv. HLV011, HLV012, … là mã tệp đúng; không chuẩn hóa số 0 trong tên vì stem dùng để ghép file pha và cache.')
heading('2.3 Tập HLV dùng để hiệu chuẩn cấu hình',2)
table(['Thứ hạng','HLV','Điểm dùng chọn','Tin cậy','Độ phân giải','FPS'],[
('1','HLV01','100,0','Trung bình','1920×1080','30'),('2','HLV02','100,0','Cao','1920×1080','60'),('3','HLV07','100,0','Trung bình','854×480','30'),('4','HLV08','100,0','Trung bình','1920×1080','30'),('5','HLV05','100,0','Cao','1920×1080','60'),('6','HLV03','99,9','Trung bình','1280×720','25'),('7','HLV04','99,8','Cao','1920×1080','60'),('8','HLV023','99,3','Trung bình','1920×1080','30'),('9','HLV06','96,7','Trung bình','1920×1080','30')],[.78,.85,1.0,1.1,1.45,.55],8)
p('Bảng này phản ánh điểm và thứ hạng hiển thị trong ảnh tổng hợp của tài liệu nguồn; các điểm làm tròn một chữ số thập phân. HLV06 là đối chứng ngay ngoài nhóm 8. Bản thuyết minh nguồn nêu khoảng cách xấp xỉ 2,5 điểm; chênh lệch giữa hai số đã làm tròn (99,3 và 96,7) là 2,6 điểm.')
heading('Thứ hạng điểm và độ tin cậy của toàn bộ HLV',3)
p('Bảng tổng hợp nguồn xếp theo điểm tổng. Quy tắc lựa chọn là lọc mức tin cậy Cao/Trung bình rồi lấy 8 thứ hạng điểm cao nhất trong nhóm đủ điều kiện; các HLV tin cậy Thấp không được xét vào top 8 hiệu chuẩn.')
table(['Thứ hạng điểm','Mã HLV','Điểm tổng','Tin cậy','Quyết định'],[
('1', 'HLV01', '100,0', 'Trung bình', 'Chọn'),
('2', 'HLV02', '100,0', 'Cao', 'Chọn'),
('3', 'HLV07', '100,0', 'Trung bình', 'Chọn'),
('4', 'HLV08', '100,0', 'Trung bình', 'Chọn'),
('5', 'HLV05', '100,0', 'Cao', 'Chọn'),
('6', 'HLV03', '99,9', 'Trung bình', 'Chọn'),
('7', 'HLV04', '99,8', 'Cao', 'Chọn'),
('8', 'HLV023', '99,3', 'Trung bình', 'Chọn'),
('9', 'HLV06', '96,7', 'Trung bình', 'Không chọn'),
('10', 'HLV012', '96,5', 'Cao', 'Không chọn'),
('11', 'HLV09', '95,4', 'Cao', 'Không chọn'),
('12', 'HLV011', '94,9', 'Thấp', 'Loại theo độ tin cậy'),
('13', 'HLV015', '94,8', 'Trung bình', 'Không chọn'),
('14', 'HLV10', '93,5', 'Cao', 'Không chọn'),
('15', 'HLV014', '93,3', 'Thấp', 'Loại theo độ tin cậy'),
('16', 'HLV017', '90,2', 'Thấp', 'Loại theo độ tin cậy'),
('17', 'HLV021', '90,0', 'Trung bình', 'Không chọn'),
('18', 'HLV018', '88,9', 'Trung bình', 'Không chọn'),
('19', 'HLV022', '88,7', 'Trung bình', 'Không chọn'),
('20', 'HLV016', '87,9', 'Trung bình', 'Không chọn'),
('21', 'HLV019', '85,8', 'Trung bình', 'Không chọn'),
('22', 'HLV013', '85,0', 'Thấp', 'Loại theo độ tin cậy'),
('23', 'HLV020', '83,1', 'Trung bình', 'Không chọn')
],[.95,1.05,1.0,1.4,2.2],7.7)
p('Theo bảng nguồn, nhóm được chọn có ba HLV tin cậy Cao và năm HLV tin cậy Trung bình. Các điểm trên bảng được làm tròn một chữ số; phần mô tả ban đầu ghi giá trị chưa làm tròn 99,25–100 cho nhóm chọn và 96,74 cho HLV06. Không suy ra khoảng cách chính xác từ các giá trị đã làm tròn.')

p('Theo mô tả đầu vào, tiêu chí chọn là độ tin cậy Cao hoặc Trung bình, sau đó lấy 8 người có điểm tổng cao nhất; nhóm được chọn gồm 3 HLV tin cậy Cao và 5 Trung bình. Người đứng thứ 9 (HLV06) cách nhóm chọn khoảng 2,5 điểm theo bản tổng hợp do người thực hiện cung cấp. YAML V3.1 xác nhận danh sách 8 HLV, nhưng có chú thích rằng điểm mô phỏng sau khi siết dải chuẩn nằm trong khoảng 95,3–100, trong khi bản tóm tắt mô tả trước đó nêu 99,25–100. Đây là hai phiên bản cấu hình khác nhau: 99,25–100 là thống kê trước V3.1 trong tài liệu nguồn; 95,3–100 là mô phỏng sau khi siết dải V3.1 ghi trong YAML. Báo cáo tách rõ hai mốc và không gộp chúng thành một con số duy nhất.')
p('Giới hạn phương pháp cần nêu: cỡ mẫu hiệu chuẩn n=8; một số đặc trưng chỉ đo được ở 6–7 clip; các ngưỡng P10–P90 được xây dựng từ chính nhóm này nên điểm trên nhóm tham chiếu có thể lạc quan. YAML khuyến nghị kiểm định thêm trên HLV mới hoặc học viên đạt chuẩn trước khi sử dụng như chuẩn phổ quát.')

heading('3. Nhãn pha và dữ liệu phân đoạn')
p('Một tệp *.phases.json mô tả mốc pha theo chỉ số frame, FPS, số frame, trạng thái hiện diện/vắng mặt và thông tin nguồn gán nhãn. data/phases chứa nhãn có sẵn cho video HLV và học viên; data/phases_auto chứa các đề xuất tự động. Nhãn thủ công là mốc duyệt của người dùng; nhãn tự động là kết quả mô hình và có thể kèm độ tin cậy biên, cờ chất lượng, phiên bản mô hình.')
table(['Mã pha','Tên hiển thị','Quy tắc quan sát','Trọng số'],[
('vao_cho','Vào chỗ','Bắt đầu di chuyển vào vị trí hoặc hạ người; kết thúc trước khi tư thế ổn định.','0,30'),
('static','Tư thế tĩnh / Sẵn sàng','Tư thế đã ổn định; kết thúc ngay trước dấu hiệu khởi phát chạy.','0,40'),
('sprint_start','Xuất phát / Bộc phát','Bắt đầu khi tay rời điểm tì hoặc chân đạp/rời vị trí.','0,30'),
('drive_phase','Tăng tốc / Chạy lao','Từ chu kỳ chạy tiến sau bước đạp đầu đến frame cuối còn quan sát.','0,00; tham khảo')], [1.2,1.5,3.7,1.0],8.5)
p('Định nghĩa trong docs/phase_definitions.md yêu cầu thứ tự thời gian, frame đầu/cuối được tính bao gồm, và pha không quan sát được phải biểu diễn vắng mặt thay vì tự tạo đoạn giả. Mã runtime ưu tiên tệp pha khớp chính xác với tên video và kiểm tra biên trong phạm vi frame. Nếu không có tệp hợp lệ, hệ thống có thể chuyển sang phân đoạn tự động; GUI cho phép người vận hành kéo timeline hoặc đặt biên tại frame đang xem, điều chỉnh từng frame, đánh dấu pha vắng mặt, hoàn tác/làm lại rồi xác nhận trước khi chấm.')
figure('phase_timeline.png','Hình 2. Minh họa bốn khoảng pha và các biên frame cần duyệt. Các độ dài trên hình chỉ để minh họa, không phải thời lượng chuẩn.',6.7)

heading('3.1 Dữ liệu và quy trình huấn luyện mô hình phân pha',2)
p('Mô hình phân pha giải quyết một việc khác với YAML chấm điểm: nó ước lượng các frame bắt đầu/kết thúc pha để hỗ trợ người dùng đặt mốc. Đầu vào huấn luyện được ghép theo stem giữa nhãn pha *.phases.json và pose cache cùng tên. Dataset loader giữ chỉ số frame, FPS, tọa độ khớp và confidence; nhãn khoảng pha được đổi thành lớp theo từng frame gồm ngoài pha trước, bốn pha kỹ thuật và ngoài pha sau. Frame thuộc khe không được gán nhãn bị bỏ qua trong huấn luyện.')
p('Pipeline huấn luyện tạo các đặc trưng chuyển động theo thời gian từ pose đã chuẩn hóa, huấn luyện bộ phân loại LightGBM nhiều lớp, sau đó dùng bộ giải mã HSMM với prior thời lượng để tạo chuỗi pha có thứ tự. Huấn luyện nhấn trọng số mẫu gần biên; đánh giá ngoài mẫu theo leave-one-person-out (LOPO), tức mỗi fold giữ riêng một người để kiểm tra, và bootstrap khoảng tin cậy theo clip. Metadata models/phase_segmenter/v5.meta.json ghi phiên bản v5, backend LightGBM, 23 clip, 23 người và nguồn nhãn manual. Đây là metadata đánh giá model pha, không đồng nghĩa với 8 HLV dùng hiệu chuẩn YAML.')
figure('phase_model_training.png','Hình 3. Tách riêng tập nhãn pha, pose, huấn luyện, giải mã, đánh giá và đăng ký phiên bản.',6.9)
p('Trong kết quả OOF của v5, dung sai là ±3 frame. Tỷ lệ từng biên nằm trong dung sai là: đầu Vào chỗ 13,0%; đầu Tĩnh 52,2%; đầu Bộc phát 47,8%; đầu Chạy lao 60,9%; biên kết thúc cuối 30,4%. Tỷ lệ trung bình “các biên đúng trên một clip” là 40,9%, khoảng tin cậy bootstrap 95% từ 31,3% đến 51,3%. Đây là mức đánh giá hỗ trợ duyệt, chưa đủ cơ sở để bỏ bước người dùng kiểm tra.')
figure('phase_model_eval.png','Hình 4. Kết quả OOF của bộ phân đoạn v5 tại dung sai ±3 frame; đây không phải độ chính xác chấm kỹ thuật.',6.6)
p('Diễn giải: điểm yếu lớn nhất là biên bắt đầu Vào chỗ và kết thúc clip; biên bắt đầu Chạy lao tốt hơn tương đối nhưng vẫn chỉ đúng trong ±3 frame ở khoảng 61% clip. Tiêu chí nghiệm thu trong docs/phase_acceptance_criteria.md yêu cầu tỷ lệ clip mà tất cả biên đều đúng đạt ít nhất 80%, đồng thời báo riêng HLV/học viên. Chỉ số 40,9% trong metadata v5 là trung bình tỷ lệ biên đúng theo clip, nên không thể dùng trực tiếp để kết luận đạt/trượt tiêu chí 80%. Cần xuất dự đoán OOF theo từng clip để tính phép đo nghiệm thu; trong lúc đó vẫn phải duyệt biên theo cấu hình hiện tại (allow_auto_unreviewed=false).')
heading('So sánh metadata các phiên bản mô hình pha',3)
table(['Phiên bản','Backend','Clip / người','Dung sai','Biên đúng trung bình/clip','Khoảng tin cậy 95%'],[
('v1','Logistic regression','23 / 23','±3 frame','35,7%','27,0–44,3%'),('v2','Logistic regression','23 / 23','±6 frame','52,2%','42,6–62,6%'),('v3','LightGBM','30 / 30','±3 frame','26,0%','17,3–35,3%'),('v4','LightGBM','23 / 23','±3 frame','41,7%','31,3–52,2%'),('v5','LightGBM','23 / 23','±3 frame','40,9%','31,3–51,3%')],[.7,1.35,1.0,1.0,1.55,1.3],7.5)
p('Không thể xếp hạng các phiên bản chỉ theo phần trăm trung bình: v2 dùng dung sai rộng gấp đôi (±6 frame), v3 có 30 clip/người khác tập 23 clip ở các phiên bản còn lại, và bộ đặc trưng/cấu hình thay đổi giữa các lần huấn luyện. Vì vậy bảng này mô tả lịch sử metadata, không phải phép so sánh A/B được kiểm soát. Đánh giá hiện tại cần trình bày rõ v5 theo tiêu chí ±3 frame và tập 23 người.')
figure('model_versions.png','Hình 5. Chỉ số OOF theo phiên bản; nhãn trên cột nêu dung sai và số clip/người để tránh so sánh sai lệch.',6.7)


heading('4. Dữ liệu tư thế và đặc trưng')
heading('4.1 Tư thế theo từng khung hình',2)
p('Cấu hình mặc định config/system_config.yaml chọn RTMPose-M ONNX cùng YOLO/ByteTrack. YOLO tìm và bám người; RTMPose ước lượng 17 keypoint COCO cho người được chọn. Dữ liệu PoseFrame lưu tọa độ x/y, confidence theo khớp, số frame và metadata liên quan. Ngưỡng confidence keypoint mặc định là 0,35. Bộ trích xuất có các backend thay thế (MediaPipe/YOLO-Pose), nhưng cấu hình mặc định hiện tại là RTMPose.')
p('Cache tư thế ở data/pose_cache/*.json cho phép tái sử dụng kết quả pose. Cache là dữ liệu dẫn xuất, không phải video nguồn. Nếu thiếu người, mất khung, khớp bị che hoặc confidence thấp, dữ liệu pha/chấm có thể bị thiếu và cần cờ chất lượng hoặc duyệt lại.')
heading('4.2 Đặc trưng kỹ thuật',2)
p('Tầng đặc trưng chuyển tọa độ khớp thành đại lượng dễ diễn giải như góc gối/khuỷu/thân, tỉ lệ khoảng cách đã chuẩn hóa, hướng/thời điểm chuyển động và đặc trưng sự kiện. Việc chuẩn hóa theo tỉ lệ cơ thể làm giảm ảnh hưởng kích thước ảnh và khoảng cách camera. Đặc trưng chỉ được tính trong các frame thuộc pha tương ứng; vì vậy sai biên pha có thể làm sai phép đo ngay cả khi pose tốt.')
p('data/phase_features_cache lưu các mảng NumPy nén theo mã băm để tăng tốc tính năng pha; tên băm không tự nói rõ nội dung người dùng, nên liên kết và tái lập cần dựa vào manifest/cache key của ứng dụng hoặc pipeline.')

heading('5. Cấu hình chấm điểm và báo cáo đầu ra')
heading('5.1 YAML chuẩn kỹ thuật')
p('config/sport_configs/sprint_start.yaml là cấu hình chuyên môn của môn sprint_start; cấu hình V3.1 ghi rõ chuẩn được hiệu chuẩn theo 8 HLV. YAML lưu thứ tự pha, trọng số pha, trọng số mức PRIMARY/SECONDARY/INFO, danh sách đặc trưng, khoảng tham chiếu min/max, dung sai, đơn vị, quy tắc chấm và quality gate. config/system_config.yaml lưu cấu hình hạ tầng dùng chung như backend pose, đường dẫn weights, FPS dự phòng, confidence khớp và thư mục cấu hình môn. GUI kiểm tra tính hợp lệ YAML trước khi cho qua bước xử lý.')
p('Trong cấu hình hiện hành, điểm của một đặc trưng nằm trong khoảng đạt được 100; nếu lệch ra ngoài thì điểm suy giảm theo khoảng lệch và dung sai. PRIMARY có trọng số cao hơn; SECONDARY hỗ trợ; INFO chỉ giải thích và không cộng điểm. Điểm pha được tổng hợp có điều kiện theo lượng đặc trưng đo được và dữ liệu bắt buộc. Quality gate có thể bỏ qua một pha nếu thiếu dữ liệu thiết yếu; nếu số pha tính điểm quá ít thì điểm tổng có thể không được phát hành để tránh gây hiểu nhầm.')
heading('Khoảng đạt và dung sai trong cấu hình V3.1',2)
p('Bảng này chép các ngưỡng fixed_reference_ranges và tolerance trong YAML hiện hành. Trọng số đặc trưng được tách với vai trò PRIMARY/SECONDARY: cột cuối ghi mức và trọng số tính tổng bên trong pha. Dải đạt không đồng nghĩa với dải dung sai: giá trị ngoài dải vẫn được chấm suy giảm theo dung sai.')
table(['Pha','Tiêu chí','Mức','Khoảng đạt','Dung sai'],[
('Vào chỗ','Góc gối trước','PRIMARY ×1,0','40–65°','9°'),('Vào chỗ','Góc gối sau','PRIMARY ×1,0','35–60°','9°'),('Vào chỗ','Tỷ lệ khoảng cách cổ tay','SECONDARY ×0,5','0,60–1,00','0,18'),('Vào chỗ','Khuỷu trái','SECONDARY ×0,5','160–180°','8°'),('Vào chỗ','Khuỷu phải','SECONDARY ×0,5','170–180°','8°'),('Vào chỗ','Đầu–thân thẳng hàng','SECONDARY ×0,5','105–160°','14°'),('Tĩnh','Góc gối trước','PRIMARY ×1,0','110–135°','9°'),('Tĩnh','Góc gối sau','PRIMARY ×1,0','110–125°','9°'),('Tĩnh','Hông cao hơn vai chuẩn hóa','PRIMARY ×1,0','0,30–0,45','0,09'),('Tĩnh','Khuỷu trái','SECONDARY ×0,5','160–180°','8°'),('Tĩnh','Khuỷu phải','SECONDARY ×0,5','160–180°','8°'),('Bộc phát','Góc thân so phương đứng','PRIMARY ×1,0','50–90°','11°'),('Bộc phát','Góc chân–mặt đất','PRIMARY ×1,0','30–45°','11°'),('Bộc phát','Góc gối trước lúc xuất phát','SECONDARY ×0,5','95–180°','16°'),('Chạy lao','Độ dài bước theo xu hướng','SECONDARY ×0,5','−1–1 slope','0,5'),('Chạy lao','Nhịp bước theo xu hướng','SECONDARY ×0,5','−1–1 slope','0,5'),('Chạy lao','Hội tụ vị trí tiếp đất','SECONDARY ×0,5','−1–1 slope','0,5'),('Chạy lao','Xu hướng góc thân','SECONDARY ×0,5','−15–10°/bước','3,0')
],[.85,2.2,1.5,1.45,1.0],7.4)
p('Các cờ chất lượng cấu hình gồm ngưỡng FPS thời gian tối thiểu 30, độ rộng vai dưới 50 px để gắn cờ độ phân giải thấp, tỷ lệ NaN tối đa theo pha 0,25 và một số ngưỡng confidence riêng cho cổ tay/gối cổ chân. Không được diễn giải các ngưỡng này như chứng minh độ chính xác của pose; chúng là điều kiện cảnh báo/quality gate đặt trong ứng dụng.')

heading('5.2 Báo cáo kết quả',2)
p('Kết quả xử lý chứa điểm từng pha, điểm tổng, confidence (Cao/Trung bình/Thấp), số pha thực sự được chấm, nguồn pha (tự động/thủ công), các cờ như FPS thấp, thiếu pha, độ phủ keypoint thấp, nhiều giá trị không hợp lệ hoặc domain shift, cùng danh sách tiêu chí đạt/chưa đạt. Báo cáo GUI gắn thông tin học viên, ngày giờ, video nguồn, môn, YAML và phản hồi theo pha; người dùng có thể xuất báo cáo TXT/PDF theo mã report_service.py. Dữ liệu lịch sử/session được quản lý tách khỏi video thô.')

heading('6. Dòng chảy dữ liệu từ đầu vào đến kết quả')
table(['Bước','Đầu vào → xử lý','Đầu ra/lưu trữ'],[
('1. Tiếp nhận','Người vận hành chọn video; ứng dụng đọc FPS, kích thước, frame count; nhập mã/tên học viên và chọn YAML.','Metadata phiên; video gốc được sao chép vào thư mục session với tên duy nhất.'),
('2. Trích pose','Đọc từng frame; detector/tracker tìm người; RTMPose suy luận keypoint; lọc track và làm mượt tín hiệu.','PoseFrame theo frame; cache pose.json.'),
('3. Phân pha','Mô hình phân pha tạo posterior theo frame rồi bộ giải mã tạo biên pha; nếu không có model có thể đánh dấu tay.','Đề xuất pha + confidence/cờ; file phases_auto hoặc file pha đã duyệt.'),
('4. Duyệt/cắt theo mốc','Người dùng xem video/timeline, chỉnh năm mốc biên, đánh dấu pha vắng mặt, xác nhận hợp lệ.','Khoảng frame của vao_cho, static, sprint_start, drive_phase được cố định.'),
('5. Trích đặc trưng','Tính góc, tỉ lệ và sự kiện từ pose trong từng pha; đối chiếu FPS và khả năng quan sát.','FeatureBundle từng pha; cache đặc trưng nếu bật.'),
('6. Chấm điểm','Scorer nạp YAML, áp min/max, tolerance, weights và quality gate; tổng hợp pha có trọng số.','Điểm chỉ số/pha/tổng, confidence, cảnh báo, lý do bỏ chấm.'),
('7. Phản hồi/xuất','Dựng thẻ lỗi kỹ thuật và cảnh báo đo lường; lưu phiên/kết quả và tạo báo cáo.','Giao diện xem video/điểm, lịch sử phiên, TXT/PDF.')], [.8,3.2,2.8],8)
p('Tóm tắt tuyến dữ liệu: Video thô + metadata → pose theo frame → nhãn/biên pha → đặc trưng theo pha → so sánh YAML → điểm và phản hồi. Mỗi bước tạo dữ liệu dẫn xuất; khi cần kiểm tra điểm bất thường nên truy ngược video, metadata, biên pha, pose và phiên bản YAML/model tương ứng.')
figure('data_flow.png','Hình 6. Sơ đồ tổng quan dòng chảy dữ liệu từ video đầu vào đến báo cáo.',6.9)

heading('7. Hướng dẫn vận hành giao diện và ghi hình')
heading('7.1 Bố trí camera trước khi quay',2)
p('Tệp stage1_data/capture_guide.py triển khai bộ tiêu chí hướng dẫn đặt camera dựa trên pose: nhìn thấy đủ các khớp chính và có lề khung; người chiếm một tỉ lệ chiều cao khung phù hợp; thân/camera không nghiêng bất thường; và góc nhìn gần vuông góc với hướng chạy. Khi bốn điều kiện ổn định qua số frame yêu cầu, ứng dụng có thể báo sẵn sàng. Ngưỡng mặc định trong mã CaptureThresholds: 15 frame ổn định, lề 3%, tỉ lệ chiều cao người 55–85%, nghiêng thân tối đa 12°. Đây là tiêu chí ước lượng theo ảnh, không phải phép đo góc máy vật lý chính xác.')
bullet('Đặt camera cố định, ngang tầm phù hợp với cảnh chạy; lấy trọn người từ đầu đến chân và chừa khoảng trống quanh cơ thể.')
bullet('Ưu tiên góc bên hông gần vuông góc với hướng chạy để thấy rõ tư thế xuất phát và chuyển động bước đầu; tránh quay chéo mạnh hoặc ngược sáng.')
bullet('Giữ vận động viên đủ lớn trong ảnh nhưng không sát mép; kiểm tra tay, hông, gối và bàn chân không bị che khuất.')
bullet('Duy trì ánh sáng và nền tương phản; dùng FPS 30 trở lên nếu có thể, vì 25 FPS làm mốc thời gian thô hơn.')
figure('camera_setup.png','Hình 7. Minh họa bố trí camera bên hông. Hình mô tả nguyên tắc đặt máy và không phải ảnh chụp từ bộ dữ liệu.',6.5)
heading('7.2 Tải video và chọn khoảng phân tích',2)
p('Tab Video & Cấu hình cho phép mở tệp video, xem trước, xem metadata, nhập thông tin học viên và chọn YAML. Khi FPS dưới ngưỡng tối thiểu cấu hình, ứng dụng cảnh báo nhưng không chặn. Sau khi tiếp tục, video được sao chép vào thư mục phiên để tránh ghi đè và bảo đảm kết quả gắn với đúng phiên.')
p('Trong giao diện hiện có, người vận hành có thể chọn/chỉnh các biên pha trên timeline để chỉ định đoạn cần phân tích. Không tìm thấy điều khiển riêng để cắt vật lý video thành một tệp mới trong tab tải; vì vậy “cắt khung thời gian” hiện được thực hiện bằng mốc frame/pha, không thay đổi nội dung video gốc. Nếu yêu cầu sản phẩm là cho phép nhập thời điểm bắt đầu–kết thúc tùy ý trước khi phân tích, cần bổ sung điều khiển chọn đoạn và quy tắc ánh xạ thời gian sang frame, đồng thời ghi nhận offset đoạn để nhãn/pose/báo cáo dùng cùng hệ quy chiếu.')
heading('7.3 Duyệt phân pha và chấm',2)
p('Sau khi trích pose và đề xuất pha, người dùng xem bảng pha và timeline, có thể kéo biên, đặt biên tại frame hiện tại, dịch từng frame, undo/redo, khôi phục đề xuất hoặc đánh dấu pha vắng mặt. Chỉ khi các biên hợp lệ mới bật nút chạy chấm điểm. Sau đó có thể xem điểm, phản hồi và xuất báo cáo.')

heading('8. Quản lý tệp và khả năng truy vết')
table(['Đường dẫn tương đối','Loại dữ liệu','Ý nghĩa'],[
('data/raw_videos/COACH, TRAINEE','Video nguồn','Nguồn bất biến nên được giữ riêng khỏi cache và output.'),
('data/phases/*.phases.json','Nhãn pha','Mốc pha được dùng ở pipeline; tên stem cần khớp đúng video.'),
('data/phases_auto/*.phases.json','Đề xuất pha tự động','Kết quả mô hình trước/sau bước duyệt tùy luồng lưu.'),
('data/pose_cache/*.json','Cache pose','Tọa độ/confidence khớp theo frame.'),
('data/phase_features_cache/*.npz','Cache đặc trưng','Mảng đặc trưng trung gian để tái sử dụng.'),
('models/phase_segmenter/','Mô hình phân pha','Registry, phiên bản mô hình và metadata huấn luyện.'),
('weights/','Weights pose/detector','RTMPose ONNX và YOLO detector.'),
('config/','Cấu hình','Tham số pipeline và YAML kỹ thuật theo môn.'),
('DOCUMENT/','Tài liệu và manifest','Tài liệu quy trình, báo cáo chuyên đề và danh mục video.'),
('reports/, output/','Kết quả đánh giá/xuất','Bảng đánh giá model, CSV/JSON, báo cáo và kết quả ứng dụng.')], [2.3,1.6,3.1],8.3)
p('Để tái lập một báo cáo, nên lưu cùng phiên: định danh video nguồn hoặc hash, metadata video, file pha đã duyệt, phiên bản mô hình pose/phân pha, đường dẫn và phiên bản YAML, ngày chạy và phiên bản ứng dụng. Manifest hiện hữu ghi đường dẫn, kích thước và trạng thái cache; các trường sha256 trong bản đang thấy để trống, vì vậy chưa thể dựa vào manifest đó để xác minh toàn vẹn nội dung video.')

heading('9. Kiểm tra tính nhất quán và điểm cần chốt')
bullet('Đếm tệp COACH: thư mục có 24 tệp, trong đó 23 video và 1 CSV chất lượng; cần gọi chính xác “23 video”, tránh ghi “23 tệp”.')
bullet('Điểm nhóm HLV: phần mô tả đầu vào nêu 99,25–100 và khoảng cách 2,5 điểm so với HLV06; YAML V3.1 ghi điểm mô phỏng 95,3–100 sau cập nhật. Cần xác định phiên bản số liệu/định nghĩa điểm trước khi dùng một con số trong phần kết quả luận văn.')
bullet('Vùng “cắt khung thời gian”: giao diện kiểm tra được có chức năng chọn biên pha/timeline, nhưng chưa thấy chức năng xuất một đoạn video đã cắt. Nếu tính năng là yêu cầu triển khai, cần phát triển riêng hoặc hướng dẫn người dùng đặt biên phân tích và diễn đạt đúng phạm vi.')
bullet('Hiệu chuẩn theo 8 người là tập nhỏ và có sự khác biệt chất lượng video lớn; nên báo cáo giới hạn độ phân giải/FPS, confidence pose và độ phủ khớp cùng điểm kỹ thuật.')
bullet('Tệp coach_HLV05_running_v001.json.bad trong cache pose là hiện vật lỗi/backup; không được xem là mẫu pose hợp lệ nếu chưa được kiểm tra và phục hồi.')

heading('10. Kết luận')
p('Đồ án có chuỗi dữ liệu tương đối rõ: video HLV tạo chuẩn tham chiếu; video học viên được gắn metadata, ước lượng pose, chia pha, đo đặc trưng và chấm theo YAML. Nhãn pha và chất lượng pose là cầu nối quan trọng giữa hình ảnh thô và điểm số. Quy trình duyệt biên pha giúp người dùng can thiệp khi mô hình tự động chưa chắc chắn; cờ chất lượng giúp phân biệt sai lệch kỹ thuật với thiếu hụt đo lường.')
p('Hai việc cần chốt khi hoàn thiện báo cáo học thuật là thống nhất khoảng điểm HLV theo đúng phiên bản YAML và xác định yêu cầu “cắt khung thời gian” là chọn biên phân tích hay tạo tệp video con. Tài liệu này mô tả đúng trạng thái code được kiểm tra tại thời điểm lập báo cáo, không khẳng định chức năng chưa có trong giao diện.')

heading('Nguồn đối chiếu trong dự án')
for s in [
'TAILIEUJDATADUAN.docx do người thực hiện cung cấp: danh sách 23 video, bảng lựa chọn 8 HLV, ma trận số đo và mô tả dữ liệu.',
'data/raw_videos/COACH/video_quality_report.csv; DOCUMENT/video_manifest_hien_tai.csv.',
'models/phase_segmenter/registry.json; models/phase_segmenter/v5.meta.json; docs/phase_acceptance_criteria.md; tools/training/train_phase_model.py.',
'config/system_config.yaml; config/sport_configs/sprint_start.yaml.',
'core/pipeline.py; stage1_data/capture_guide.py; stage1_data/dataset_builder.py.',
'stage2_pose/pose_extractor.py; stage3_features/phase_model/inference/phase_segmenter.py; stage4_scoring/scorer.py.',
'docs/phase_definitions.md; docs/phase_acceptance_criteria.md; gui_app/tabs/upload_tab.py; gui_app/tabs/phase_tab.py; gui_app/services/pipeline_service.py; gui_app/services/report_service.py.'
]: bullet(s)

# Appendix containing the source measurement matrix at readable landscape width
sec2=doc.add_section(WD_SECTION.NEW_PAGE)
sec2.orientation=WD_ORIENT.LANDSCAPE
sec2.page_width=Inches(11); sec2.page_height=Inches(8.5)
sec2.top_margin=Inches(.55); sec2.bottom_margin=Inches(.55); sec2.left_margin=Inches(.65); sec2.right_margin=Inches(.65)
heading('Phụ lục A. Ma trận số đo gốc của 8 HLV',1)
p('Hình dưới đây được giữ từ tài liệu tổng hợp người thực hiện cung cấp. Ma trận thể hiện số đo từng tiêu chí theo từng HLV, phân loại chính/phụ, khoảng đạt và số HLV có dữ liệu. Đây là ảnh chụp bảng nguồn, không phải bảng đã tái lập từ YAML hiện hành.')
p('Lưu ý phiên bản: một số khoảng trong ảnh (ví dụ Vào chỗ 30–65°, Tĩnh 100–135°) là dải của bản cấu hình trước; YAML sprint_start V3.1 hiện đã siết một số ngưỡng (ví dụ Vào chỗ 40–65°, Tĩnh 110–135°). Khi trích dẫn trong luận văn, dùng bảng khoảng đạt V3.1 trong thân báo cáo cho cấu hình hiện tại; dùng phụ lục này để đối chiếu số đo thô và bối cảnh hiệu chuẩn trước đó.')
para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after=Pt(4)
para.add_run().add_picture('.artifact_work/source_images/image2.png',width=Inches(9.55))
cap=doc.add_paragraph(); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
r=cap.add_run('Hình 8. Ma trận số đo tiêu chí và thống kê mô tả trong tài liệu nguồn.'); r.italic=True; r.font.size=Pt(9)

# prevent orphaned headings
for para in doc.paragraphs:
    if para.style.name.startswith('Heading'):
        para.paragraph_format.keep_with_next=True

doc.core_properties.title='Báo cáo dữ liệu và dòng chảy xử lý đồ án AI Coach'
doc.core_properties.subject='Mô tả dữ liệu, pipeline, cấu hình chấm điểm và giao diện vận hành'
doc.core_properties.author='AI Coach'
doc.save(out)
print(out.resolve())

