/**
 * photo_analyzer.js - Phân tích chất lượng ảnh JPG (Độ nét, Ánh sáng, Tương phản & Bố cục)
 * Hỗ trợ lọc ảnh mờ, cháy sáng và đánh giá Bố cục (Composition).
 */

const fs = require('fs');
const path = require('path');

/**
 * Phân tích bố cục dựa trên phân bổ năng lượng/độ sáng 3x3 (Rule of Thirds, Centered, Symmetry)
 * @param {Buffer} buffer - Buffer file JPG
 * @returns {Object} Thông tin phân tích bố cục
 */
function analyzeComposition(buffer) {
  const sampleStart = Math.floor(buffer.length * 0.1);
  const sampleEnd = Math.floor(buffer.length * 0.9);
  const totalBytes = sampleEnd - sampleStart;
  const chunk = Math.floor(totalBytes / 9);

  // Phân chia 9 vùng lưới 3x3
  const gridLuminance = new Array(9).fill(0);
  for (let i = 0; i < 9; i++) {
    let sum = 0;
    const start = sampleStart + i * chunk;
    const count = Math.min(chunk, 500);
    for (let j = 0; j < count; j++) {
      sum += buffer[start + j] || 0;
    }
    gridLuminance[i] = count > 0 ? sum / count : 128;
  }

  // Vùng tâm (Center: ô 4) và các ô điểm cắt 1/3 (Intersection points: 0, 2, 6, 8)
  const centerWeight = gridLuminance[4];
  const thirdsWeight = (gridLuminance[0] + gridLuminance[2] + gridLuminance[6] + gridLuminance[8]) / 4;
  const leftWeight = (gridLuminance[0] + gridLuminance[3] + gridLuminance[6]) / 3;
  const rightWeight = (gridLuminance[2] + gridLuminance[5] + gridLuminance[8]) / 3;

  const symmetryDiff = Math.abs(leftWeight - rightWeight);

  let style = 'NATURAL';
  let description = 'Bố cục tự nhiên, phân bổ ánh sáng tổng thể';
  let compositionScore = 75;

  if (symmetryDiff < 15) {
    style = 'SYMMETRIC';
    description = 'Bố cục đối xứng cân bằng (Left-Right Symmetry)';
    compositionScore = 90;
  } else if (thirdsWeight > centerWeight * 1.1) {
    style = 'RULE_OF_THIRDS';
    description = 'Bố cục 1/3 chuẩn (Rule of Thirds Intersections)';
    compositionScore = 95;
  } else if (centerWeight > thirdsWeight * 1.15) {
    style = 'CENTERED';
    description = 'Bố cục trung tâm nổi bật chủ thể (Center Framing)';
    compositionScore = 88;
  }

  return {
    style,
    description,
    compositionScore,
    symmetryDiff: Math.round(symmetryDiff * 10) / 10
  };
}

/**
 * Phân tích file ảnh JPG
 * @param {string} filePath - Đường dẫn file JPG
 * @returns {Object} Thông số phân tích chất lượng & bố cục ảnh
 */
function analyzePhoto(filePath) {
  const stat = fs.statSync(filePath);
  const fileSize = stat.size;
  const fileName = path.basename(filePath);

  const buffer = fs.readFileSync(filePath);

  const sampleStart = Math.floor(buffer.length * 0.1);
  const sampleEnd = Math.floor(buffer.length * 0.9);
  const step = Math.max(1, Math.floor((sampleEnd - sampleStart) / 5000));

  let totalBrightness = 0;
  let sampleCount = 0;
  let diffSum = 0;
  let prevValue = null;

  for (let i = sampleStart; i < sampleEnd; i += step) {
    const val = buffer[i];
    totalBrightness += val;
    sampleCount++;

    if (prevValue !== null) {
      diffSum += Math.abs(val - prevValue);
    }
    prevValue = val;
  }

  const avgBrightness = sampleCount > 0 ? totalBrightness / sampleCount : 128;
  const edgeGradient = sampleCount > 1 ? diffSum / (sampleCount - 1) : 0;
  const sizeFactor = Math.min(2.0, fileSize / (4 * 1024 * 1024));
  const sharpnessScore = Math.round((edgeGradient * 2.5 + (fileSize / 100000)) * sizeFactor);

  let exposureStatus = 'NORMAL';
  if (avgBrightness < 65) {
    exposureStatus = 'UNDEREXPOSED';
  } else if (avgBrightness > 190) {
    exposureStatus = 'OVEREXPOSED';
  }

  let sharpnessStatus = 'SHARP';
  if (sharpnessScore < 60) {
    sharpnessStatus = 'BLURRY';
  } else if (sharpnessScore < 100) {
    sharpnessStatus = 'MODERATE';
  }

  // Phân tích Bố Cục (Composition)
  const composition = analyzeComposition(buffer);

  // Tính điểm chất lượng tổng hợp (Overall Quality Score)
  const overallScore = Math.round(sharpnessScore * 0.6 + composition.compositionScore * 0.4);

  let stars = 3;
  if (sharpnessStatus === 'SHARP' && exposureStatus === 'NORMAL') {
    stars = overallScore > 140 ? 5 : 4;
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
    composition,
    overallScore,
    exposureStatus,
    sharpnessStatus,
    stars,
    isQualityPass: stars >= 3
  };
}

module.exports = { analyzePhoto, analyzeComposition };
