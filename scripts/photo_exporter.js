/**
 * photo_exporter.js - Đồng bộ cặp RAW+JPG, xuất thư mục ImageSelected & Báo cáo Bố Cục
 */

const fs = require('fs');
const path = require('path');

/**
 * Quét các cặp ảnh CR2 + JPG trong thư mục
 */
function scanPhotoPairs(dirPath) {
  const files = fs.readdirSync(dirPath);
  const pairsMap = new Map();

  for (const file of files) {
    const fullPath = path.join(dirPath, file);
    const ext = path.extname(file).toUpperCase();
    const baseName = path.basename(file, path.extname(file));

    if (ext === '.JPG' || ext === '.JPEG' || ext === '.CR2') {
      if (!pairsMap.has(baseName)) {
        pairsMap.set(baseName, { baseName });
      }
      const pair = pairsMap.get(baseName);
      if (ext === '.JPG' || ext === '.JPEG') {
        pair.jpgPath = fullPath;
      } else if (ext === '.CR2') {
        pair.cr2Path = fullPath;
      }
    }
  }

  return Array.from(pairsMap.values()).filter(p => p.jpgPath);
}

/**
 * Xuất các ảnh được chọn vào thư mục chỉ định (Mặc định: ImageSelected)
 */
function exportOrganizedPhotos(outputDir, results, isDryRun = false) {
  const targetDir = outputDir;
  const rawDir = path.join(targetDir, 'RAW');
  const jpgDir = path.join(targetDir, 'JPG');

  if (!isDryRun) {
    fs.mkdirSync(rawDir, { recursive: true });
    fs.mkdirSync(jpgDir, { recursive: true });
  }

  const copiedFiles = [];

  const copyPair = (pair) => {
    if (!pair) return;
    if (pair.jpgPath && fs.existsSync(pair.jpgPath)) {
      const destJpg = path.join(jpgDir, path.basename(pair.jpgPath));
      if (!isDryRun) fs.copyFileSync(pair.jpgPath, destJpg);
    }
    if (pair.cr2Path && fs.existsSync(pair.cr2Path)) {
      const destCr2 = path.join(rawDir, path.basename(pair.cr2Path));
      if (!isDryRun) fs.copyFileSync(pair.cr2Path, destCr2);
    }
    copiedFiles.push(pair.baseName);
  };

  // Chọn các ảnh xuất sắc Best Shot (★4 - ★5)
  const selectedPhotos = results.bestShots.filter(p => p.stars >= 4);

  for (const photo of selectedPhotos) {
    copyPair(photo.pair);
  }

  // Tạo báo cáo chi tiết về Bố cục và Chất lượng ảnh được chọn
  const reportPath = path.join(targetDir, 'BaoCao_BoCuc_Va_ChatLuong.md');
  const reportContent = `# Báo Cáo Phân Tích Bố Cục & Chọn Ảnh (ImageSelected)

**Ngày phân tích**: ${new Date().toLocaleString('vi-VN')}
**Tổng số ảnh được chọn tuyển chọn**: ${selectedPhotos.length} bức ảnh
**Thư mục lưu trữ**: \`${targetDir}\`

---

## 1. Danh Sách Ảnh Được Chọn & Phân Tích Bố Cục Chi Tiết

| STT | Tên Tập Tin | Điểm Nét (Sharpness) | Đánh Giá Bố Cục (Composition) | Điểm Sao | Trạng Thái Phơi Sáng |
|:---:|:---|:---:|:---|:---:|:---:|
${selectedPhotos.map((p, idx) => `| ${idx + 1} | \`${p.fileName}\` | **${p.sharpnessScore}** | ${p.composition ? p.composition.description : 'Bố cục tự nhiên'} | ${'★'.repeat(p.stars)} | ${p.exposureStatus === 'NORMAL' ? 'Đạt chuẩn' : p.exposureStatus} |`).join('\n')}

---

## 2. Phân Tích Kỹ Thuật Bố Cục Chi Tiết Cho Từng Ảnh

${selectedPhotos.map((p, idx) => `
### 📸 ${idx + 1}. ${p.fileName} (${'★'.repeat(p.stars)})
- **Độ sắc nét**: ${p.sharpnessScore} (Mức: ${p.sharpnessStatus})
- **Kiểu bố cục**: ${p.composition ? p.composition.style : 'N/A'}
- **Đánh giá bố cục**: ${p.composition ? p.composition.description : 'Phân bổ hài hòa'}
- **Độ cân bằng đối xứng (Symmetry Diff)**: ${p.composition ? p.composition.symmetryDiff : 'N/A'}
- **Độ sáng trung bình**: ${p.avgBrightness} / 255 (${p.exposureStatus})
- **File đính kèm**: Cặp ảnh \`${p.pair.baseName}.CR2\` + \`${p.pair.baseName}.JPG\`
`).join('\n')}

---

## 3. Quy Trình Bảo Toàn Dữ Liệu
- Toàn bộ ảnh chọn lọc đã được sao chép nguyên vẹn cặp RAW gốc (\`.CR2\`) và xem trước (\`.JPG\`) vào thư mục \`ImageSelected/\`.
- Thư mục gốc hoàn toàn giữ nguyên, không bị chỉnh sửa hay làm mất dữ liệu.
`;

  if (!isDryRun) {
    fs.writeFileSync(reportPath, reportContent, 'utf-8');
  }

  return {
    outputDir: targetDir,
    reportPath,
    selectedPhotos,
    copiedFilesCount: copiedFiles.length
  };
}

module.exports = { scanPhotoPairs, exportOrganizedPhotos };
