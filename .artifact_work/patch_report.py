from pathlib import Path
p=Path('.artifact_work/create_report.py')
s=p.read_text(encoding='utf-8')
needle="def heading(txt, level=1): doc.add_heading(txt, level=level)\n"
insert="""def heading(txt, level=1): doc.add_heading(txt, level=level)\n\ndef figure(filename, caption, width=6.8):\n    para=doc.add_paragraph(); para.alignment=WD_ALIGN_PARAGRAPH.CENTER; para.paragraph_format.space_after=Pt(2)\n    para.add_run().add_picture(str(Path('.artifact_work/figures')/filename), width=Inches(width))\n    cap=doc.add_paragraph(); cap.alignment=WD_ALIGN_PARAGRAPH.CENTER; cap.paragraph_format.space_after=Pt(8)\n    run=cap.add_run(caption); run.italic=True; run.font.name='Times New Roman'; run.font.size=Pt(9); run.font.color.rgb=RGBColor(89,101,113)\n"""
assert needle in s
s=s.replace(needle,insert)
a="p('Theo FPS: 6 video ở 60 FPS (26,1%), 16 video ở 30 FPS (69,6%) và 1 video ở 25 FPS (4,3%). Độ phân giải và FPS thấp làm giảm lượng chi tiết/tần suất quan sát khớp; do đó cần được phản ánh trong cờ chất lượng và diễn giải kết quả, không nên mặc nhiên hiểu là lỗi kỹ thuật của người tập. Mã GUI cảnh báo khi FPS thấp hơn ngưỡng YAML nhưng cho phép tiếp tục.')"
s=s.replace(a,a+"\nfigure('video_quality.png','Hình 1. Phân bố độ phân giải và tốc độ khung hình trong 23 video HLV.',6.7)")
a="p('Định nghĩa trong docs/phase_definitions.md yêu cầu thứ tự thời gian, frame đầu/cuối được tính bao gồm, và pha không quan sát được phải biểu diễn vắng mặt thay vì tự tạo đoạn giả. Mã runtime ưu tiên tệp pha khớp chính xác với tên video và kiểm tra biên trong phạm vi frame. Nếu không có tệp hợp lệ, hệ thống có thể chuyển sang phân đoạn tự động; GUI cho phép người vận hành kéo timeline hoặc đặt biên tại frame đang xem, điều chỉnh từng frame, đánh dấu pha vắng mặt, hoàn tác/làm lại rồi xác nhận trước khi chấm.')"
s=s.replace(a,a+"\nfigure('phase_timeline.png','Hình 2. Minh họa bốn khoảng pha và các biên frame cần duyệt. Các độ dài trên hình chỉ để minh họa, không phải thời lượng chuẩn.',6.7)")
a="p('Tóm tắt tuyến dữ liệu: Video thô + metadata → pose theo frame → nhãn/biên pha → đặc trưng theo pha → so sánh YAML → điểm và phản hồi. Mỗi bước tạo dữ liệu dẫn xuất; khi cần kiểm tra điểm bất thường nên truy ngược video, metadata, biên pha, pose và phiên bản YAML/model tương ứng.')"
s=s.replace(a,a+"\nfigure('data_flow.png','Hình 3. Sơ đồ tổng quan dòng chảy dữ liệu từ video đầu vào đến báo cáo.',6.9)")
a="bullet('Giữ ánh sáng và nền tương phản; dùng FPS 30 trở lên nếu có thể, vì 25 FPS làm mốc thời gian thô hơn.')"
s=s.replace(a,a+"\nfigure('camera_setup.png','Hình 4. Minh họa bố trí camera bên hông. Hình mô tả nguyên tắc đặt máy và không phải ảnh chụp từ bộ dữ liệu.',6.5)")
p.write_text(s,encoding='utf-8')
print('patched')
