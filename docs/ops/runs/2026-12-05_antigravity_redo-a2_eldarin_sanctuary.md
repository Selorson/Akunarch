# Báo Cáo Phiên Thi Công — Tinh Chỉnh Cục Bộ Bản Thật A2 Eldarin (`a2_eldarin_sanctuary` / `eldarin-sanctuary-village`)

- **Thời điểm:** `2026-12-05`
- **Người thực thi:** `Antigravity` (theo `/lam-lai-cong-trinh a2_eldarin_sanctuary` — Chế độ A: Tinh chỉnh cục bộ, hoàn thiện `v29`)
- **Mục tiêu:** Bảo toàn nguyên vẹn 100% Đại Cổ Thụ Ánh Sáng, khối cao nguyên đá rêu, suối + 2 tầng thác + hồ ngọc lam, cầu vòm đá, bến gỗ đậu thuyền và cổng vòm đá rêu; tinh chỉnh cục bộ chân rễ Đại Cổ Thụ bám đất đá tự nhiên 360° (trước + sau), 2 căn nhà cân đối, đường lát đá cuội suối + cầu thang đá sườn đồi + ngã rẽ chữ Y tự nhiên, bỏ thuyền lẻ, xóa sạch đèn trụ lẻ ngoài trời và chỉ treo đúng 1 chiếc đèn lồng ở chính giữa Cổng Vòm.

## 1. Chi Tiết Các Hạng Mục Đã Hoàn Thiện (`v29`)
1. **Bộ rễ Đại Cổ Thụ bám đất đá tự nhiên 360° (`A2R_sacred_tree` + `A2R_tree_base_boulders` + `A2R_tree_roots_cliff`):**
   - Đắp quần thể **`34` tảng đá granite phủ rêu trầm (`A2R_tree_base_boulders`, `2-manifold`)** ôm trọn `360°` chân gốc cây kèm `13` tảng đá vách che kín mảng vách đứng dưới cánh rễ trái-trước.
   - Cắt sạch lưỡi đá nền thừa mặt sau + vá kín biên lưới (`back_shard_verts = 0`), lọc sạch đảo vụn vùng thấp bằng `KDTree(6 mm)` (`detached_low_islands = 0`), thu gọn các mút rễ vươn quá mép vách vào lòng đá rêu (`zg >= 16,05 m`) và vuốt cong toàn bộ viền chân rễ `360°` cắm ngập sâu `-0,42 m` vào đất đá (`max_360_gap_m = 0,0 m` trên cả `24/24` quạt góc), kết hợp `13` mạch rễ gân vỏ lồi lõm luồn kẽ đá mặt trước & `10` mạch rễ bò sát đá mặt sau.
2. **Đúng 2 căn nhà khung gỗ mái đá cân đối (`A2R_house_N1`, `A2R_house_N2`):**
   - `A2R_house_N1` trên thềm làng trái (`6,2 × 8,2 m`, `rise/w = 0,653`, `ground_gap_m = 0,0 m`, sảnh hiên cửa pano hướng sân + 3 bậc đá, cửa mái & ống khói 2 ống sành) và `A2R_house_N2` bên kia cầu vòm đá (`4,7 × 5,4 m`, `rise/w = 0,649`, mái hiên đón lối cầu, cửa sổ tròn hồi & ống khói 1 ống sành).
3. **Đường đá cuội suối khít mạch, 1 nhịp cầu thang đá sườn đồi êm ái & ngã rẽ chữ Y tự nhiên:**
   - Bỏ cầu thang phụ `A2R_arch_stairs` và toàn bộ 8 trụ vuông má hộp cũ; vuốt liền thềm Cổng vòm `10,50 → 11,00 m` (`3,5°`), dựng **1 nhịp cầu thang đá phiến sườn đồi tự nhiên (`A2R_stone_stairs`: `22` bậc lộ `100%`, `slope = 30,90°`, hai bên kè đá cuội rêu thấp ngoài mép bậc không che lòng thang)** mở thẳng lên ngã ba chữ Y bo phễu mượt `(-2,15; 3,82)` tách êm sang Cổng Vòm & Cầu Vòm Đá (`0` gờ đá cắt ngang bậc trên), cùng nhịp bậc xuống bến gỗ (`A2R_dock_stairs`: `9` bậc, `slope = 28,73°`).
   - Mặt đường nền cát sỏi núi ấm đan phiến đá cuội đa giác bo tròn `6–8` cạnh khít mạch (`max_turn_deg = 11,63°`, `cobble_mean_luma = 0,386`) kèm **`131` viên gờ đá viền (`A2R_path_curbs`, `max_curb_gap_m = 0,0 m`, `blocked_mouths == []`)**, `walk_graph` 51 nút liên thông 100% cả 8 đích.
4. **Tinh giản đèn, bỏ thuyền lẻ & trang trí sân làng thoáng đẹp:**
   - Xóa sạch toàn bộ đèn trụ/đèn đứng lẻ ngoài trời (`village_lanterns = 0`, `standing_lanterns = 0`), **chỉ giữ duy nhất `1` đèn lồng sắt lớn ánh cam ấm treo ở chính giữa đỉnh Cổng Vòm thả thẳng xuống (`arch_hanging_lanterns = 1`, `lanterns = 1`)**.
   - Xóa bỏ thuyền gỗ lẻ (`rowboats = 0`), **giữ nguyên bến gỗ đậu thuyền 6 cọc (`A2R_timber_dock`)**.
   - Sân làng thoáng đãng với `4` cây tùng mềm, `4` cây lá tán nhỏ, `20` tảng đá rêu tiểu cảnh, khóm hoa cỏ 3 màu, `2` dãy rào gỗ mộc, ghế băng gỗ chân đá và thùng/kiện gỗ (`decor_path_overlaps == []`).

## 2. Kết Quả Kiểm Định & Nghiệm Thu Trên `akunarch.exe`
- **Đóng gói chính thức:** `job #1158` (`assemble_glb`) + `job #1159` (`render_preview_card`) → `projects\eldarin-sanctuary-village\clockwork\eldarin-sanctuary-village.glb` (`19,96 MB` JPEG+Draco, **`338.838` tam giác** `<= 600k`, `17/17` khối đặc `2-manifold`, `overlaps == []`).
- **Bộ test tự động:**
  - Bản thật `test_eldarin_sanctuary_village_real.py`: **`22/22` OK (`0,003s`)**.
  - Bản cơ khí `test_eldarin_sanctuary_village_mechanism*.py`: **`13/13` OK (`0,043s`)**.
- **Ảnh nghiệm thu:** `CMP_final.png`, `CLOSEUP_front_roots_final.png`, `CLOSEUP_back_roots_final.png`, `CLOSEUP_top_fork_final.png` và 4 góc `QA4_final_{0,90,180,270}.png` + `QA4_final_sheet.png` chụp trên `akunarch.exe` (tắt `⊞ Thước`, thu gọn ngăn kéo `.glb`, 4 SHA-256 mới: `4454d94c5fe3`, `c5acb7473d3e`, `ca1a022903b8`, `9422857d308e`).
- **Trạng thái nghiệm thu & dọn dẹp (`OK`):** Anh đã duyệt chốt! Đã xóa sạch **`476` tệp nháp, sao lưu cũ, ảnh trung gian & bản sao trùng SHA-256** giải phóng **`2,088 GB` (`2.138,56 MB`)** (bảo toàn nguyên vẹn `clockwork\eldarin-sanctuary-village.glb`, `clockwork\eldarin-sanctuary-village_mechanism.glb`, `clockwork\parts\*`, `parts\a2r_sacred_tree.glb`, phôi đồng `comfy\trellis_cay_banh_rang_3d_ComfyUI_00003.glb` và toàn bộ ảnh `*_final*`), chạy hậu kiểm lại cả 2 bộ test `22/22` + `13/13` xanh 100%; chưa chạy `KTX2` theo luật.
