# Nhờ Antigravity vẽ bổ sung ảnh nền trắng cho TRELLIS (2026-12-04, Claude)

Nguồn: bảng kết quả đợt đúc 2026-12-03 (`trellis_batch_plan.md`): 4 món ❌ + 3 món 🎨 chưa đúc + 1 món 🟡 nên vẽ lại. Ảnh cắt cũ trong `trellis_in\` chỉ dùng làm **tham chiếu khoá dáng**, ảnh mới lưu cạnh nó với đuôi `_agy.png`.

| # | Nhà (mã) | Món | Tham chiếu (`E:\Akunarch\scratch\redo\…`) | Lưu ảnh mới | Lỗi đợt trước |
|---|---|---|---|---|---|
| R1 | a1_zyberon_tabaoki_complex | Cây thu lá vàng | `a1_zyberon_tabaoki_complex\trellis_in\cay_thu_vang.png` | `…\trellis_in\cay_thu_vang_agy.png` | ❌ ra tấm dẹt |
| R2 | a1_zyberon_tabaoki_complex | Tùng phủ tuyết | `…\cay_tung_tuyet.png` | `…\cay_tung_tuyet_agy.png` | ❌ tấm dẹt, mất tuyết |
| R3 | a4_crescent_moon_sea | Bia đá khắc trăng lưỡi liềm | `a4_crescent_moon_sea\trellis_in\bia_trang_nguyet.png` | `…\bia_trang_nguyet_agy.png` | ❌ sừng che nuốt bia |
| R4 | e7_stonehenge_avalon | Đại thụ sồi Avalon (bản thật) | `e7_stonehenge_avalon\trellis_in\dai_thu_soi.png` | `…\dai_thu_soi_agy.png` | ❌ dính kính vòm |
| R5 | e7_stonehenge_avalon | Đại thụ sồi đồng lá xanh ngọc (bản cơ khí) | `…\dai_thu_soi_dong.png` | `…\dai_thu_soi_dong_agy.png` | 🟡 tán thô, rễ dính đền |
| R6 | e2_nambo_wild_cavern | Cây rừng nhiệt đới thân mảnh | `e2_nambo_wild_cavern\trellis_in\cay_rung_vach.png` | `…\cay_rung_vach_agy.png` | 🎨 ảnh cắt 92×132 px |
| R7 | e4a_kalyan_forge | Cây me cổ thụ | `e4a_kalyan_forge\trellis_in\cay_me.png` | `…\cay_me_agy.png` | 🎨 concept cắt mất ngọn, mái che |
| R8 | e5_olympus_samos | Tượng thần vàng (1 mẫu cho 3 tượng) | `e5_olympus_samos\trellis_in\tuong_than_cam_truong.png` | `…\tuong_than_cam_truong_agy.png` | 🎨 ảnh cắt 46×74 px |

Concept gốc từng nhà: `E:\Akunarch\concepts\great_houses_locked_3d\concept_house_<mã>_{real,clockwork}_hero.jpg`.

## Luật chung cho mọi ảnh (vì sao: TRELLIS.2 đọc 1 ảnh → khối 3D)
- 1024 × 1024, nền trắng tinh `#FFFFFF`, **1 vật duy nhất**, đứng giữa, lề trắng ~15 % mỗi bên, **thấy trọn vật** (không cắt ngọn/chân).
- Góc nhìn 3/4 từ trên xuống ~20°, ống kính tele (ít méo phối cảnh), vật đứng thẳng.
- Ánh sáng đều, dịu, từ trước-trên; **không bóng đổ xuống nền, không mặt đất, không sương, không vật khác** (kính vòm, sừng, mái, tường, mây…).
- **Không có mảng tối đen** trong hốc/khe (Meru: vết tối trong ảnh → texture TRELLIS ra "lỗ thủng" đen trên app). Khe sâu vẽ nâu/xám vừa, không đen.
- Cây: tán **khối tròn đầy, có chiều sâu trước–sau** (không vẽ dẹt kiểu tranh cắt giấy), thấy rõ thân + cành chính + gốc rễ; gốc kết thúc bằng rễ bạnh, không kèm mảng đất.
- Màu khớp concept; giữ đúng dáng/tỉ lệ của ảnh tham chiếu (khoá tham chiếu 1:1).
- Không chữ, không khung, không chữ ký.
