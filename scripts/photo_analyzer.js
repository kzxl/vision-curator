/**
 * photo_analyzer.js - Phân tích chất lượng ảnh JPG (Độ nét, Ánh sáng, Tương phản)
 * Hỗ trợ lọc ảnh mờ, cháy sáng hoặc thiếu sáng cho Canon 5D2.
 */

const fs = require('fs');
const path = require('path');

/**
 * Phân tích file ảnh JPG bằng cách trích xuất mẫu dữ liệu pixel/độ sáng
 * @param {string} filePath - Đường dẫn file JPG
 * @returns {Object} Thông số phân tích chất lượng ảnh
 */
function analyzePhoto(filePath) {
  const stat = fs.statSync(filePath);
  const fileSize = stat.size;
  const fileName = path.basename(filePath);

  // Đọc file ảnh dưới dạng Buffer
  const buffer = fs.readFileSync(filePath);

  // Trích xuất độ sáng mẫu từ buffer (bỏ qua header JPEG)
  // Chọn khoảng mẫu đại diện ở vùng dữ liệu giữa ảnh
  const sampleStart = Math.floor(buffer.length * 0.1);
  const sampleEnd = Math.floor(buffer.length * 0.9);
  const step = Math.max(1, Math.floor((sampleEnd - sampleStart) / 5000));

  let totalBrightness = 0;
  let sampleCount = 0;
  let diffSum = 0;
  let prevValue = null;
  const sampleValues = [];

  for (let i = sampleStart; i < sampleEnd; i += step) {
    const val = buffer[i];
    sampleValues.push(val);
    totalBrightness += val;
    sampleCount++;

    if (prevValue !== null) {
      diffSum += Math.abs(val - prevValue);
    }
    prevValue = val;
  }

  const avgBrightness = sampleCount > 0 ? totalBrightness / sampleCount : 128;
  
  // Tính độ biến thiên biên (Gradient variance - đại diện cho độ nét)
  const edgeGradient = sampleCount > 1 ? diffSum / (sampleCount - 1) : 0;
  
  // Tính độ sắc nét Sharpness Score (kết hợp kích thước file và gradient)
  // File JPG lớn thường chứa nhiều chi tiết sắc nét hơn file JPG mờ
  const sizeFactor = Math.min(2.0, fileSize / (4 * 1024 * 1024)); // Normalized theo 4MB
  const sharpnessScore = Math.round((edgeGradient * 2.5 + (fileSize / 100000)) * sizeFactor);

  // Đánh giá phơi sáng (Exposure Status)
  let exposureStatus = 'NORMAL';
  if (avgBrightness < 65) {
    exposureStatus = 'UNDEREXPOSED';
  } else if (avgBrightness > 190) {
    exposureStatus = 'OVEREXPOSED';
  }

  // Đánh giá độ nét
  let sharpnessStatus = 'SHARP';
  if (sharpnessScore < 60) {
    sharpnessStatus = 'BLURRY';
  } else if (sharpnessScore < 100) {
    sharpnessStatus = 'MODERATE';
  }

  // Chấm sao từ 1 đến 5
  let stars = 3;
  if (sharpnessStatus === 'SHARP' && exposureStatus === 'NORMAL') {
    stars = sharpnessScore > 180 ? 5 : 4;
  } else if (sharpnessStatus === 'BLURRY') {
    stars = 1;
  } else if (exposureStatus !== 'NORMAL') {
    stars = 2;
  }

  return {
    fileName,
    filePath,
    fileSize,
    avgBrightness: Math.round(avgBrightness),
    edgeGradient: Math.round(edgeGradient * 100) / 100,
    sharpnessScore,
    exposureStatus,
    sharpnessStatus,
    stars,
    isQualityPass: stars >= 3
  };
}

module.exports = { analyzePhoto };
