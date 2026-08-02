/**
 * ai_stage2_curator.js - Thực thi Giai đoạn 2 (AI Vision Selection -> AISelect)
 */

const fs = require('fs');
const path = require('path');

function processAISelection(folderName, aiSelections) {
  const rootDir = 'd:\\Canon 5D2';
  const sourceFolder = path.join(rootDir, folderName);
  const aiSelectDir = path.join(rootDir, 'AISelect', folderName);
  const rawDir = path.join(aiSelectDir, 'RAW');
  const jpgDir = path.join(aiSelectDir, 'JPG');

  fs.mkdirSync(rawDir, { recursive: true });
  fs.mkdirSync(jpgDir, { recursive: true });

  for (const item of aiSelections) {
    const baseName = item.baseName;
    const jpgSrc = path.join(sourceFolder, `${baseName}.JPG`);
    const cr2Src = path.join(sourceFolder, `${baseName}.CR2`);

    if (fs.existsSync(jpgSrc)) {
      fs.copyFileSync(jpgSrc, path.join(jpgDir, `${baseName}.JPG`));
    }
    if (fs.existsSync(cr2Src)) {
      fs.copyFileSync(cr2Src, path.join(rawDir, `${baseName}.CR2`));
    }
  }

  const reportPath = path.join(aiSelectDir, 'AI_Selection_Notes.md');
  const notesContent = `# Báo Cáo Phân Tích & Ghi Chú Tuyển Chọn Nghệ Thuật (AISelect Stage 2)

**Thư mục ảnh chụp**: \`${folderName}\`
**Ngày AI phân tích trực tiếp**: ${new Date().toLocaleString('vi-VN')}
**Tổng số ảnh tác phẩm được chọn**: ${aiSelections.length} bức ảnh

---

## 🎨 Ghi Chú Phân Tích Trực Quan Chi Tiết Từ AI (Visual Art Critique)

${aiSelections.map((item, idx) => `
### 📸 ${idx + 1}. \`${item.baseName}\` - ${item.title}
- **Thể loại**: ${item.category}
- **Đánh giá Bố cục**: ${item.composition}
- **Ánh sáng & Màu sắc**: ${item.lighting}
- **Lý do chọn**: ${item.reason}
- **Cặp file lưu trữ**: \`${item.baseName}.CR2\` + \`${item.baseName}.JPG\`
`).join('\n')}

---
*Báo cáo được khởi tạo tự động bởi Antigravity AI Vision Agent (Giai đoạn 2)*
`;

  fs.writeFileSync(reportPath, notesContent, 'utf-8');

  return {
    aiSelectDir,
    reportPath,
    count: aiSelections.length
  };
}

module.exports = { processAISelection };

// Khởi chạy mẫu cho thư mục 2026_08_02
if (require.main === module) {
  const sampleSelections = [
    {
      baseName: 'IMG_9456',
      title: 'Chân dung em bé ngây thơ trong nôi',
      category: 'Chân dung đời thường (Lifestyle Baby Portrait)',
      composition: 'Bố cục chéo (Diagonal Framing), đường dẫn mắt từ quai ghế rung sang ánh mắt em bé.',
      lighting: 'Ánh sáng cửa sổ đổ nghiêng (Rembrandt/Side light) tạo chiều sâu 3D trên khuôn mặt, hậu cảnh mờ nhòe (bokeh dark).',
      reason: 'Bắt trọn khoảnh khắc thần thái ngây thơ tuyệt vời, đôi mắt trong trẻo và giọt sữa trên môi.'
    },
    {
      baseName: 'IMG_9460',
      title: 'Đóa hồng đỏ thắm nổi bật',
      category: 'Nhiếp ảnh Thiên nhiên & Hoa lá',
      composition: 'Bố cục 1/3 (Rule of Thirds) kết hợp đường dẫn sọc lá dừa hậu cảnh.',
      lighting: 'Ánh nắng tự nhiên làm rực sắc đỏ, tương phản mạnh mẽ với màu lá cây.',
      reason: 'Bông hoa đỏ ở vị trí trung tâm sắc nét từng nếp cánh, màu sắc cô đọng.'
    },
    {
      baseName: 'IMG_9465',
      title: 'Cành lan Mokara đỏ vươn nụ',
      category: 'Cận cảnh Hoa lan (Macro Orchid)',
      composition: 'Bố cục dọc hướng vươn (Vertical Leading line).',
      lighting: 'Ánh sáng dịu nhẹ xuyên qua cánh hoa, hậu cảnh mờ mịn (Creamy Bokeh).',
      reason: 'Khung hình gọn gàng hơn tấm 9467, bông hoa chính nở rộ và các nụ hoa tạo nhịp điệu sinh động.'
    },
    {
      baseName: 'IMG_9471',
      title: 'Đóa huệ tây hồng trong đêm',
      category: 'Nhiếp ảnh Tĩnh vật nghệ thuật (Low-key Photography)',
      composition: 'Bố cục khoảng trống (Negative Space) ở 2/3 bên phải, bông hoa vươn từ góc dưới bên trái.',
      lighting: 'Ánh sáng ven (Rim lighting) chiếu xuyên gân hoa mỏng manh trên nền đen thăm thẳm.',
      reason: 'Tác phẩm mang tính nghệ thuật tĩnh lặng, độ tương phản sáng tối xuất sắc.'
    },
    {
      baseName: 'IMG_9498',
      title: 'Tuyệt tác hoa huệ tây nở rộ góc nghiêng',
      category: 'Nhiếp ảnh Hoa lá cận cảnh (Close-up)',
      composition: 'Bố cục 1/3 góc chéo chuẩn mực.',
      lighting: 'Nắng vàng tự nhiên bắt sáng mép cánh hoa, nhụy hoa nét căng.',
      reason: 'Độ nét hoàn hảo ở nhụy hoa và các đường gân hồng, phông nền xanh lá mượt mà.'
    }
  ];

  const res = processAISelection('2026_08_02', sampleSelections);
  console.log(`✅ Đã thực hiện Giai đoạn 2 (AI Vision Curation) cho 2026_08_02!`);
  console.log(`📁 Kết quả tại: ${res.aiSelectDir}`);
  console.log(`📄 Ghi chú nghệ thuật tại: ${res.reportPath}`);
}
