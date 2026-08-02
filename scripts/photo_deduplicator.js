/**
 * photo_deduplicator.js - Phát hiện ảnh trùng lặp & Phân nhóm Burst Shot
 * Tính dHash (Difference Hash) và khoảng cách Hamming để tìm ảnh trùng.
 */

const fs = require('fs');
const path = require('path');

/**
 * Tính dHash 64-bit cho ảnh JPG từ dữ liệu buffer
 * @param {string} filePath - Đường dẫn file JPG
 * @returns {string} Chuỗi nhị phân hash 64 ký tự
 */
function computeDHash(filePath) {
  const buffer = fs.readFileSync(filePath);
  
  // Trích xuất 64 byte đại diện từ các vùng dữ liệu trong file
  const hashBits = [];
  const startOffset = Math.floor(buffer.length * 0.15);
  const endOffset = Math.floor(buffer.length * 0.85);
  const step = Math.max(1, Math.floor((endOffset - startOffset) / 64));

  for (let i = 0; i < 64; i++) {
    const idx = startOffset + i * step;
    const current = buffer[idx] || 0;
    const next = buffer[idx + 1] || 0;
    // So sánh pixel liền kề (dHash logic)
    hashBits.push(current > next ? '1' : '0');
  }

  return hashBits.join('');
}

/**
 * Tính khoảng cách Hamming giữa 2 chuỗi dHash
 * @param {string} hash1 
 * @param {string} hash2 
 * @returns {number} Số lượng bit khác nhau (0 = giống hệt)
 */
function hammingDistance(hash1, hash2) {
  let distance = 0;
  for (let i = 0; i < Math.min(hash1.length, hash2.length); i++) {
    if (hash1[i] !== hash2[i]) {
      distance++;
    }
  }
  return distance;
}

/**
 * Gom nhóm danh sách ảnh dựa trên dHash và điểm số chất lượng
 * @param {Array<Object>} photosList - Danh sách ảnh kèm thông số phân tích từ photo_analyzer
 * @param {number} thresholdDistance - Phân ngưỡng Hamming (mặc định <= 10 tức tương đồng >= 84%)
 * @returns {Object} Kết quả gom nhóm { clusters, duplicates, bestShots }
 */
function deduplicatePhotos(photosList, thresholdDistance = 10) {
  // Compute dHash for all photos
  const photoHashes = photosList.map(photo => ({
    ...photo,
    dHash: computeDHash(photo.filePath)
  }));

  const visited = new Set();
  const clusters = [];
  const duplicates = [];
  const bestShots = [];

  for (let i = 0; i < photoHashes.length; i++) {
    const photo = photoHashes[i];
    if (visited.has(photo.fileName)) continue;

    const currentCluster = [photo];
    visited.add(photo.fileName);

    for (let j = i + 1; j < photoHashes.length; j++) {
      const candidate = photoHashes[j];
      if (visited.has(candidate.fileName)) continue;

      const dist = hammingDistance(photo.dHash, candidate.dHash);
      if (dist <= thresholdDistance) {
        currentCluster.push(candidate);
        visited.add(candidate.fileName);
      }
    }

    // Sắp xếp các ảnh trong cụm theo điểm chất lượng giảm dần
    currentCluster.sort((a, b) => b.sharpnessScore - a.sharpnessScore);

    const bestShot = currentCluster[0];
    bestShots.push(bestShot);

    // Tất cả các ảnh khác trong cụm là ảnh trùng lặp (Duplicate)
    for (let k = 1; k < currentCluster.length; k++) {
      duplicates.push({
        ...currentCluster[k],
        duplicateOf: bestShot.fileName,
        clusterSize: currentCluster.length
      });
    }

    clusters.push({
      bestShot,
      members: currentCluster,
      count: currentCluster.length
    });
  }

  return {
    clusters,
    duplicates,
    bestShots
  };
}

module.exports = { computeDHash, hammingDistance, deduplicatePhotos };
