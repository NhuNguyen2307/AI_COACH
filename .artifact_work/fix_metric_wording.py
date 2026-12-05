from pathlib import Path
p=Path('.artifact_work/create_report.py');s=p.read_text(encoding='utf-8')
s=s.replace("Tiêu chí nghiệm thu trong docs/phase_acceptance_criteria.md yêu cầu ít nhất 80% tổng thể cho tỷ lệ tất cả biên của một clip nằm trong dung sai, tách báo cáo nhóm HLV/học viên. Giá trị 40,9% hiện thấp hơn mốc đó; vì thế cần giữ cơ chế duyệt pha thủ công trong giao diện và không coi confidence của model là căn cứ tự động bỏ review.","Tiêu chí nghiệm thu trong docs/phase_acceptance_criteria.md yêu cầu tỷ lệ clip mà tất cả biên đều đúng đạt ít nhất 80%, đồng thời báo riêng HLV/học viên. Chỉ số 40,9% trong metadata v5 là trung bình tỷ lệ biên đúng theo clip, nên không thể dùng trực tiếp để kết luận đạt/trượt tiêu chí 80%. Cần xuất dự đoán OOF theo từng clip để tính phép đo nghiệm thu; trong lúc đó vẫn phải duyệt biên theo cấu hình hiện tại (allow_auto_unreviewed=false).")
s=s.replace("Giá trị 40,9% hiện thấp hơn mốc đó;", "")
p.write_text(s,encoding='utf-8')
print('corrected acceptance metric interpretation')
