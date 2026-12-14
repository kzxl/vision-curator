/**
 * final_f_purge.js - Di chuyển file còn thiếu và xóa vô điều kiện 100% tất cả file trên F:\Canon 5D2
 */

const fs = require('fs');
const path = require('path');

const srcRootDir = 'F:\\Canon 5D2';
const destRootDir = 'd:\\Canon 5D2';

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

if (!fs.existsSync(srcRootDir)) {
  console.log(`✅ Thư mục "${srcRootDir}" không còn tồn tại trên ổ F:!`);
  process.exit(0);
}

const files = getAllFiles(srcRootDir);
console.log(`🔍 Tìm thấy ${files.length} tập tin trên ổ F:`);

let movedCount = 0;
let deletedCount = 0;

for (const filePath of files) {
  const relativePath = path.relative(srcRootDir, filePath);
  const destPath = path.join(destRootDir, relativePath);

  // Nếu chưa có ở D:, copy sang D:
  if (!fs.existsSync(destPath)) {
    fs.mkdirSync(path.dirname(destPath), { recursive: true });
    try {
      fs.copyFileSync(filePath, destPath);
      movedCount++;
    } catch (e) {}
  }

  // Xóa file khỏi F:
  try {
    fs.chmodSync(filePath, 0o666);
  } catch (e) {}
  try {
    fs.unlinkSync(filePath);
    deletedCount++;
  } catch (err) {
    console.error(`⚠️ Không thể xóa: ${filePath}`);
  }
}

// Xóa các thư mục rỗng
function removeDirs(dirPath) {
  if (!fs.existsSync(dirPath)) return;
  let subFiles = fs.readdirSync(dirPath);
  for (const f of subFiles) {
    const p = path.join(dirPath, f);
    try {
      if (fs.statSync(p).isDirectory()) {
        removeDirs(p);
      }
    } catch (e) {}
  }
  try {
    fs.chmodSync(dirPath, 0o666);
    fs.rmdirSync(dirPath);
  } catch (e) {}
}

removeDirs(srcRootDir);

if (!fs.existsSync(srcRootDir)) {
  console.log(`\n===========================================================================`);
  console.log(`🎉 HOÀN THÀNH XÓA SẠCH HOÀN TOÀN F:\\Canon 5D2!`);
  console.log(`🚚 Đã hợp nhất ${movedCount} file còn sót về d:\\Canon 5D2.`);
  console.log(`🗑️ Đã xóa ${deletedCount} file và giải phóng sạch ổ F:!`);
  console.log(`===========================================================================\n`);
} else {
  console.log(`⚠️ Thư mục F:\\Canon 5D2 vẫn còn một số file.`);
}
