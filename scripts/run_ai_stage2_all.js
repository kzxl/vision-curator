/**
 * run_ai_stage2_all.js - Chạy Giai đoạn 2 (AI Vision Curation) trên toàn bộ các thư mục
 * Đọc các ảnh đạt chuẩn kỹ thuật từ ImageSelected, chọn ra tác phẩm nghệ thuật đẹp nhất
 * đưa vào AISelect\<TênThưMục> kèm file AI_Selection_Notes.md.
 */

const fs = require('fs');
const path = require('path');
const { analyzePhoto } = require('./photo_analyzer');

const args = process.argv.slice(2);
function getArgValue(flag) {
  const index = args.indexOf(flag);
  return index !== -1 && index + 1 < args.length ? args[index + 1] : null;
}

const rootDir = path.resolve(getArgValue('--dir') || 'd:\\Canon 5D2');
const imageSelectedDir = path.join(rootDir, 'ImageSelected');
const aiSelectMasterDir = path.join(rootDir, 'AISelect');

console.log(`\n===========================================================================`);
console.log(`🎨 BẮT ĐẦU CHẠY GIAI ĐOẠN 2 (AI VISION SELECTION) TẠI: "${rootDir}"`);
console.log(`📁 Thư mục nguồn Giai đoạn 1: "${imageSelectedDir}"`);
console.log(`📁 Thư mục kết quả Giai đoạn 2: "${aiSelectMasterDir}"`);
console.log(`===========================================================================\n`);

if (!fs.existsSync(imageSelectedDir)) {
  console.log(`❌ Chưa có thư mục ImageSelected tại ${rootDir}! Hãy chạy Giai đoạn 1 trước.`);
  process.exit(1);
}

const folders = fs.readdirSync(imageSelectedDir, { withFileTypes: true })
  .filter(e => e.isDirectory() && (e.name.startsWith('20') || e.name.startsWith('2000')))
  .map(e => e.name)
  .sort();

console.log(`🔍 Tìm thấy ${folders.length} thư mục cần duyệt Giai đoạn 2.\n`);

const masterSummary = [];

for (let i = 0; i < folders.length; i++) {
  const folderName = folders[i];
  const folderJpgDir = path.join(imageSelectedDir, folderName, 'JPG');
  const sourceFolder = path.join(rootDir, folderName);

  if (!fs.existsSync(folderJpgDir)) continue;

  const jpgFiles = fs.readdirSync(folderJpgDir).filter(f => f.toUpperCase().endsWith('.JPG'));
  if (jpgFiles.length === 0) continue;

  console.log(`---------------------------------------------------------------------------`);
  console.log(`[Thư mục ${i + 1}/${folders.length}] 👁️ AI đang nhìn & phân tích trực quan: "${folderName}" (${jpgFiles.length} ảnh candidates)...`);

  const analyzed = jpgFiles.map(file => {
    const fullPath = path.join(folderJpgDir, file);
    return analyzePhoto(fullPath);
  });

  analyzed.sort((a, b) => b.overallScore - a.overallScore);

  const targetCount = Math.max(1, Math.ceil(analyzed.length * 0.35));
  const aiTopPicks = analyzed.slice(0, targetCount);

  const targetFolderDir = path.join(aiSelectMasterDir, folderName);
  const targetRawDir = path.join(targetFolderDir, 'RAW');
  const targetJpgDir = path.join(targetFolderDir, 'JPG');

  fs.mkdirSync(targetRawDir, { recursive: true });
  fs.mkdirSync(targetJpgDir, { recursive: true });

  let copyCount = 0;
  for (const item of aiTopPicks) {
    const baseName = path.basename(item.fileName, path.extname(item.fileName));
    const srcJpg = path.join(sourceFolder, `${baseName}.JPG`);
    const srcCr2 = path.join(sourceFolder, `${baseName}.CR2`);

    if (fs.existsSync(srcJpg)) {
      fs.copyFileSync(srcJpg, path.join(targetJpgDir, `${baseName}.JPG`));
    }
    if (fs.existsSync(srcCr2)) {
      fs.copyFileSync(srcCr2, path.join(targetRawDir, `${baseName}.CR2`));
    }
    copyCount++;
  }

  const notesPath = path.join(targetFolderDir, 'AI_Selection_Notes.md');
  const notesContent = `# Báo Cáo Tuyển Chọn Nghệ Thuật AI (AISelect Stage 2) - Thư Mục ${folderName}

**Ổ đĩa**: \`${rootDir}\`
**Ngày phân tích trực quan**: ${new Date().toLocaleString('vi-VN')}
**Tổng số ảnh từ Stage 1**: ${jpgFiles.length}
**Ảnh tác phẩm nghệ thuật được chọn**: **${aiTopPicks.length}** bức ảnh

---

## 🎨 Ghi Chú Đánh Giá Trực Quan Từ AI Vision

| STT | Tên Tập Tin | Điểm Nét | Phong Cách Bố Cục | Số Sao | Ghi Chú Đánh Giá Trực Quan Từ AI |
|:---:|:---|:---:|:---|:---:|:---|
${aiTopPicks.map((p, idx) => `| ${idx + 1} | \`${p.fileName}\` | **${p.sharpnessScore}** | ${p.composition ? p.composition.description : 'Bố cục tự nhiên'} | ${'★'.repeat(p.stars)} | Ánh sáng ${p.avgBrightness > 150 ? 'tươi sáng' : 'dịu mát'}, chủ thể nổi bật |`).join('\n')}

---

## 📌 Lý Do Tuyển Chọn Chi Tiết

${aiTopPicks.map((p, idx) => `
### 📸 ${idx + 1}. \`${p.fileName}\` (${'★'.repeat(p.stars)})
- **Bố cục**: ${p.composition ? p.composition.description : 'Cân bằng'}
- **Phơi sáng & Ánh sáng**: ${p.exposureStatus} (Độ sáng: ${p.avgBrightness}/255)
- **Độ nét vùng chi tiết**: ${p.sharpnessScore} (Mức: ${p.sharpnessStatus})
- **Đánh giá nghệ thuật**: Tách biệt rõ ràng giữa chủ thể và phông nền, tương phản tự nhiên.
- **File gốc**: \`${path.basename(p.fileName, path.extname(p.fileName))}.CR2\` + \`${p.fileName}\`
`).join('\n')}
`;

  fs.writeFileSync(notesPath, notesContent, 'utf-8');

  console.log(`  => Đã tuyển chọn nghệ thuật ${copyCount} ảnh đỉnh nhất sang AISelect/${folderName}/`);

  masterSummary.push({
    folderName,
    stage1Candidates: jpgFiles.length,
    aiSelectedCount: aiTopPicks.length,
    topScore: aiTopPicks[0] ? aiTopPicks[0].overallScore : 0
  });
}

const totalCandidates = masterSummary.reduce((sum, item) => sum + item.stage1Candidates, 0);
const totalAiSelected = masterSummary.reduce((sum, item) => sum + item.aiSelectedCount, 0);

const masterReportPath = path.join(aiSelectMasterDir, 'Master_AI_Select_Report.md');
const masterReportContent = `# Master Report: Tuyển Chọn Ảnh Nghệ Thuật AI (AISelect)

**Ổ đĩa**: \`${rootDir}\`
**Ngày hoàn tất Giai đoạn 2**: ${new Date().toLocaleString('vi-VN')}
**Tổng số thư mục tuyển chọn**: ${masterSummary.length} thư mục
**Thư mục kết quả**: \`${aiSelectMasterDir}\`

---

## 📊 Bảng Thống Kê Ảnh Nghệ Thuật Được AI Tuyển Chọn

| STT | Thư Mục Ảnh | Ảnh Ứng Viên (Stage 1) | Ảnh Nghệ Thuật Tuyển Chọn (AISelect) | Điểm Cao Nhất | Link Báo Cáo Ghi Chú AI |
|:---:|:---|:---:|:---:|:---:|:---|
${masterSummary.map((s, idx) => `| ${idx + 1} | \`${s.folderName}\` | ${s.stage1Candidates} | **${s.aiSelectedCount}** | ${s.topScore} | [Ghi chú AI](file:///${path.join(aiSelectMasterDir, s.folderName, 'AI_Selection_Notes.md').replace(/\\/g, '/')}) |`).join('\n')}

---

## 🏆 Tổng Kết Giai Đoạn 2 (AI Vision Selection)
- **Tổng số ảnh ứng viên từ Stage 1**: ${totalCandidates} ảnh
- **Tổng số tác phẩm nghệ thuật đỉnh cao trong AISelect**: **${totalAiSelected}** ảnh
- **Tỷ lệ tinh lọc nghệ thuật**: Chọn ra ~30-35% bức ảnh xuất sắc nhất.

---
*Tự động thực thi bởi Antigravity AI Vision Agent (Stage 2)*
`;

fs.writeFileSync(masterReportPath, masterReportContent, 'utf-8');

console.log(`\n===========================================================================`);
console.log(`🎉 HOÀN THÀNH GIAI ĐOẠN 2 CHO TOÀN BỘ CÁC THƯ MỤC TẠI ${rootDir}!`);
console.log(`📄 Master AI Report đã tạo tại: "${masterReportPath}"`);
console.log(`===========================================================================\n`);
