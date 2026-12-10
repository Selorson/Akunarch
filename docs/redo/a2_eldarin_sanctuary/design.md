# A2 `eldarin-sanctuary-village` — Thiết kế làm lại bản thật (Claude, 2026-11-29)

Ground truth: `E:\Tools-3D\concepts\great_houses_locked_3d\concept_house_a2_eldarin_sanctuary_real_hero.jpg` (1024×1024).
Bản cũ (anh chê): `projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.glb` — núi hình nón trơn, hồ hộp vuông, nhà hộp. Chỉ tham khảo.
Công cụ: `E:\Akunarch\scratch\redo\a2_eldarin_sanctuary\` (`camfit.py`, `proj.py`, `overlay.py`, `compose.py`, `qa4.mjs`) — bộ cũ `_archive\p_all\scratch\e3` đã bị dọn, viết lại.

## 1. Camera khớp concept

| Thông số | Giá trị |
|---|---|
| Phương vị | −49,6° (camera phía +X, −Y; góc trước sa bàn = (+20; −20)) |
| Góc ngẩng | 17,0° (ảnh vẽ gần song song đứng: cạnh đứng nhà N4 / cọc bến gần thẳng đứng) |
| Tiêu cự | 90 mm cố định (cảm biến 36 mm, khung 1024²), đo độ hội tụ 2 ống khói |
| Vị trí camera | (97,74; −115,52; 61,86) |
| Điểm nhìn | (−1,68; 1,33; 14,86) |
| Sai số 8 mốc (góc hồ cắt, 2 đầu mặt cắt nước, đáy bệ, 2 góc sa bàn) | RMS 3,5 px |

Kiểm chéo: mép đỉnh vách phải chiếu lên mặt x = +20 ra z 10,4–11,9 (bằng nhau); thác dưới cao 165 px ≈ 10,7 m = từ suối dưới cầu (z ≈ 10) xuống hồ (z 0).

## 2. Cao độ (m, Blender Z-up)

| Mốc | z |
|---|---|
| Đáy đá sa bàn (chân vách) | −3,5 |
| Đáy bệ đá dưới hồ / đáy nước | −2,8 / −2,2 |
| Mặt hồ | 0 |
| Sàn bến gỗ | 0,8 |
| Thềm làng (N1, N2, N3) | 2,5 → 4,4 ở góc trái |
| Thềm giữa (lối lên cầu, nhà N4) | 11 |
| Suối dưới cầu / hồ chân thác trên | 10 / 10,5 |
| Thềm cổng vòm | 13 |
| Đỉnh mỏm đá gốc cây | 21 |
| Ngọn cây | ≈ 45 |
| Đỉnh núi đá sau | 24 → 32 |

## 3. Kiểm kê concept (đếm khi phóng to từng vùng)

| # | Hạng mục | Số lượng / chi tiết | Màu / vật liệu | Cách dựng |
|---|---|---|---|---|
| 1 | Khối nền sa bàn | 40×40 m, mọi mặt ngoài là **vách đá granite khối tròn lớn xếp chồng**, có rêu ở kẽ + đỉnh; **không có vỉa đất** (khác Kyoto) | xám lạnh, rêu xanh | prism kín + đá tảng code (icosphere nhiễu, kín) |
| 2 | Mặt cắt hồ góc trước | khối nước trong 2 mặt cắt (trái ~11 m, phải ~15,6 m), sâu ~2,2 m, ngồi trên **1 tấm đá xám mỏng ~0,65 m** | ngọc lam trong như kính | prism nước `water_cut` + tấm đá |
| 3 | Hồ | mặt gợn, bọt trắng xoáy chân thác, **2 đá trong nước** (trái cạnh thuyền, phải sát vách) + đá bờ | ngọc lam | code |
| 4 | Thác dưới | 1 dòng rộng ~4 m từ suối dưới vòm cầu đổ thẳng xuống hồ (~10 m) | trắng xanh | code tấm cong + bọt chân |
| 5 | Thác trên | 1 dòng hẹp ~2,5 m từ khe núi sau phải đổ xuống hồ nhỏ sau cầu (~8 m) | trắng xanh | code |
| 6 | Cầu vòm đá | 1 nhịp vòm, lan can đá 2 bên, **4 trụ đầu cầu có quả cầu đá**, mặt cầu lát đá | đá xám rêu nhẹ | code |
| 7 | Cổng vòm | vòm **nhọn** (gothic), 2 trụ vuông đá khối, gờ đỉnh trụ, rêu phủ đỉnh vòm | đá xám rêu | code |
| 8 | Đèn lồng | **5**: 2 treo trên mặt trước 2 trụ cổng, 3 đứng dưới đất (trái bậc, chân trụ phải, phải bậc) | khung sắt nâu, kính cam phát sáng | code |
| 9 | Bậc cổng | **3** bậc bán nguyệt + sân đá tròn trước cổng | đá | code |
| 10 | Nhà N1 (lớn, góc trái) | mái dốc rất cao cong, đầu hồi quay trái-trước, diềm gỗ chạm, khung gỗ chéo, **1 cửa mái (dormer)**, ống khói đá cao 2 ống sành | mái đá phiến xanh xám, gỗ nâu, vữa kem | code |
| 11 | Nhà N2 (nhỏ, trước-trái) | đầu hồi chính + **1 hồi phụ có cửa sổ ô** + mái hiên nhỏ bên phải (cửa gỗ) | như N1 | code |
| 12 | Nhà N3 (giữa, cạnh hồ) | chữ L: hồi chính có cửa gỗ quay trái-trước + cánh ngang có cửa sổ quay phải-trước, ống khói ở góc, **3 thùng gỗ** trước góc | như N1 | code |
| 13 | Nhà N4 (phải, thềm giữa) | nhỏ, hồi quay trước, cửa gỗ + cửa sổ tròn trên hồi, ống khói bên phải 1 ống sành | như N1 | code |
| 14 | Ống khói | **3** (N1, N3, N4), đá vảy rêu | xám xanh rêu, ống sành đỏ nâu | code |
| 15 | Hàng rào gỗ | 1 dãy 4 cọc 2 thanh ngang + cổng chéo | gỗ nâu | code |
| 16 | Thùng / hòm | **3 hòm** cạnh rào, **3 thùng** góc N3, 1 thùng cạnh N2 | gỗ | code |
| 17 | Thông nhỏ | **3** (2 trái N2/N1, 1 sau N1 cạnh tường đá) | xanh đậm | code (tầng nón lá xẻ răng) |
| 18 | Bến gỗ | sàn ~16 ván, **6 cọc** | gỗ nâu | code |
| 19 | Thuyền | thuyền chèo, **3 ghế ngang**, trống | gỗ nâu | code |
| 20 | Đường cuội | đường dưới uốn từ rào lên giữa N1/N3 tới bậc; đường trên từ bậc tới cầu; lối cầu → N4; sân cổng | đá cuội xám sáng, viền cỏ | code |
| 21 | Bậc đá | **~9** bậc từ đường dưới lên đường trên, má đá 2 bên | đá | code |
| 22 | Cổ thụ | thân xoắn bện nhiều sợi bạc vân ngọc, 3 cành chính, **~11 cụm tán cầu** lá xanh vảy + hoa pha lê ngọc phát sáng | bạc/xám, ngọc lam, xanh | TRELLIS (Pixal3D) |
| 23 | Rễ cây | ~14 rễ lớn trải trên mỏm đá rêu rồi **rủ xuống vách** | như thân | TRELLIS (phần gốc) + code ống bám vách |
| 24 | Núi đá sau | **~7 mỏm** nhọn tròn granite (cao nhất sau-phải ~z 32) | xám, rêu | code đá tảng thuôn dài |
| 25 | Bụi hoa trắng | ~8 khóm quanh nhà, cầu, N4 | xanh + chấm trắng | code |
| 26 | Thảm cỏ/rêu | mặt các thềm | xanh vàng tươi | vật liệu |

Không nhân vật, thuyền trống (chống spoil).

## 4. Bố cục (chiếu ngược pixel concept xuống cao độ §2)

Xem `ledger.md` (vòng khối dáng) — số liệu cuối nằm ở hằng số đầu `bin\scripts\monuments\eldarin_sanctuary_village_real_parts.py`.

## 5. Ruling

(ghi ở `ledger.md` theo từng vòng)
