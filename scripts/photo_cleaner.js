/**
 * photo_cleaner.js - Script phát hiện và di chuyển các ảnh chất lượng quá xấu vào TrashQuarantine
 * Hỗ trợ quét cả d:\Canon 5D2 và F:\Canon 5D2
 */

const fs = require('fs');
const path = require('path');
const { analyzePhoto } = require('./photo_analyzer');
const { scanPhotoPairs } = require('./photo_exporter');

const args = process.argv.slice(2);
function getArgValue(flag) {
  const index = args.indexOf(flag);
  return index !== -1 && index + 1 < args.length ? args[index + 1] : null;
}

const targetDirArg = getArgValue('--dir') || 'd:\\Canon 5D2';
const isDryRun = args.includes('--dry-run');

const targetDir = path.resolve(targetDirArg);
const quarantineMasterDir = path.join(targetDir, 'TrashQuarantine');

console.log(`\n===========================================================================`);
console.log(`🧹 BẮT ĐẦU XỬ LÝ DỌN DẸP & CÁCH LY ÁNH BAD TẠI: "${targetDir}"`);
console.log(`📁 Thư mục cách ly: "${quarantineMasterDir}"`);
console.log(`⚡ Chế độ: ${isDryRun ? 'MÔ PHỎNG (Dry-Run)' : 'THỰC THI (Move file)'}\n`);

const entries = fs.readdirSync(targetDir, { withFileTypes: true });
const folders = entries
  .filter(e => e.isDirectory() && (e.name.startsWith('20') || e.name.startsWith('2000')) && e.name !== 'TrashQuarantine' && e.name !== 'ImageSelected' && e.name !== 'AISelect')
  .map(e => e.name)
  .sort();

console.log(`🔍 Tìm thấy ${folders.length} thư mục ảnh để kiểm tra chất lượng.\n`);

const quarantineSummary = [];

for (let i = 0; i < folders.length; i++) {
  const folderName = folders[i];
  const folderPath = path.join(targetDir, folderName);

  const pairs = scanPhotoPairs(folderPath);
  if (pairs.length === 0) continue;

  const lowQualityPairs = [];

  for (const pair of pairs) {
    const analysis = analyzePhoto(pair.jpgPath);
    // Tiêu chí ảnh chất lượng quá xấu: Sharpness < 40 HOẶC phơi sáng quá tối (<35) / quá sáng (>225)
    const isSevereBlur = analysis.sharpnessScore < 40;
    const isExtremeExposure = analysis.avgBrightness < 35 || analysis.avgBrightness > 225;

    if (isSevereBlur || isExtremeExposure) {
      lowQualityPairs.push({
        pair,
        analysis,
        reason: isSevereBlur ? `Mờ nhòe nặng (Nét: ${analysis.sharpnessScore})` : `Phơi sáng lỗi nặng (Sáng: ${analysis.avgBrightness}/255)`
      });
    }
  }

  if (lowQualityPairs.length === 0) {
    console.log(`  - [${folderName}] ✅ Tất cả ảnh đều đạt tiêu chuẩn kỹ thuật.`);
    continue;
  }

  console.log(`  - [${folderName}] ⚠️ Phát hiện ${lowQualityPairs.length}/${pairs.length} ảnh quá xấu cần cách ly...`);

  const folderQuarantineDir = path.join(quarantineMasterDir, folderName);
  const rawDir = path.join(folderQuarantineDir, 'RAW');
  const jpgDir = path.join(folderQuarantineDir, 'JPG');

  if (!isDryRun) {
    fs.mkdirSync(rawDir, { recursive: true });
    fs.mkdirSync(jpgDir, { recursive: true });
  }

  for (const item of lowQualityPairs) {
    const pair = item.pair;
    if (pair.jpgPath && fs.existsSync(pair.jpgPath)) {
      const destJpg = path.join(jpgDir, path.basename(pair.jpgPath));
      if (!isDryRun) fs.renameSync(pair.jpgPath, destJpg);
    }
    if (pair.cr2Path && fs.existsSync(pair.cr2Path)) {
      const destCr2 = path.join(rawDir, path.basename(pair.cr2Path));
      if (!isDryRun) fs.renameSync(pair.cr2Path, destCr2);
    }
  }

  quarantineSummary.push({
    folderName,
    totalPairs: pairs.length,
    quarantinedCount: lowQualityPairs.length,
    items: lowQualityPairs
  });
}

// Xuất file báo cáo cách ly Trash_Quarantine_Report.md
const reportPath = path.join(quarantineMasterDir, 'Trash_Quarantine_Report.md');
const reportContent = `# Báo Cáo Thống Kê Ảnh Cách Ly (TrashQuarantine Report)

**Ổ đĩa xử lý**: \`${targetDir}\`
**Ngày di chuyển cách ly**: ${new Date().toLocaleString('vi-VN')}
**Tổng số thư mục có ảnh bị cách ly**: ${quarantineSummary.length} thư mục
**Chế độ**: ${isDryRun ? 'Mô phỏng (Dry-Run)' : 'Thực thi di chuyển file'}

---

## ⚠️ DANH SÁCH ÁNH ĐÃ CÁCH LY VÀO TRASHQUARANTINE

${quarantineSummary.map((sec, idx) => `
### 📁 ${idx + 1}. Thư mục \`${sec.folderName}\` (${sec.quarantinedCount}/${sec.totalPairs} ảnh bị cách ly)

| STT | File Ảnh | Lý Do Cách Ly | Điểm Nét | Độ Sáng | Trạng Thái |
|:---:|:---|:---|:---:|:---:|:---:|
${sec.items.map((item, itemIdx) => `| ${itemIdx + 1} | \`${item.analysis.fileName}\` | ${item.reason} | ${item.analysis.sharpnessScore} | ${item.analysis.avgBrightness}/255 | ${item.analysis.exposureStatus} |`).join('\n')}
`).join('\n')}

---

## 🔒 HƯỚNG DẪN KHÔI PHỤC HOẶC XÓA ĐĨA
1. Tất cả file trong danh sách trên đã được di chuyển an toàn vào \`${quarantineMasterDir}\`.
2. Bạn có thể mở từng thư mục trong \`TrashQuarantine\` để kiểm tra lại.
3. Nếu đồng ý xóa vĩnh viễn giải phóng dung lượng, bạn chỉ cần xóa thư mục \`TrashQuarantine\`.
`;

if (!isDryRun && quarantineSummary.length > 0) {
  fs.mkdirSync(quarantineMasterDir, { recursive: true });
  fs.writeFileSync(reportPath, reportContent, 'utf-8');
}

const totalQuarantined = quarantineSummary.reduce((acc, curr) => acc + curr.quarantinedCount, 0);

console.log(`\n===========================================================================`);
console.log(`✅ HOÀN THÀNH QUY TRÌNH DỌN DẸP & CÁCH LY!`);
console.log(`📊 Tổng số ảnh quá xấu đã di chuyển vào TrashQuarantine: ${totalQuarantined} bộ ảnh.`);
if (!isDryRun && totalQuarantined > 0) {
  console.log(`📄 Báo cáo chi tiết đã lưu tại: "${reportPath}"`);
}
console.log(`===========================================================================\n`);
