# EduQuiz - Ôn Thi Pháp Chế Dược (BY KIETTRAN-D4A)

Ứng dụng web luyện thi trắc nghiệm chuyên sâu môn **Pháp Chế Dược** (single-file React 18 + Tailwind CSS + Babel + Supabase Cloud Sync), được nhân bản chuẩn hóa từ hệ thống EduQuiz Dược Lâm Sàng.

## Dữ liệu Ngân hàng Câu hỏi & Chuyên môn
- **Tổng số câu hỏi:** 392 câu hỏi chuẩn hóa từ 2 bộ tài liệu PDF gốc (`pcd_data_payload.json`)
- **Phân bổ chương:** 11 chương (Chương 1 và Chương 3 đến Chương 12; tổng `examQuota = 50` câu cho đề chuẩn 60 phút)
- **Đa dạng 5 dạng câu hỏi trong ngân hàng PCD:**
  - `mcq`: 251 câu trắc nghiệm 4 lựa chọn
  - `true_false_study`: 61 câu Đúng/Sai nhiều nhận định
  - `fill_blank`: 49 câu điền khuyết (chuẩn hóa dấu thanh tiếng Việt kiểu cũ/mới và bảng tương đương từ/số)
  - `matching`: 20 câu ghép cặp
  - `ordering`: 11 câu sắp xếp thứ tự
  - *(Kiến trúc hỗ trợ đầy đủ 6 dạng bao gồm `study` khi mở rộng)*

## Tính năng chính
- **3 chế độ độc lập:** Luyện tập, Thi thử (`standard50` 60 phút theo tỷ lệ 11 chương, `fullAll` 392 câu, `chapter` theo chương), và Ôn tập ngắt quãng 3 Hộp Leitner.
- **Công cụ tra cứu Pháp Chế Dược (Phím `W`):**
  - Tab **Tra cứu 12 Văn bản Pháp luật** (`105/2016/QH13`, `54/2017/NĐ-CP`, `32/2018/TT-BYT`, `01/2018/TT-BYT`, `19/2018/TT-BYT`, `52/2017/TT-BYT`, `07/2017/TT-BYT`, `06/2017/TT-BYT`, `20/2017/TT-BYT`, `13/2018/TT-BYT`, `11/2018/TT-BYT`, `02/2018/TT-BYT`) có tìm kiếm, lọc theo chương và lọc nhanh câu hỏi liên quan.
  - Tab **Máy tính Thặng số Bán lẻ (Điều 136 NĐ 54/2017/NĐ-CP)**: nhập giá mua vào trên đơn vị đóng gói nhỏ nhất (hỗ trợ số lượng và tùy chọn quy đổi VAT) để tính ngay bậc thặng số tối đa (`15% • 10% • 7% • 5% • 2%`), tiền thặng số tối đa và giá bán lẻ tối đa, kèm bảng quy đổi đơn vị đóng gói nhỏ nhất.
- **Sổ tay Pháp Chế & Bẫy thi (Phím `H`):** 11 thẻ tóm tắt trọng tâm cho Chương 1 và Chương 3–12 + mục ghi mẹo nhớ cá nhân.
- **Ghi chú vô hạn (`InfiniteInkEngine` + `StylusSketchPad`):** Ghi chú văn bản (mở rộng inline), dán/tải ảnh nén, và giấy viết tay vô hạn hỗ trợ Apple Pencil trên iPad Safari (`IndexedDB: EduQuizPCDNotesDB`).
- **Hẹn giờ kép xếp dọc (Phím `T`), Ma trận câu hỏi (Phím `M`, có `#reset-chapter-btn`), Gamification 5 cấp bậc (`Sinh Viên Luật Dược` → `Thủ Khoa Pháp Chế Dược`), & Cloud Sync cô lập theo khóa `pcd:<user_uuid>`.**

## Tái tạo & Triển khai
Chạy script tạo file `index.html` từ template chuẩn:

```powershell
python PCD/build_pcd_web.py
```

Triển khai tĩnh lên Vercel (thư mục `PCD/` chứa `index.html` tự chạy không cần build step):

```powershell
npx.cmd vercel deploy --cwd PCD --prod --yes
```
