/**
 * force_purge_f.js - Xóa triệt để 100% thư mục F:\Canon 5D2 bằng cách bỏ Read-Only từng file
 */

const fs = require('fs');
const path = require('path');

const targetDir = 'F:\\Canon 5D2';

function purgePath(p) {
  if (!fs.existsSync(p)) return;

  try {
    fs.chmodSync(p, 0o666);
  } catch (e) {}

  const stat = fs.statSync(p);
  if (stat.isDirectory()) {
    const children = fs.readdirSync(p);
    for (const child of children) {
      purgePath(path.join(p, child));
    }
    try {
      fs.chmodSync(p, 0o666);
      fs.rmdirSync(p);
    } catch (e) {}
  } else {
    try {
      fs.chmodSync(p, 0o666);
      fs.unlinkSync(p);
    } catch (err) {
      console.error(`⚠️ Không thể xóa: ${p}`);
    }
  }
}

console.log(`🧹 Bắt đầu duyệt và giải phóng thuộc tính Read-Only trên "${targetDir}"...`);

if (fs.existsSync(targetDir)) {
  purgePath(targetDir);
}

if (!fs.existsSync(targetDir)) {
  console.log(`✅ THÀNH CÔNG: Đã xóa hoàn toàn thư mục "${targetDir}" khỏi ổ F:!`);
} else {
  console.log(`⚠️ Thư mục "${targetDir}" vẫn còn một số file hệ thống.`);
}
