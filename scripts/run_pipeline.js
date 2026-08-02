/**
 * run_pipeline.js - CLI Runner chọn ảnh đẹp, phân tích Bố Cục và xuất vào ImageSelected
 * 
 * Cú pháp:
 *   node scripts/run_pipeline.js --dir <Thư_mục_ảnh_gốc> [--out <Thư_mục_xuất>] [--dry-run]
 */

const path = require('path');
const fs = require('fs');
const { analyzePhoto } = require('./photo_analyzer');
const { deduplicatePhotos } = require('./photo_deduplicator');
const { scanPhotoPairs, exportOrganizedPhotos } = require('./photo_exporter');

const args = process.argv.slice(2);
function getArgValue(flag) {
  const index = args.indexOf(flag);
  return index !== -1 && index + 1 < args.length ? args[index + 1] : null;
}

const inputDir = getArgValue('--dir') || 'd:\\Canon 5D2\\2026_08_02';
const isDryRun = args.includes('--dry-run');
const customOut = getArgValue('--out');

const absoluteInputDir = path.resolve(inputDir);
const outputDir = customOut ? path.resolve(customOut) : path.join('d:\\Canon 5D2', 'ImageSelected');

console.log(`\n📷 PHÂN TÍCH BỐ CỤC & LỌC ÁNH ĐẸP VÀO THƯ MỤC: "ImageSelected"`);
console.log(`📁 Thư mục ảnh nguồn: "${absoluteInputDir}"`);
console.log(`📁 Thư mục xuất dữ liệu: "${outputDir}"`);
console.log(`⚡ Chế độ: ${isDryRun ? 'MÔ PHỎNG (Dry-Run)' : 'THỰC THI THỰC TẾ (Copy & Analyze)'}\n`);

// Bước 1: Quét cặp ảnh
console.log(`[Bước 1/4] 🔍 Quét các cặp ảnh RAW (.CR2) và preview (.JPG)...`);
const pairs = scanPhotoPairs(absoluteInputDir);
console.log(`  => Đã tìm thấy ${pairs.length} bộ ảnh.`);

if (pairs.length === 0) {
  console.log(`❌ Không tìm thấy file ảnh nào trong thư mục!`);
  process.exit(0);
}

// Bước 2: Phân tích độ nét & Bố cục
console.log(`\n[Bước 2/4] 📐 Đang phân tích kỹ thuật: Độ nét, Phơi sáng & Bố cục...`);
const analyzedPhotos = pairs.map((pair, idx) => {
  const analysis = analyzePhoto(pair.jpgPath);
  if ((idx + 1) % 10 === 0 || idx + 1 === pairs.length) {
    console.log(`  - Đã phân tích độ nét & bố cục ${idx + 1}/${pairs.length} ảnh...`);
  }
  return {
    ...analysis,
    pair
  };
});

// Bước 3: Gom nhóm trùng lặp & Chọn ảnh đẹp nhất
console.log(`\n[Bước 3/4] 🔄 Đang tính dHash & loại bỏ ảnh trùng lặp...`);
const dedupResults = deduplicatePhotos(analyzedPhotos, 10);
console.log(`  => Số lượng ảnh Best Shot được chọn: ${dedupResults.bestShots.length}`);
console.log(`  => Số ảnh trùng lặp loại bỏ: ${dedupResults.duplicates.length}`);

// Bước 4: Sao chép ảnh chọn vào ImageSelected & xuất báo cáo bố cục
console.log(`\n[Bước 4/4] 📁 Đang sao chép ảnh đẹp sang thư mục ImageSelected & tạo báo cáo...`);
const exportResults = exportOrganizedPhotos(outputDir, {
  totalCount: pairs.length,
  clusters: dedupResults.clusters,
  duplicates: dedupResults.duplicates,
  bestShots: dedupResults.bestShots
}, isDryRun);

console.log(`\n===========================================================================`);
console.log(`✅ HOÀN THÀNH LỌC ÁNH & PHÂN TÍCH BỐ CỤC VÀO THƯ MỤC IMAGESELECTED!`);
console.log(`===========================================================================`);
console.log(`📊 TỔNG KẾT:`);
console.log(`   - Tổng số bộ ảnh nguồn: ${pairs.length}`);
console.log(`   - Số ảnh được chọn vào ImageSelected: ${exportResults.selectedPhotos.length}`);
console.log(`   - Thư mục lưu trữ: ${exportResults.outputDir}`);
console.log(`---------------------------------------------------------------------------`);
if (isDryRun) {
  console.log(`💡 Bạn đang ở chế độ MÔ PHỎNG. Hãy chạy không có tham số --dry-run để thực hiện copy file.`);
} else {
  console.log(`📄 Báo cáo phân tích bố cục đã tạo tại: ${exportResults.reportPath}`);
}
console.log(`===========================================================================\n`);
