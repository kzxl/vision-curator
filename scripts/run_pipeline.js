/**
 * run_pipeline.js - CLI Runner chính chạy toàn bộ Quy trình Lọc Ảnh, Loại Trùng & Xuất Ảnh
 * 
 * Cú pháp sử dụng:
 *   node scripts/run_pipeline.js --dir <Thư_mục_ảnh_gốc> [--out <Thư_mục_xuất>] [--dry-run]
 */

const path = require('path');
const fs = require('fs');
const { analyzePhoto } = require('./photo_analyzer');
const { deduplicatePhotos } = require('./photo_deduplicator');
const { scanPhotoPairs, exportOrganizedPhotos } = require('./photo_exporter');

// Xử lý tham số dòng lệnh (CLI Arguments)
const args = process.argv.slice(2);
function getArgValue(flag) {
  const index = args.indexOf(flag);
  return index !== -1 && index + 1 < args.length ? args[index + 1] : null;
}

const inputDir = getArgValue('--dir');
const isDryRun = args.includes('--dry-run');

if (!inputDir) {
  console.log(`
===========================================================================
  CANON 5D MARK II - PHOTO CURATION & DEDUPLICATION PIPELINE
===========================================================================
Hướng dẫn sử dụng:
  node scripts/run_pipeline.js --dir <Thư_mục_ảnh> [--out <Thư_mục_xuất>] [--dry-run]

Ví dụ:
  node scripts/run_pipeline.js --dir "d:\\Canon 5D2\\2026_08_02" --dry-run
  node scripts/run_pipeline.js --dir "d:\\Canon 5D2\\2026_08_02" --out "d:\\Canon 5D2\\2026_08_02_Curated"
===========================================================================
`);
  process.exit(1);
}

const absoluteInputDir = path.resolve(inputDir);
const defaultOutputDir = path.join(path.dirname(absoluteInputDir), `${path.basename(absoluteInputDir)}_Curated`);
const outputDir = getArgValue('--out') ? path.resolve(getArgValue('--out')) : defaultOutputDir;

console.log(`\n📷 BẮT ĐẦU XỬ LÝ KHO ẢNH: "${absoluteInputDir}"`);
console.log(`📁 Thư mục xuất dữ liệu: "${outputDir}"`);
console.log(`⚡ Chế độ: ${isDryRun ? 'MÔ PHỎNG (Dry-Run)' : 'THỰC THI (Copy & Organize)'}\n`);

// Bước 1: Quét các cặp ảnh CR2 + JPG
console.log(`[Bước 1/4] 🔍 Đang quét cặp file RAW (.CR2) và preview (.JPG)...`);
const pairs = scanPhotoPairs(absoluteInputDir);
console.log(`  => Tìm thấy tổng cộng ${pairs.length} bộ ảnh.`);

if (pairs.length === 0) {
  console.log(`❌ Không tìm thấy file JPG/CR2 nào hợp lệ trong thư mục!`);
  process.exit(0);
}

// Bước 2: Phân tích kỹ thuật ảnh
console.log(`\n[Bước 2/4] 📊 Đang phân tích độ nét, phơi sáng & điểm chất lượng...`);
const analyzedPhotos = pairs.map((pair, idx) => {
  const analysis = analyzePhoto(pair.jpgPath);
  if ((idx + 1) % 10 === 0 || idx + 1 === pairs.length) {
    console.log(`  - Đã phân tích ${idx + 1}/${pairs.length} ảnh...`);
  }
  return {
    ...analysis,
    pair
  };
});

// Bước 3: Loại trùng lặp & Chọn Best Shot
console.log(`\n[Bước 3/4] 🔄 Đang tính dHash & phát hiện cụm ảnh trùng lặp (Burst shots)...`);
const dedupResults = deduplicatePhotos(analyzedPhotos, 10);
console.log(`  => Số lượng Best Shot giữ lại: ${dedupResults.bestShots.length}`);
console.log(`  => Số lượng ảnh trùng lặp loại bỏ: ${dedupResults.duplicates.length}`);
console.log(`  => Số cụm ảnh giống nhau: ${dedupResults.clusters.filter(c => c.count > 1).length}`);

// Bước 4: Xuất ảnh & Lưu báo cáo
console.log(`\n[Bước 4/4] 📂 Đang tổ chức thư mục xuất và tạo báo cáo...`);
const exportResults = exportOrganizedPhotos(outputDir, {
  totalCount: pairs.length,
  clusters: dedupResults.clusters,
  duplicates: dedupResults.duplicates,
  bestShots: dedupResults.bestShots
}, isDryRun);

console.log(`\n===========================================================================`);
console.log(`✅ HOÀN THÀNH QUY TRÌNH LỌC VÀ XUẤT ẢNH!`);
console.log(`===========================================================================`);
console.log(`📊 TỔNG KẾT:`);
console.log(`   - Tổng bộ ảnh: ${pairs.length}`);
console.log(`   - Top Selected (★5): ${dedupResults.bestShots.filter(p => p.stars === 5).length}`);
console.log(`   - Accepted (★3-4): ${dedupResults.bestShots.filter(p => p.stars >= 3 && p.stars < 5).length}`);
console.log(`   - Duplicates (Trùng): ${dedupResults.duplicates.length}`);
console.log(`   - Low Quality (★1-2): ${dedupResults.bestShots.filter(p => p.stars < 3).length}`);
console.log(`---------------------------------------------------------------------------`);
if (isDryRun) {
  console.log(`💡 Đây là lượt chạy MÔ PHỎNG. Không có file nào bị di chuyển.`);
  console.log(`   Để thực thi thực tế, chạy lại lệnh bỏ tham số --dry-run.`);
} else {
  console.log(`📄 Báo cáo tổng hợp đã lưu tại: ${exportResults.reportPath}`);
}
console.log(`===========================================================================\n`);
