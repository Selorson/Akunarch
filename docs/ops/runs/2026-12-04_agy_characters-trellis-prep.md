# Nhật ký phiên: Chuẩn bị & Duyệt chốt 13 mẫu Nhân vật & Hỏa Long cho `TRELLIS.2` (2026-12-04, Antigravity)

## 1. Mục tiêu
Chuẩn bị trọn bộ 13 ảnh đầu vào `TRELLIS.2` (`C01–C13`: 12 nhân vật + `Hỏa Long`) theo đặc tả tại `E:\Akunarch\docs\redo\characters_trellis_2026-12-04.md` và tinh chỉnh trực tiếp theo các vòng phản hồi của tác giả tới khi chốt `100%`.

## 2. Kết quả & Đường dẫn bàn giao
- **Thư mục 13 ảnh chuẩn hóa đầu vào `TRELLIS.2` (`1024×1024` RGB PNG):** `E:\Akunarch\scratch\characters_trellis\trellis_in\c01..c13_*_trellis.png`
- **Bảng tổng duyệt lưới `5×3` (Tác giả đã chốt `ok`):** `E:\Akunarch\docs\redo\characters_trellis_2026-12-04_sheet.png`
- **Thư mục lưu bản kết xuất 3D CGI gốc độ phân giải cao:** `E:\Akunarch\scratch\characters_trellis\gen_raw\` (bao gồm cả `c01_pha_v1_first.png` giữ nguyên bản Pha đầu tiên)
- **Script chuẩn hóa & đo kiểm tự động:** `E:\Akunarch\scratch\characters_trellis\prepare_trellis_13.py`

## 3. Các tinh chỉnh đã chốt theo góp ý tác giả
1. **C01 — Hokabe Pha (`c01_pha_trellis.png`):** Chuyển sang dáng đứng khoanh tay nhìn trực diện theo `cgp_97c7b733` + gương mặt thanh tú điềm tĩnh của `head.png` (không cười, không nhíu mày dữ), ghép chất liệu vải lanh sắc nét & ly xếp hakama rõ nét từ bản Pha `v1`.
2. **C02 — Tenka (`c02_tenka_trellis.png`):** Cân màu về đúng bảng màu gốc `#241E17 / #1C1A19` (da thuộc đen than / nâu mun lạnh) và đổi thuật toán nâng sáng vùng tối (`luminance < 85`, đáy `>= 44`) sang nâng sáng trung tính (`chroma_scale = 0.84`) để không bị ám đỏ nâu.
3. **C06 — Dona Heracles (`c06_dona_heracles_trellis.png`):** Đổi từ búa gài hông sang dáng đứng chống hông phải, tay trái buông xách búa tạ thợ rèn chếch trước-dưới đầy sức nặng (cán gỗ thẳng tắp vuông góc `90°` với đầu búa sắt có mộng gỗ).
4. **C09 — Olivia Fiora (`c09_fiora_trellis.png`):** Chuyển trực tiếp `fiora\hero.png` lên khối 3D anime mịn, giữ gương mặt bầu tròn trẻ trung, mắt tím hội tụ nhìn thẳng sắc sảo, bỏ dây cung mảnh lơ lửng.
5. **C10 — Yukino Hinata (`c10_hinata_trellis.png`):** Đổi sang tấm `hinata\45r.png` dáng giơ kunai thủ thế trước ngực theo lựa chọn của tác giả.
6. **Các mẫu còn lại (`C03, C04, C05, C07, C08, C11, C12, C13`):** Đã bỏ quả cầu sáng lơ lửng trên tay Unikey (`C05`), nối liền trọn mút chóp cánh phải của Hỏa Long (`C13`), toàn bộ 13 file đạt chuẩn cứng `1024×1024` RGB PNG, viền ngoài `140 px = (255, 255, 255)`, lề trục dài `15.04%` (`154 px`), `minLum = 45.1–45.9 >= 44.0`.

## 4. Bước tiếp theo (Chờ tác giả gởi link Cloud GPU)
- Dùng `comfy_cloud_config` gắn link `https://<slug>.trycloudflare.com#<token>` do tác giả tìm máy trên Colab gửi sang.
- Xếp hàng 13 job `TRELLIS.2` (`target: "remote"`, `316.value=false`) từ `E:\Akunarch\scratch\characters_trellis\trellis_in\c01..c13_*_trellis.png`, chờ đúc xong, chạy probe hộp bao và chụp bảng nghiệm thu 4 góc trình tác giả duyệt.

---

## 5. Kết quả đúc 3D trên Trạm Mây Colab & Nghiệm thu 4 góc (`18:09 – 18:44`)
- **Hàng đợi Remote:** Job `#507 – #519` (`trellis_c01_pha` → `trellis_c13_dragon`, nhánh Pixal3D `316.value=false`, `budget_cu = 10.0`, `auto_shutdown = true`).
- **Thời gian & Chi phí thực tế:** Hoàn tất trọn bộ **`13 / 13` mô hình `.glb`** (`0` lỗi) trong `26,2 phút` (`1576s`), tự động sao lưu Google Drive Outbox và ngắt máy ảo Colab ngay lập tức (`985,50 → 983,68 CU` = **`1,82 CU`** cho cả 13 mẫu).
- **Thư mục `.glb` gốc (~700k tam giác, PBR 4K):** `E:\Akunarch\scratch\characters_trellis\glb_out\`
- **Bảng nghiệm thu 3D 4 góc (`Front / Side / Back / Iso`):** `E:\Akunarch\docs\redo\characters_trellis_2026-12-04_3d_sheet.png` (chi tiết số đo JSON tại `E:\Akunarch\scratch\characters_trellis\probe_results_13.json`).
- **Đánh giá hình học (`13/13` đạt khối 3D thật, `0` tấm phù điêu dẹt):** Tỉ lệ `dày/rộng (thin)` đạt từ **`0.56` đến `0.99`** trên cả 13 mẫu. Ghi chú nhỏ khi nhập vào cảnh sau này: mặt khuất sau đuôi của `C08 Tom` hơi sáng màu nền trắng (bệnh chung `KINH_NGHIEM.md` §14, chỉ cần nhân màu xanh chàm nhẹ vùng đuôi khi giảm lưới/xoay bù trục camera).
