from pathlib import Path
import argparse
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

base = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description="So sánh dữ liệu pose từ bản sao lưu.")
parser.add_argument("--backup-root", type=Path, required=True, help="Thư mục chứa test_posemodal và test_posemodal_trainee")
backup = parser.parse_args().backup_root
out = base / 'reports' / 'so_sanh_model_pose_backup'
out.mkdir(parents=True, exist_ok=True)
roots = {
    'HLV': backup / "test_posemodal",
    'Học viên': backup / "test_posemodal_trainee",
}
frames=[]; decisions=[]; results={}
for cohort, root in roots.items():
    d=pd.read_csv(root/'_aggregated'/'summary_video_level.csv')
    dec=pd.read_csv(root/'_figures'/'video_decision.csv')
    d['nhom']=cohort; dec['nhom']=cohort
    frames.append(d); decisions.append(dec)
    results[cohort]=(d,dec,root)
all_df=pd.concat(frames,ignore_index=True)
all_dec=pd.concat(decisions,ignore_index=True)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':13,'axes.labelsize':10,'figure.dpi':150})
colors={'YOLOv8m-Pose':'#2563eb','MediaPipe Pose':'#f59e0b'}
models=['yolo','mediapipe']; labels=['YOLOv8m-Pose','MediaPipe Pose']

# Chart 1: median valid frames + detection, grouped cohort/model
fig,axs=plt.subplots(1,2,figsize=(11.5,4.6))
x=np.arange(len(roots)); w=.34
for j,(metric,title) in enumerate([('pct_valid','Tỷ lệ khung hình hợp lệ'),('pct_detected','Tỷ lệ phát hiện người')]):
    ax=axs[j]
    for k,(m,label) in enumerate(zip(models,labels)):
        vals=[results[c][0].loc[results[c][0].model.eq(m),metric].median()*100 for c in roots]
        bars=ax.bar(x+(k-.5)*w,vals,w,label=label,color=colors[label])
        ax.bar_label(bars,fmt='%.1f%%',padding=3,fontsize=9)
    ax.set_xticks(x, list(roots.keys())); ax.set_ylim(0,112); ax.set_ylabel('% video frames')
    ax.set_title(title); ax.grid(axis='y',alpha=.22); ax.set_axisbelow(True)
axs[0].axhline(70,color='#dc2626',ls='--',lw=1.4,label='Ngưỡng GATE 70%')
axs[0].legend(frameon=False,fontsize=8,loc='upper left')
axs[1].legend(frameon=False,fontsize=8,loc='lower left')
fig.suptitle('Chất lượng trung vị theo video và nhóm đánh giá',fontweight='bold')
fig.text(.5,.01,'Chỉ số được tính từ bảng summary_video_level.csv; trung vị lấy trên video, không gộp frame thành mẫu độc lập.',ha='center',fontsize=8,color='#555')
fig.tight_layout(rect=[0,.05,1,.92]); fig.savefig(out/'01_ty_le_hop_le_va_detect.png',bbox_inches='tight'); plt.close(fig)

# Chart 2: paired video values, connected per-video
fig,axs=plt.subplots(1,2,figsize=(12,5.5),sharey=True)
for ax,(cohort,(d,_,_)) in zip(axs,results.items()):
    p=d.pivot(index='video_id',columns='model',values='pct_valid').dropna(subset=['yolo','mediapipe'])
    order=(p.yolo-p.mediapipe).sort_values().index
    p=p.loc[order]
    for i,(vid,row) in enumerate(p.iterrows()):
        ax.plot([0,1],[row.mediapipe*100,row.yolo*100],color='#9ca3af',lw=.8,alpha=.65,zorder=1)
    ax.scatter(np.zeros(len(p)),p.mediapipe*100,color=colors['MediaPipe Pose'],s=20,label='MediaPipe Pose',zorder=2)
    ax.scatter(np.ones(len(p)),p.yolo*100,color=colors['YOLOv8m-Pose'],s=20,label='YOLOv8m-Pose',zorder=2)
    ax.axhline(70,color='#dc2626',ls='--',lw=1.2)
    ax.set_xticks([0,1],['MediaPipe','YOLOv8m']); ax.set_title(f'{cohort} (n={len(p)} video)')
    ax.grid(axis='y',alpha=.2); ax.set_ylim(-3,103)
    winners=int((p.yolo>p.mediapipe).sum()); ties=int((p.yolo==p.mediapipe).sum()); losers=int((p.yolo<p.mediapipe).sum())
    ax.text(.03,.97,f'YOLO cao hơn: {winners}/{len(p)}\nBằng: {ties}  |  thấp hơn: {losers}',transform=ax.transAxes,va='top',fontsize=9,bbox=dict(boxstyle='round,pad=.35',fc='white',ec='#ddd',alpha=.9))
axs[0].set_ylabel('Frame hợp lệ trong video (%)')
axs[1].legend(frameon=False,loc='lower right',fontsize=8)
fig.suptitle('Đối chiếu ghép cặp tỷ lệ frame hợp lệ theo từng video',fontweight='bold')
fig.text(.5,.01,'Mỗi đường nối cùng một video chạy qua hai model. Gạch đỏ là ngưỡng GATE 70% dùng trong báo cáo gốc.',ha='center',fontsize=8,color='#555')
fig.tight_layout(rect=[0,.05,1,.92]); fig.savefig(out/'02_doi_chieu_ghep_cap.png',bbox_inches='tight'); plt.close(fig)

# Chart 3: decision counts based on primary YOLO pipeline
fig,ax=plt.subplots(figsize=(8.5,4.4))
statuses=['ACCEPT','REVIEW','REJECT']; cols={'ACCEPT':'#16a34a','REVIEW':'#f59e0b','REJECT':'#dc2626'}
for i,cohort in enumerate(roots):
    counts=all_dec[all_dec.nhom.eq(cohort)].status.value_counts()
    bottom=0
    for st in statuses:
        n=int(counts.get(st,0)); ax.bar(i,n,bottom=bottom,color=cols[st],label=st if i==0 else None,width=.55)
        if n: ax.text(i,bottom+n/2,str(n),ha='center',va='center',color='white',fontweight='bold')
        bottom+=n
ax.set_xticks(range(len(roots)),[f'{c}\n(n={len(results[c][1])})' for c in roots]); ax.set_ylabel('Số video'); ax.set_title('Kết quả QC/điểm theo model chính YOLOv8m-Pose',fontweight='bold'); ax.grid(axis='y',alpha=.2); ax.set_axisbelow(True); ax.legend(frameon=False,ncol=3,loc='upper center')
fig.text(.5,.01,'ACCEPT/REVIEW/REJECT là kết quả rule-based và ngưỡng giả định trong script đánh giá, không phải nhãn chất lượng do HLV xác nhận.',ha='center',fontsize=8,color='#555')
fig.tight_layout(rect=[0,.05,1,1]); fig.savefig(out/'03_quyet_dinh_qc.png',bbox_inches='tight'); plt.close(fig)

# Compact metrics and prose
lines=[]
lines += ['# Tổng hợp đánh giá hai mô hình pose từ dữ liệu backup','',
'## Kết luận chính','',
'Hai lượt đánh giá backup so sánh **YOLOv8m-Pose (COCO17)** với **MediaPipe Pose (33 landmark)** trên cùng từng video. Ở chỉ số tỷ lệ frame hợp lệ, YOLOv8m-Pose tốt hơn trong **32/33 video** (10/11 học viên và 22/22 HLV). Trung vị tỷ lệ frame hợp lệ của YOLO là **74,7%** ở nhóm học viên và **83,9%** ở nhóm HLV; MediaPipe lần lượt là **22,2%** và **6,3%**. Đây là bằng chứng thực nghiệm trong các backup ủng hộ lựa chọn YOLOv8m-Pose thay cho MediaPipe cho pipeline đo tư thế này.','',
'**Giới hạn quan trọng:** các backup không chạy RTMPose-M. Vì vậy kết quả này không phải phép so sánh RTMPose-M với YOLO-Pose và không xác nhận RTMPose-M hiện tại là lựa chọn tốt nhất. Mã nguồn hiện tại sử dụng RTMPose-M ONNX cùng YOLO/ByteTrack; đó là kiến trúc khác với lượt đánh giá lịch sử YOLOv8m-Pose end-to-end.','',
'## So sánh chỉ số chính','',
'| Nhóm video | Số video | Model | Median detect người | Median frame hợp lệ | Video đạt frame hợp lệ ≥70% | Median thời gian xử lý/video | Median thông lượng ước tính |',
'|---|---:|---|---:|---:|---:|---:|---:|']
for cohort,(d,dec,root) in results.items():
    for m,label in zip(models,labels):
        g=d[d.model.eq(m)]
        valid_n=int((g.pct_valid>=.7).sum()); det_n=int((g.pct_detected>=.85).sum())
        fps=(g.n_frames_analyzed/g.processing_time_s).median()
        lines.append(f'| {cohort} | {d.video_id.nunique()} | {label} | {g.pct_detected.median()*100:.1f}% ({det_n}/{len(g)} ≥85%) | {g.pct_valid.median()*100:.1f}% | {valid_n}/{len(g)} | {g.processing_time_s.median():.1f} giây | {fps:.1f} frame/giây |')
lines += ['', '## Đối chiếu cùng video','',
'| Nhóm | YOLO frame hợp lệ cao hơn | Bằng nhau | MediaPipe cao hơn | Trung vị chênh lệch YOLO − MediaPipe |',
'|---|---:|---:|---:|---:|']
for cohort,(d,dec,root) in results.items():
    p=d.pivot(index='video_id',columns='model',values='pct_valid').dropna(subset=models)
    lines.append(f'| {cohort} | {int((p.yolo>p.mediapipe).sum())}/{len(p)} | {int((p.yolo==p.mediapipe).sum())} | {int((p.yolo<p.mediapipe).sum())} | {(p.yolo-p.mediapipe).median()*100:+.1f} điểm % |')
lines += ['', '## Kết quả QC trên model chính YOLO','',
'| Nhóm | ACCEPT | REVIEW | REJECT | Đạt GATE kỹ thuật |',
'|---|---:|---:|---:|---:|']
for cohort,(d,dec,root) in results.items():
    counts=dec.status.value_counts(); gate=int(dec.gate_ok.astype(str).str.lower().isin(['true','1']).sum())
    lines.append(f'| {cohort} | {int(counts.get("ACCEPT",0))} | {int(counts.get("REVIEW",0))} | {int(counts.get("REJECT",0))} | {gate}/{len(dec)} |')
lines += ['', 'Biểu đồ quyết định phản ánh pipeline rule-based chạy với YOLO làm model chính. Số ACCEPT thấp không đồng nghĩa YOLO thua MediaPipe: các tiêu chí còn gồm cadence, đối xứng, cảnh báo nhiều người và ngưỡng kỹ thuật. Báo cáo gốc tự ghi các ngưỡng điểm kỹ thuật là giả định ban đầu cần HLV/giáo trình xác nhận.','',
'## Cách đọc chỉ số và điều kiện chạy','',
'- `pct_detected`: tỷ lệ frame có người/keypoint pose được detector trả về. Cả hai model có median xấp xỉ 99–100%; đây không phải chỉ số về độ đúng của từng khớp.',
'- `pct_valid`: tỷ lệ frame có đủ toàn bộ keypoint bắt buộc và thân người đủ lớn theo điều kiện trong pipeline. Đây là chỉ số phân biệt rõ nhất trong các báo cáo này; nó không đo sai số tọa độ so với nhãn tay.',
'- GATE kỹ thuật gồm `pct_detected ≥ 0,85`, `pct_valid ≥ 0,70`, đoạn mất detection dài nhất `≤ 1 giây`, và video dài `≥ 2 giây`. Các điều kiện áp dụng cho quyết định/QC, không phải benchmark chuẩn hóa độc lập.',
'- Manifest của cả hai lượt chạy ghi YOLO `yolov8m-pose.pt`, `imgsz=960`, `conf_threshold=0.5`; MediaPipe `model_complexity=2` và ngưỡng detect/track 0.5. Phiên bản được ghi: Ultralytics 8.4.174, MediaPipe 0.10.9, OpenCV 5.0.0.',
'- Số video HLV là 22 clip thuộc 15 HLV; phân bố không cân bằng (HLV01 có 6 clip; HLV07 và HLV012 có 2 clip; các HLV khác 1 clip). Nhóm học viên có 11 clip. Không nên diễn giải mỗi clip như một vận động viên độc lập.',
'- Thông lượng trong bảng chỉ là `số frame / processing_time_s` ghi trong manifest. Máy chạy, batching, GPU/CPU và mức song song không được kiểm soát/tường trình đầy đủ, nên không dùng để khẳng định model nào nhanh hơn một cách tổng quát.',
'- Bộ metric gắn cờ `ANKLE_APPROX` cho YOLO vì tính góc cổ chân bằng hướng cẳng chân; MediaPipe có foot-index để tính góc trực tiếp. Đây là đánh đổi khi chọn YOLO nếu đánh giá kỹ thuật cần góc cổ chân chính xác.',
'', '## Khuyến nghị đưa vào luận văn','',
'Có thể kết luận: “Trong đánh giá ghép cặp trên 33 video (22 video HLV, 11 video học viên), YOLOv8m-Pose cho tỷ lệ frame hợp lệ cao hơn MediaPipe ở 32/33 video. Trung vị `pct_valid` của YOLO đạt 83,9% trên nhóm HLV và 74,7% trên nhóm học viên, so với 6,3% và 22,2% của MediaPipe. Kết quả hỗ trợ lựa chọn YOLOv8m-Pose trong lần đánh giá này. Do chưa có nhãn keypoint ground-truth và chưa chạy RTMPose-M trên cùng tập video, kết quả chỉ phản ánh độ sẵn sàng/độ phủ keypoint theo điều kiện hợp lệ của pipeline, chưa chứng minh sai số tọa độ thấp hơn hoặc ưu thế của RTMPose-M.”','',
'Để nối kết luận lịch sử với hệ thống hiện tại, cần chạy RTMPose-M, YOLOv8m-Pose và MediaPipe trên cùng danh sách video, cùng cấu hình decode/resize, lưu lại môi trường thiết bị, rồi đánh giá thêm PCK/OKS hoặc sai số góc trên tập frame đã gán nhãn thủ công.','',
'## Hình minh họa','',
'### Trung vị tỷ lệ frame hợp lệ và detect', '', '![So sánh median frame hợp lệ và detect](01_ty_le_hop_le_va_detect.png)', '',
'### So sánh ghép cặp theo từng video', '', '![Tỷ lệ frame hợp lệ ghép cặp theo video](02_doi_chieu_ghep_cap.png)', '',
'### Kết quả QC theo model chính YOLO', '', '![Kết quả QC theo YOLO](03_quyet_dinh_qc.png)', '',
'## Nguồn dữ liệu','',
'- `test_posemodal/_aggregated/summary_video_level.csv`, `test_posemodal/_figures/evaluation_report.txt`, `test_posemodal/_figures/video_decision.csv`, `test_posemodal/_aggregated/run_manifest.json`.',
'- `test_posemodal_trainee/_aggregated/summary_video_level.csv`, `test_posemodal_trainee/_figures/evaluation_report.txt`, `test_posemodal_trainee/_figures/video_decision.csv`, `test_posemodal_trainee/_aggregated/run_manifest.json`.',
'- Định nghĩa validity/metric và điều kiện đánh giá được đối chiếu với `tools/extract_pose/extract_pose_dataset.py` và `stage1_data/visualize_dataset.py` trong bản dự án hiện tại.']
(out/'Bao_cao_so_sanh_model_pose.md').write_text('\n'.join(lines),encoding='utf-8')
print(out)
print('Created:',*[p.name for p in out.iterdir()],sep='\n')
