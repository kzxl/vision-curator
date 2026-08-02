/**
 * photo_exporter.js - Đồng bộ cặp RAW+JPG, xuất thư mục phân loại và báo cáo Markdown
 */

const fs = require('fs');
const path = require('path');

/**
 * Tìm tất cả các file ảnh trong thư mục và ghép cặp CR2 + JPG
 * @param {string} dirPath - Thư mục gốc chứa ảnh
 * @returns {Array<Object>} Danh sách các cặp ảnh { baseName, jpgPath, cr2Path }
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

  // Chỉ lấy các mục có chứa file JPG preview để phân tích
  return Array.from(pairsMap.values()).filter(p => p.jpgPath);
}

/**
 * Xuất và sắp xếp file vào thư mục đầu ra
 * @param {string} outputDir - Thư mục đích
 * @param {Object} results - Kết quả từ phân tích & loại trùng
 * @param {boolean} isDryRun - Chế độ mô phỏng không copy/move file thực tế
 */
function exportOrganizedPhotos(outputDir, results, isDryRun = false) {
  const topSelectedDir = path.join(outputDir, '01_Top_Selected');
  const acceptedDir = path.join(outputDir, '02_Accepted');
  const duplicatesDir = path.join(outputDir, '03_Duplicates');
  const lowQualityDir = path.join(outputDir, '04_Low_Quality');

  const subDirs = [
    path.join(topSelectedDir, 'RAW'), path.join(topSelectedDir, 'JPG'),
    path.join(acceptedDir, 'RAW'), path.join(acceptedDir, 'JPG'),
    path.join(duplicatesDir, 'RAW'), path.join(duplicatesDir, 'JPG'),
    path.join(lowQualityDir, 'RAW'), path.join(lowQualityDir, 'JPG')
  ];

  if (!isDryRun) {
    for (const dir of subDirs) {
      fs.mkdirSync(dir, { recursive: true });
    }
  }

  const copyPair = (pair, targetSubDir) => {
    if (isDryRun) return;
    if (pair.jpgPath && fs.existsSync(pair.jpgPath)) {
      const destJpg = path.join(targetSubDir, 'JPG', path.basename(pair.jpgPath));
      fs.copyFileSync(pair.jpgPath, destJpg);
    }
    if (pair.cr2Path && fs.existsSync(pair.cr2Path)) {
      const destCr2 = path.join(targetSubDir, 'RAW', path.basename(pair.cr2Path));
      fs.copyFileSync(pair.cr2Path, destCr2);
    }
  };

  const duplicateNames = new Set(results.duplicates.map(d => path.basename(d.fileName, path.extname(d.fileName))));

  // Copy Top Selected (5 Sao & Best Shot)
  for (const photo of results.bestShots) {
    const pair = photo.pair;
    if (!pair) continue;

    if (photo.stars === 5) {
      copyPair(pair, topSelectedDir);
    } else if (photo.stars >= 3) {
      copyPair(pair, acceptedDir);
    } else {
      copyPair(pair, lowQualityDir);
    }
  }

  // Copy Duplicates
  for (const dup of results.duplicates) {
    if (dup.pair) {
      copyPair(dup.pair, duplicatesDir);
    }
  }

  // Tạo file báo cáo Markdown Summary Report
  const reportPath = path.join(outputDir, 'Summary_Report.md');
  const reportContent = ` # Báo Cáo Phân Loại & Lọc Ảnh Tự Động (Canon 5D Mark II)

**Ngày xử lý**: ${new Date().toLocaleString('vi-VN')}
**Chế độ**: ${isDryRun ? 'Mô phỏng (Dry-Run)' : 'Thực thi xuất file'}

---

## 1. Thống Kê Tổng Quan
- **Tổng số bộ ảnh (Cặp RAW+JPG)**: ${results.totalCount}
- **Ảnh xuất sắc (01_Top_Selected ★5)**: ${results.bestShots.filter(p => p.stars === 5).length}
- **Ảnh đạt tiêu chuẩn (02_Accepted ★3-4)**: ${results.bestShots.filter(p => p.stars >= 3 && p.stars < 5).length}
- **Ảnh trùng lặp (03_Duplicates)**: ${results.duplicates.length}
- **Ảnh bị mờ/kém chất lượng (04_Low_Quality ★1-2)**: ${results.bestShots.filter(p => p.stars < 3).length}

---

## 2. Danh Sách Cụm Ảnh Trùng Lặp (Burst Shot Clusters)
${results.clusters.filter(c => c.count > 1).map((c, i) => `
### Cụm #${i + 1} (${c.count} bức ảnh)
- **Best Shot giữ lại**: \`${c.bestShot.fileName}\` (Điểm sắc nét: ${c.bestShot.sharpnessScore}, ${c.bestShot.stars} ★)
- **Ảnh trùng lặp loại ra**: ${c.members.slice(1).map(m => `\`${m.fileName}\``).join(', ')}
`).join('') || 'Không phát hiện cụm ảnh trùng lặp.'}

---

## 3. Quy Trình Bảo Toàn Dữ Liệu
- Tất cả các file RAW (\`.CR2\`) đều được di chuyển đồng bộ cùng file xem trước (\`.JPG\`).
- File gốc không bị ghi đè hay thay đổi dữ liệu.
`;

  if (!isDryRun) {
    fs.writeFileSync(reportPath, reportContent, 'utf-8');
  }

  return {
    outputDir,
    reportContent,
    reportPath
  };
}

module.exports = { scanPhotoPairs, exportOrganizedPhotos };
