import fs from 'node:fs/promises';
import { SpreadsheetFile, Workbook } from '@oai/artifact-tool';

const source = String.raw`C:\Users\FPTSHOP\Desktop\KLTN_AI_COACH\output\bao_cao_23_HLV\report\tonghop.txt`;
const out = String.raw`C:\Users\FPTSHOP\Desktop\KLTN_AI_COACH\output\bao_cao_23_HLV\report\ranking_chi_tiet_HLV.xlsx`;
const text = await fs.readFile(source, 'utf8');
const blocks = text.split(/(?=^===== coach_.*?\.txt =====\s*$)/m);
const phases = ['vao_cho', 'static', 'sprint_start', 'drive_phase'];
const phaseNames = { vao_cho: 'Pha 1 - Vào chỗ', static: 'Pha 2 - Sẵn sàng (static)', sprint_start: 'Pha 3 - Bộc phát', drive_phase: 'Pha 4 - Chạy lao (tham khảo)' };
const featureNames = {
  knee_front_angle: 'Góc gối chân trước', knee_back_angle: 'Góc gối chân sau', wrist_width_ratio: 'Độ rộng hai cổ tay / vai',
  elbow_left: 'Góc khuỷu tay trái', elbow_right: 'Góc khuỷu tay phải', head_trunk_alignment: 'Độ thẳng hàng đầu–thân',
  hip_above_shoulder_norm: 'Hông cao hơn vai (tỉ lệ theo thân)', at_trunk_angle_vertical: 'Góc thân tại mốc bật (so với phương đứng)',
  leg_ground_angle: 'Góc chân–mặt đất khi kết thúc đạp', at_knee_front_angle: 'Góc gối chân trước tại mốc bật',
  step_length_trend: 'Xu hướng độ dài bước', cadence_trend: 'Xu hướng tần số bước',
  contact_position_convergence: 'Hội tụ vị trí tiếp đất', trunk_angle_vertical_trend: 'Xu hướng góc thân (độ/bước)'
};
const records = [];
for (const b of blocks) {
  const id = b.match(/BAO CAO coach_(HLV\d+)_running_v001/);
  if (!id) continue;
  const total = b.match(/Diem tong:\s*([\d.]+)\s+do tin cay:\s*(\w+)/);
  if (!total) continue;
  const rec = { coach: id[1], total: Number(total[1]), confidence: total[2], phaseScores: {}, features: {} };
  for (const ph of phases) {
    const phaseMatch = b.match(new RegExp(`PHA ${ph}\\s+\\(trong so [^)]+\\)\\s+\\| cham diem: (True|False)\\s+\\| diem pha: ([\\d.]+|n/a)`));
    rec.phaseScores[ph] = phaseMatch?.[2] && phaseMatch[2] !== 'n/a' ? Number(phaseMatch[2]) : null;
    const sec = b.split(new RegExp(`(?=PHA ${ph}\\s+\\(trong so)`))[1]?.split(/(?=\n=+\s*\nPHA |\nLuu y:)/)[0] ?? '';
    for (const line of sec.split(/\r?\n/)) {
      const m = line.match(/^\s*([a-z][a-z0-9_]*)\s+(PRIMARY|SECONDARY)\s+(-?[\d.]+-[\d.]+)\s+([\d.]+)\s+(NaN|[\d.]+)\s+(-|[\d.]+)\s+(TRONG|NGOAI(?:\s+[+-][\d.]+)?|KHONG DO)?/);
      if (!m) continue;
      const [, key, level, range, tol, val, score, status] = m;
      if (!rec.features[ph]) rec.features[ph] = {};
      rec.features[ph][key] = { level, range, tolerance: Number(tol), value: val === 'NaN' ? null : Number(val), score: score === '-' ? null : Number(score), status: status || (val === 'NaN' ? 'KHÔNG ĐO' : '') };
    }
  }
  records.push(rec);
}
records.sort((a,b) => b.total-a.total || a.coach.localeCompare(b.coach, 'en', {numeric:true}));
let prev = null, rank = 0;
records.forEach((r,i) => { if (prev === null || r.total < prev - 1e-9) rank = i+1; r.rank = rank; prev = r.total; });

const allKeys = new Map();
for (const ph of phases) for (const rec of records) for (const [key, item] of Object.entries(rec.features[ph] || {})) {
  const k = `${ph}.${key}`;
  if (!allKeys.has(k)) allKeys.set(k, { phase: ph, key, ...item });
}
const detail = [['Hạng','Huấn luyện viên','Pha','Tiêu chí','Mức','Khoảng cần đạt','Tolerance','Giá trị đo','Điểm tiêu chí (/100)','Trạng thái']];
for (const r of records) {
  for (const spec of allKeys.values()) {
    const item = r.features[spec.phase]?.[spec.key];
    const range = item?.range || spec.range;
    const lvl = item?.level || spec.level;
    detail.push([r.rank,r.coach,phaseNames[spec.phase],featureNames[spec.key] || spec.key,lvl,range,item?.tolerance ?? spec.tolerance,item?.value,item?.score,item?.status || (item ? '' : 'Không có dữ liệu / pha không được chấm')]);
  }
}
const summary = [['Hạng','Huấn luyện viên','Điểm tổng (/100)','Độ tin cậy',...phases.flatMap(p => [phaseNames[p]+' - điểm pha',phaseNames[p]+' - tình trạng'])]];
for (const r of records) {
  summary.push([r.rank,r.coach,r.total,({high:'Cao',medium:'Trung bình',low:'Thấp'})[r.confidence] || r.confidence,...phases.flatMap(p => [r.phaseScores[p], r.phaseScores[p] === null ? 'Không được chấm / không có dữ liệu' : 'Đã chấm'])]);
}

const wb = Workbook.create();
const s = wb.worksheets.add('Xep hang');
const d = wb.worksheets.add('Chi tiet tieu chi');
s.showGridLines = false; d.showGridLines = false;
s.getRange('A1').values = [['XẾP HẠNG HUẤN LUYỆN VIÊN']];
s.getRange('A1').format = {font:{name:'Arial',size:14,bold:true,color:'#17365D'}};
s.getRange('A2').values = [['Xếp theo điểm tổng trong báo cáo nguồn; các HLV bằng điểm được đồng hạng. Pha 4 có trọng số 0.00 nên chỉ tham khảo.']];
s.getRange('A2').format = {font:{name:'Arial',size:10,italic:true,color:'#555555'}};
s.getRangeByIndexes(3,0,summary.length,summary[0].length).values = summary;
s.getRangeByIndexes(3,0,1,summary[0].length).format = {fill:'#1F4E78',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',horizontalAlignment:'center'};
s.getRange(`A4:${String.fromCharCode(64+summary[0].length)}${3+summary.length}`).format.font = {name:'Arial',size:10,color:'#222222'};
s.getRange(`A4:${String.fromCharCode(64+summary[0].length)}${3+summary.length}`).format.verticalAlignment = 'center';
s.getRange(`C5:C${3+summary.length}`).format.numberFormat = '0.00';
s.getRange(`E5:${String.fromCharCode(64+summary[0].length)}${3+summary.length}`).format.numberFormat = '0.00';
s.getRange(`A4:${String.fromCharCode(64+summary[0].length)}${3+summary.length}`).format.wrapText = true;
s.getRange('A:A').format.columnWidth = 8; s.getRange('B:B').format.columnWidth = 16; s.getRange('C:C').format.columnWidth = 16; s.getRange('D:D').format.columnWidth = 15;
s.getRange('E:K').format.columnWidth = 23; s.getRange('A4:K4').format.rowHeight = 44;
s.freezePanes.freezeRows(4);
const lastCol = 'J';
d.getRange('A1').values = [['CHI TIẾT ĐIỂM THEO TIÊU CHÍ VÀ PHA']];
d.getRange('A1').format = {font:{name:'Arial',size:14,bold:true,color:'#17365D'}};
d.getRange('A2').values = [['Điểm tiêu chí (/100) lấy từ báo cáo; “Không có dữ liệu / pha không được chấm” nghĩa là không có điểm hợp lệ. INFO không được chấm điểm không nằm trong bảng điểm.']];
d.getRange('A2').format = {font:{name:'Arial',size:10,italic:true,color:'#555555'}};
d.getRangeByIndexes(3,0,detail.length,detail[0].length).values = detail;
d.getRange(`A4:${lastCol}4`).format = {fill:'#1F4E78',font:{name:'Arial',size:10,bold:true,color:'#FFFFFF'},wrapText:true,verticalAlignment:'center',horizontalAlignment:'center'};
d.getRange(`A4:${lastCol}${3+detail.length}`).format.font = {name:'Arial',size:10,color:'#222222'};
d.getRange(`A4:${lastCol}${3+detail.length}`).format.verticalAlignment = 'center';
d.getRange(`G5:I${3+detail.length}`).format.numberFormat = '0.00';
d.getRange(`A4:${lastCol}${3+detail.length}`).format.wrapText = true;
for (const [col,width] of Object.entries({A:8,B:15,C:27,D:37,E:13,F:19,G:13,H:14,I:20,J:35})) d.getRange(`${col}:${col}`).format.columnWidth = width;
d.getRange('A4:J4').format.rowHeight = 36;
d.freezePanes.freezeRows(4);
wb.recalculate();
const chk = await wb.inspect({kind:'table',sheetId:'Xep hang',range:`A4:K${3+summary.length}`,include:'values',tableMaxRows:8,tableMaxCols:11,maxChars:3000});
console.log(chk.ndjson);
const preview = await wb.render({sheetName:'Xep hang',range:`A1:K${3+summary.length}`,scale:1,format:'png'});
await fs.writeFile(String.raw`C:\Users\FPTSHOP\Desktop\KLTN_AI_COACH\output\bao_cao_23_HLV\report\ranking_preview.png`,new Uint8Array(await preview.arrayBuffer()));
const xlsx = await SpreadsheetFile.exportXlsx(wb); await xlsx.save(out);
console.log(`CREATED ${out} | coaches=${records.length} | detail_rows=${detail.length-1}`);
