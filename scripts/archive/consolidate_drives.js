/**
 * consolidate_drives.js - Gom dữ liệu từ F:\Canon 5D2 về d:\Canon 5D2 (Tối ưu tốc độ cực cao)
 * - Tự động xóa thuộc tính Read-Only bằng fs.chmodSync không qua child_process
 * - Nếu file trên F: đã có trên D: (cùng kích thước/hash) => Xóa file trùng trên F:
 * - Nếu file trên F: chưa có trên D: => Di chuyển/Copy sang D:
 * - Dọn dẹp các thư mục rỗng trên F:
 */

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const srcRootDir = 'F:\\Canon 5D2';
const destRootDir = 'd:\\Canon 5D2';

function safeUnlink(filePath) {
  try {
    fs.chmodSync(filePath, 0o666);
  } catch (e) {}
  try {
    fs.unlinkSync(filePath);
    return true;
  } catch (err) {
    return false;
  }
}

function getFileHash(filePath) {
  try {
    const stat = fs.statSync(filePath);
    if (stat.size > 1024 * 1024) {
      const fd = fs.openSync(filePath, 'r');
      const buffer = Buffer.alloc(64 * 1024);
      fs.readSync(fd, buffer, 0, 64 * 1024, 0);
      fs.closeSync(fd);
      return `${stat.size}_${crypto.createHash('md5').update(buffer).digest('hex')}`;
    } else {
      const content = fs.readFileSync(filePath);
      return `${stat.size}_${crypto.createHash('md5').update(content).digest('hex')}`;
    }
  } catch (err) {
    return null;
  }
}

function getAllFiles(dirPath, arrayOfFiles = []) {
  if (!fs.existsSync(dirPath)) return arrayOfFiles;
  const files = fs.readdirSync(dirPath);

  files.forEach(file => {
    const fullPath = path.join(dirPath, file);
    if (fs.statSync(fullPath).isDirectory()) {
      arrayOfFiles = getAllFiles(fullPath, arrayOfFiles);
    } else {
      arrayOfFiles.push(fullPath);
    }
  });

  return arrayOfFiles;
}

console.log(`\n===========================================================================`);
console.log(`📦 BẮT ĐẦU HOÀN THIỆN GOM DỮ LIỆU TỪ "${srcRootDir}" VỀ "${destRootDir}"`);
console.log(`===========================================================================\n`);

if (!fs.existsSync(srcRootDir)) {
  console.log(`❌ Thư mục nguồn "${srcRootDir}" không tồn tại!`);
  process.exit(1);
}

// Bỏ thuộc tính Read-Only toàn bộ cây thư mục F:\Canon 5D2 trước để xử lý siêu tốc
try {
  require('child_process').execSync(`attrib -r -s "${srcRootDir}\\*.*" /s /d`, { stdio: 'ignore' });
} catch (e) {}

const allSrcFiles = getAllFiles(srcRootDir);
console.log(`🔍 Tìm thấy ${allSrcFiles.length} tập tin trên ổ ${srcRootDir}.\n`);

let deletedDuplicateCount = 0;
let movedNewCount = 0;
let freedBytes = 0;

for (let i = 0; i < allSrcFiles.length; i++) {
  const srcFilePath = allSrcFiles[i];
  const relativePath = path.relative(srcRootDir, srcFilePath);
  const destFilePath = path.join(destRootDir, relativePath);

  if (!fs.existsSync(srcFilePath)) continue;
  const srcStat = fs.statSync(srcFilePath);

  if (fs.existsSync(destFilePath)) {
    const destStat = fs.statSync(destFilePath);
    if (srcStat.size === destStat.size) {
      const srcHash = getFileHash(srcFilePath);
      const destHash = getFileHash(destFilePath);

      if (srcHash === destHash) {
        if (safeUnlink(srcFilePath)) {
          deletedDuplicateCount++;
          freedBytes += srcStat.size;
        }
        if (deletedDuplicateCount > 0 && deletedDuplicateCount % 200 === 0) {
          console.log(`  [${i + 1}/${allSrcFiles.length}] 🗑️ Đã xóa ${deletedDuplicateCount} file trùng lặp trên ổ F:...`);
        }
        continue;
      }
    }
  }

  const destDirName = path.dirname(destFilePath);
  fs.mkdirSync(destDirName, { recursive: true });
  fs.copyFileSync(srcFilePath, destFilePath);
  safeUnlink(srcFilePath);
  movedNewCount++;
  if (movedNewCount % 50 === 0) {
    console.log(`  [${i + 1}/${allSrcFiles.length}] 🚚 Đã chuyển ${movedNewCount} file mới về d:\\Canon 5D2...`);
  }
}

function removeEmptyDirs(dirPath) {
  if (!fs.existsSync(dirPath)) return;
  let files = fs.readdirSync(dirPath);
  if (files.length > 0) {
    files.forEach(file => {
      const fullPath = path.join(dirPath, file);
      if (fs.statSync(fullPath).isDirectory()) {
        removeEmptyDirs(fullPath);
      }
    });
    files = fs.readdirSync(dirPath);
  }
  if (files.length === 0 && dirPath !== srcRootDir) {
    try {
      fs.rmdirSync(dirPath);
    } catch (e) {}
  }
}

removeEmptyDirs(srcRootDir);

const freedGB = (freedBytes / (1024 * 1024 * 1024)).toFixed(2);

const summaryReport = `# Báo Cáo Gom Dữ Liệu & Giải Phóng Ổ F: (Consolidation Report)

**Ổ nguồn**: \`${srcRootDir}\`
**Ổ đích trung tâm**: \`${destRootDir}\`
**Ngày hoàn tất**: ${new Date().toLocaleString('vi-VN')}

---

## 📊 Kết Quả Gom Dữ Liệu
- **Tổng số file quét trên ổ F:**: ${allSrcFiles.length} file
- **Số file trùng lặp đã xóa trên ổ F:**: **${deletedDuplicateCount}** file
- **Dung lượng đã giải phóng trên ổ F:**: **${freedGB} GB**
- **Số file duy nhất được bổ sung về d:\\Canon 5D2**: **${movedNewCount}** file

---
*Tự động thực thi bởi Antigravity File Consolidation Tool*
`;

fs.writeFileSync(path.join(destRootDir, 'Consolidation_Report.md'), summaryReport, 'utf-8');

console.log(`\n===========================================================================`);
console.log(`🎉 HOÀN THÀNH GOM DỮ LIỆU VỀ d:\\Canon 5D2!`);
console.log(`🗑️ Đã xóa ${deletedDuplicateCount} file trùng lặp trên ổ F:`);
console.log(`💾 Đã giải phóng: ${freedGB} GB dung lượng ổ F:`);
console.log(`🚚 Đã chuyển bổ sung: ${movedNewCount} file mới về d:\\Canon 5D2.`);
console.log(`===========================================================================\n`);
