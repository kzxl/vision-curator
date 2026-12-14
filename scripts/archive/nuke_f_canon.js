/**
 * nuke_f_canon.js - Tự động đổi chmod 666 và xóa sạch 100% thư mục F:\Canon 5D2
 */

const fs = require('fs');
const path = require('path');

const targetDir = 'F:\\Canon 5D2';

function removeRecursive(dirPath) {
  if (!fs.existsSync(dirPath)) return;

  const entries = fs.readdirSync(dirPath, { withFileTypes: true });

  for (const entry of entries) {
    const fullPath = path.join(dirPath, entry.name);
    try {
      fs.chmodSync(fullPath, 0o666);
    } catch (e) {}

    if (entry.isDirectory()) {
      removeRecursive(fullPath);
    } else {
      try {
        fs.unlinkSync(fullPath);
      } catch (err) {
        console.error(`⚠️ Lỗi xóa file: ${fullPath} (${err.message})`);
      }
    }
  }

  try {
    fs.chmodSync(dirPath, 0o666);
    fs.rmdirSync(dirPath);
  } catch (e) {}
}

console.log(`🧹 Đang xóa triệt để thư mục "${targetDir}"...`);
removeRecursive(targetDir);

if (!fs.existsSync(targetDir)) {
  console.log(`✅ THÀNH CÔNG: Thư mục "${targetDir}" đã được xóa hoàn toàn khỏi ổ F:!`);
} else {
  console.log(`⚠️ Thư mục "${targetDir}" vẫn còn một số file hệ thống đang bị khóa.`);
}
