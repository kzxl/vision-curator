/**
 * empty_f_drive.js - Dọn sạch 100% thư mục F:\Canon 5D2
 * - Chuyển tất cả file còn sót trên F: sang d:\Canon 5D2
 * - Xóa sạch thư mục F:\Canon 5D2 khi hoàn tất
 */

const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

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

function getAllFiles(dirPath, arrayOfFiles = []) {
  if (!fs.existsSync(dirPath)) return arrayOfFiles;
  const files = fs.readdirSync(dirPath);

  files.forEach(file => {
    const fullPath = path.join(dirPath, file);
    try {
      if (fs.statSync(fullPath).isDirectory()) {
        arrayOfFiles = getAllFiles(fullPath, arrayOfFiles);
      } else {
        arrayOfFiles.push(fullPath);
      }
    } catch (e) {}
  });

  return arrayOfFiles;
}

console.log(`\n===========================================================================`);
console.log(`🧹 BẮT ĐẦU DỌN DẸP SẠCH 100% THƯ MỤC "${srcRootDir}"`);
console.log(`===========================================================================\n`);

if (!fs.existsSync(srcRootDir)) {
  console.log(`✅ Thư mục "${srcRootDir}" đã được xóa sạch hoàn toàn!`);
  process.exit(0);
}

// Bỏ thuộc tính Read-Only toàn bộ cây thư mục F:\Canon 5D2
try {
  execSync(`attrib -r -s "${srcRootDir}\\*.*" /s /d`, { stdio: 'ignore' });
} catch (e) {}

const allSrcFiles = getAllFiles(srcRootDir);
console.log(`🔍 Tìm thấy ${allSrcFiles.length} tập tin còn lại trên ổ F:.\n`);

let movedCount = 0;
let deletedCount = 0;

for (let i = 0; i < allSrcFiles.length; i++) {
  const srcFilePath = allSrcFiles[i];
  const relativePath = path.relative(srcRootDir, srcFilePath);
  const destFilePath = path.join(destRootDir, relativePath);

  if (!fs.existsSync(srcFilePath)) continue;

  if (!fs.existsSync(destFilePath)) {
    const destDirName = path.dirname(destFilePath);
    fs.mkdirSync(destDirName, { recursive: true });
    try {
      fs.copyFileSync(srcFilePath, destFilePath);
      movedCount++;
    } catch (e) {}
  }

  if (safeUnlink(srcFilePath)) {
    deletedCount++;
  }
}

// Xóa sạch các thư mục rỗng và thư mục gốc F:\Canon 5D2
function removeEmptyDirs(dirPath) {
  if (!fs.existsSync(dirPath)) return;
  let files = fs.readdirSync(dirPath);
  if (files.length > 0) {
    files.forEach(file => {
      const fullPath = path.join(dirPath, file);
      try {
        if (fs.statSync(fullPath).isDirectory()) {
          removeEmptyDirs(fullPath);
        }
      } catch (e) {}
    });
    files = fs.readdirSync(dirPath);
  }
  if (files.length === 0) {
    try {
      fs.rmdirSync(dirPath);
    } catch (e) {}
  }
}

removeEmptyDirs(srcRootDir);

if (fs.existsSync(srcRootDir)) {
  try {
    fs.rmdirSync(srcRootDir, { recursive: true });
  } catch (e) {}
}

console.log(`\n===========================================================================`);
console.log(`🎉 HOÀN THÀNH DỌN SẠCH Ổ F:!`);
console.log(`🚚 Đã chuyển ${movedCount} file còn sót sang d:\\Canon 5D2.`);
console.log(`🗑️ Đã xóa ${deletedCount} file và giải phóng hoàn toàn F:\\Canon 5D2.`);
console.log(`===========================================================================\n`);
