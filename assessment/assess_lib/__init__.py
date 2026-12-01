"""assess_lib — thư viện dùng chung cho toàn bộ code đánh giá (assessment/).

Nguyên tắc thiết kế
-------------------
* KHÔNG sửa code gốc của dự án: mọi thứ ở đây chỉ IMPORT và GỌI các module có sẵn
  (core.pipeline, stage4_scoring, stage5_eval, ...).
* Điểm số được tạo bằng ĐÚNG đường của app (Pipeline.process_sprint_start_sequence),
  rồi chấm lại (rescore) bằng chính Scorer của dự án khi cần đổi khoảng chuẩn/dung sai.
* Mọi script đều ghi run_info.json (seed, md5 YAML, git commit, phiên bản thư viện).
"""
