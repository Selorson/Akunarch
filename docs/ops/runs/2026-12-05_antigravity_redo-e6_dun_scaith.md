# Nhật ký phiên: Tinh chỉnh cục bộ Bản thật E6 `singularity-dun-scaith` (`v5` → `v8b` — Đã duyệt chốt & dọn sạch, 2026-12-05)

## 1. Phạm vi & Kỷ luật Bảo toàn
- Lệnh thực thi: `/lam-lai-cong-trinh e6_dun_scaith` (Chế độ A — Tinh chỉnh cục bộ).
- Giữ nguyên 100% kiến trúc Lâu đài Gothic, sân lễ đài + giáo đỏ + cầu xanh + 5 chậu lửa + 3 cờ, cầu vòm đá + cổng treo, nhà cổng 2 tháp đảo trái, tuyến thang zíc-zắc, thuyền Viking, mặt biển và trọn bộ `singularity_dun_scaith_parts.py` của Bản cơ khí.

## 2. Hai hạng mục phẫu thuật khớp `concept_house_e6_dun_scaith_real_hero.jpg`
1. **Địa hình vách đá tự nhiên + thớ đá bazan đa giác gãy bậc + khối đá đen mũi dốc phải + đá bể sát mép sóng:**
   - Thay lưới lục giác đều `HEX_R = 0,9 m` bằng phân vùng Voronoi đa thang (`4..8` cạnh, `radius_cv = 0,309`, `1.875` thớ đá trên 2 đảo & mỏm cụt), `0` cột bằng đầu (`flat_top_columns = 0`), mặt đỉnh chẻ vát nghiêng địa chất `11°–28°` và `839` thớ sứt bậc 2 tầng / nứt ngang thân; lõi vách đặc `DS_cliff_core_{left,right}` lùi sâu `2,35 m` giữ kín khe tối mà lộ trọn thớ bazan.
   - Đúc `23` khối đá đen gãy góc đa diện phẳng lớn (`Wulff polyhedron`, `max_span = 7,68 m`, `DS_black_crags_right`) ở mũi chân dốc phải ngay dưới tường thang đoạn A (`stair_clear = true`), `8` mảng vách đá đen ốp chân đảo trái, cùng `209` mảnh đá bể gãy góc đa diện sát mép sóng + `19` khối đá gãy sập (`DS_rubble`).
2. **Đảo trái: gờ đất đá vàng nâu phong hóa + cỏ hoang Bắc Âu loang lổ + vạt hoa thạch nam tím trầm:**
   - Bỏ mặt phẳng `LGRASS`; đúc mỏm đồi `2-manifold` nhấp nhô (`0,819 m` nội khu, sụt `2,188 m` ra mép vực) có `1.099` mặt gờ đất đá vàng nâu phong hóa chuyển mượt xuống vách bazan.
   - Phủ `5` vùng vật liệu PBR loang lổ (`xanh rêu trầm`, `vàng úa`, `giao thoa rêu–cỏ–đá`, `gờ vàng nâu`, `đất mùn lối mòn`) kết hợp `1.395` bụi cỏ hoang 3D nghiêng gió (`DS_wild_grass`) và `360` bụi hoa thạch nam tím trầm 3D (`DS_heather`, `heather_floating = 0`) theo đúng 3 dải tự nhiên trên ảnh gốc.

## 3. Kiểm định & Nghiệm thu `akunarch.exe`
- Đóng gói chính thức qua `GpuJobQueue`: `job #1148` (bản `v8b`, dựng mới **Hai Trụ Cầu Đá Kênh Biển cách nhau `7,00 m` trên mặt nước + Tháp Giàn Gỗ Sồi 4 Trụ Giằng Chữ X Lợp Mái Đá Phiến Chữ A + Cặp Cần Vọt Đối Trọng Đá Đai Sắt + Sàn Cầu Gỗ Giàn Đỡ Dưới Gầm & Tời Xích 3D** đúng vị trí anh khoanh đỏ) → `E:\Akunarch\projects\singularity-dun-scaith\clockwork\singularity-dun-scaith.glb` (`214.718` tam giác, `18,23 MB` JPEG+Draco).
- Bộ test tự động: Bản thật `13/13` OK (`no_braziers_or_indigo_orb == True`, `drawbridge_qa` 4/4) · Đặc tả Cơ khí `6/6` OK · `.glb` Cơ khí `6/6` OK · `20/20` khối `non_manifold_edges = 0`.
- Ảnh `QA4_final` trên `akunarch.exe` (đã reload xả cache WebGL, thu ngăn kéo `.glb`, tắt `⊞ Thước`): `6ec0bcfc7cc59d28`, `94689266e2ad3126`, `bb2039ec3ce5d7f6`, `6f6d79b3d97d20c9`.
- Chốt duyệt & Dọn dẹp: anh nhắn `ok` duyệt chốt bản `v8b` → đã xóa cứng **`155` tệp nháp, bản sao trùng SHA-256 & ảnh cũ**, giải phóng **`302,53 MB` (`0,295 GB`)** vật lý, hậu kiểm lại `13/13` test Bản thật + `6/6` + `6/6` test Cơ khí xanh 100%; chưa chạy `KTX2`, chưa đẩy `Selorson`, chưa `git commit`.
