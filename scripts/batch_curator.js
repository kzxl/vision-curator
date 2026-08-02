/**
 * batch_curator.js - Quét toàn bộ kho ảnh d:\Canon 5D2, phân tích độ nét, bố cục, loại trùng
 * và tổng hợp ảnh đẹp vào thư mục d:\Canon 5D2\ImageSelected\<TênThưMục>
 */

const fs = require('fs');
const path = require('path');
const { analyzePhoto } = require('./photo_analyzer');
const { deduplicatePhotos } = require('./photo_deduplicator');
const { scanPhotoPairs } = require('./photo_exporter');

const rootDir = 'd:\\Canon 5D2';
const masterOutputDir = path.join(rootDir, 'ImageSelected');

console.log(`\n===========================================================================`);
console.log(`🚀 BẮT ĐẦU XỬ LÝ BATCH TOÀN BỘ KHO ÁNH TẠI: "${rootDir}"`);
console.log(`📁 Thư mục lưu trữ tập trung: "${masterOutputDir}"`);
console.log(`===========================================================================\n`);

const entries = fs.readdirSync(rootDir, { withFileTypes: true });
const targetFolders = entries
  .filter(e => e.isDirectory() && (e.name.startsWith('20') || e.name.startsWith('2000')))
  .map(e => e.name)
  .sort();

console.log(`🔍 Phát hiện ${targetFolders.length} thư mục ảnh chụp.\n`);

const masterSummary = [];

for (let i = 0; i < targetFolders.length; i++) {
  const folderName = targetFolders[i];
  const folderPath = path.join(rootDir, folderName);

  const pairs = scanPhotoPairs(folderPath);
  if (pairs.length === 0) {
    continue;
  }

  console.log(`---------------------------------------------------------------------------`);
  console.log(`[Thư mục ${i + 1}/${targetFolders.length}] 📂 Đang xử lý: "${folderName}" (${pairs.length} bộ ảnh)...`);

  // Phân tích kỹ thuật & Bố cục
  const analyzedPhotos = pairs.map(pair => ({
    ...analyzePhoto(pair.jpgPath),
    pair
  }));

  // Gom nhóm trùng lặp
  const dedupResults = deduplicatePhotos(analyzedPhotos, 10);
  const selectedPhotos = dedupResults.bestShots.filter(p => p.stars >= 4);

  // Tạo thư mục đích cho từng ngày chụp
  const folderOutDir = path.join(masterOutputDir, folderName);
  const rawDir = path.join(folderOutDir, 'RAW');
  const jpgDir = path.join(folderOutDir, 'JPG');

  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(jpgDir, { recursive: true });

  let copyCount = 0;
  for (const photo of selectedPhotos) {
    const pair = photo.pair;
    if (pair.jpgPath && fs.existsSync(pair.jpgPath)) {
      fs.copyFileSync(pair.jpgPath, path.join(jpgDir, path.basename(pair.jpgPath)));
    }
    if (pair.cr2Path && fs.existsSync(pair.cr2Path)) {
      fs.copyFileSync(pair.cr2Path, path.join(rawDir, path.basename(pair.cr2Path)));
    }
    copyCount++;
  }

  // Tạo báo cáo địa phương cho thư mục này
  const reportPath = path.join(folderOutDir, 'BaoCao_BoCuc.md');
  const localReport = `# Báo Cáo Phân Tích Bố Cục & Chọn Ảnh - Thư Mục ${folderName}

**Ngày xử lý**: ${new Date().toLocaleString('vi-VN')}
**Tổng bộ ảnh nguồn**: ${pairs.length}
**Ảnh được chọn vào ImageSelected**: ${selectedPhotos.length} bức ảnh

---

| STT | Tên File | Độ Nét | Đánh Giá Bố Cục | Số Sao | Trạng Thái Phơi Sáng |
|:---:|:---|:---:|:---|:---:|:---:|
${selectedPhotos.map((p, idx) => `| ${idx + 1} | \`${p.fileName}\` | **${p.sharpnessScore}** | ${p.composition ? p.composition.description : 'Cân bằng'} | ${'★'.repeat(p.stars)} | ${p.exposureStatus} |`).join('\n')}
`;

  fs.writeFileSync(reportPath, localReport, 'utf-8');

  console.log(`  => Đã chọn & copy ${copyCount} ảnh nét, phơi sáng chuẩn sang ImageSelected/${folderName}/`);

  masterSummary.push({
    folderName,
    totalPairs: pairs.length,
    selectedCount: selectedPhotos.length,
    duplicatesCount: dedupResults.duplicates.length,
    topSharpness: selectedPhotos.length > 0 ? Math.max(...selectedPhotos.map(p => p.sharpnessScore)) : 0
  });
}

// Xuất Master Report tổng hợp toàn bộ các thư mục
const masterReportPath = path.join(masterOutputDir, 'Master_Summary_Report.md');
const masterReportContent = `# Master Report: Tổng Hợp Phân Loại Kho Ảnh Canon 5D Mark II

**Ngày quét tổng thể**: ${new Date().toLocaleString('vi-VN')}
**Tổng số thư mục đã xử lý**: ${masterSummary.length} thư mục
**Thư mục kết quả**: \`${masterOutputDir}\`

---

## 📊 Bảng Thống Kê Tổng Hợp Theo Thư Mục Chụp

| STT | Tên Thư Mục | Tổng Bộ Ảnh | Ảnh Tuyển Chọn (ImageSelected) | Ảnh Trùng Lặp Loại Bỏ | Điểm Nét Cao Nhất | Link Báo Cáo |
|:---:|:---|:---:|:---:|:---:|:---:|:---|
${masterSummary.map((s, idx) => `| ${idx + 1} | \`${s.folderName}\` | ${s.totalPairs} | **${s.selectedCount}** | ${s.duplicatesCount} | ${s.topSharpness} | [Báo cáo](file:///${path.join(masterOutputDir, s.folderName, 'BaoCao_BoCuc.md').replace(/\\/g, '/')}) |`).join('\n')}

---

## 🎯 Tổng Kết Kho Ảnh
- **Tổng số ảnh trong toàn bộ kho**: ${masterSummary.reduce((acc, curr) => acc + curr.totalPairs, 0)} bộ ảnh
- **Tổng số ảnh đẹp tuyển chọn**: **${masterSummary.reduce((acc, curr) => acc + curr.selectedCount, 0)}** bộ ảnh (Đã phân loại sang RAW và JPG)
- **Tổng số ảnh trùng lặp**: ${masterSummary.reduce((acc, curr) => acc + curr.duplicatesCount, 0)} bộ ảnh

---
*Tự động khởi tạo bởi Antigravity Photo Curator Skills*
`;

fs.writeFileSync(masterReportPath, masterReportContent, 'utf-8');

console.log(`\n===========================================================================`);
console.log(`🎉 HOÀN THÀNH BATCH QUÉT TOÀN BỘ CÁC THƯ MỤC!`);
console.log(`📄 Master Report đã tạo tại: "${masterReportPath}"`);
console.log(`===========================================================================\n`);
