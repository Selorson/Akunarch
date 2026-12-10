# Xưởng Thế Giới Mở — Thiết kế đại lục Akunalia (v2: đã áp Cổng Duyệt bố cục + phủ chi tiết)

> Ngày: 2026-12-10 · Người soạn: Claude · Trạng thái (cập nhật 10:40): **G1 + G2 phần code xong; danh sách vật thể fantasy anh đã duyệt, ảnh AGY 16/16 đã có, chưa đúc. Việc còn lại xem bảng ★ trong [`implementation_plan.md`](implementation_plan.md).**
> **B0 (R38): bản đồ nay 11×11 ô (2.816 m), dãy tuyết 472 m, Meru/Zyberon đế 245/275 m — bản đồ mới [`ban_do_tong_the_v3.png`](ban_do_tong_the_v3.png); bảng mục 3 bên dưới còn số v2 cho 2 nhà này.**
> Bản đồ: [`ban_do_tong_the_v2.png`](ban_do_tong_the_v2.png) (bản đồ v1 bị ghi đè nhầm, ledger R31; bố cục v1 còn ở [`renders/v1/`](renders/v1/)) · Ảnh + clip: [`renders/`](renders/)
> Bảng mục 3 dưới đây đã cập nhật số v2 (Meru, Zyberon, A5, E8B, E8C); lý do ở ledger R16–R20.

## 1. Mục tiêu

Ghép **17 công trình bản thật** đã dựng (`projects/<slug>/clockwork/<slug>.glb`, không lấy `_mechanism`) vào **một đại lục fantasy chung**. Phần còn lại (địa hình, rừng, sông, biển, mây, làng, nhà phụ, cầu, đường) sáng tác tự do, không cần canon hay tháo lắp, miễn đẹp. Camera Flycam bay xuyên thế giới để quay phim; về sau cắt ô 256 m cho bản chơi realtime.

Ba sản phẩm, một nguồn dữ liệu:

| Sản phẩm | Dạng | Dùng cho |
|---|---|---|
| Bản gốc | `E:\Akunarch\world\akunalia_world.blend` (Blender 5.2, dựng 100% bằng script) | Render phim (Eevee nhanh, Cycles cảnh đẹp), beauty + depth sang FilmForge/ComfyUI |
| Đường bay | `E:\Akunarch\world\flycam\<tên>.json` | Blender (camera), Three.js (nút "Bay tham quan tự động") |
| Bản chơi | ô 256 m xuất GLB + manifest chunk | `OpenWorldChunkWorkbench.svelte` (Akunarch), `WorldOpenRealm.svelte` + `/api/v1/world/chunks` (Selorson) |

## 2. Tỷ lệ & hệ toạ độ

- **Đại lục: 2.304 m × 2.304 m = 9 × 9 ô 256 m**, ô `[0,0]` ở tâm, chỉ số ô −4..+4. Đất liền chiếm 48%, phần còn lại là biển viền.
- **Lưới cao độ 2 m** (1153 × 1153). Mỗi ô 256 m = 128 khoảng 2 m ⇒ xuất đúng `grid_resolution = 129`, lưới các ô khớp nhau tại biên (không khâu tay).
- Toạ độ gốc là Blender: X đông, Y bắc, Z lên, mét. Quy đổi Three.js/Selorson (Y lên): `x = X`, `y = Z`, `z = −Y`. Ô: `chunk_x = round(X/256)`, `chunk_z = round(−Y/256)`, toạ độ trong ô −128..+128 (đúng `sampleGridHeight` của Akunarch và `chunk.chunk_x * size + localX` của Selorson).
- Công trình giữ **tỷ lệ thật 1:1** (đơn vị mét như lúc dựng). Ở góc nhìn toàn đại lục, nhà chỉ còn cỡ 40 px trên ảnh 1920 px. Đó là tỷ lệ thật, không phải lỗi (anh chốt giữ 1:1, mục 11).

## 3. Bố cục vùng & vị trí 17 nhà

Ý đồ: đi từ **dãy tuyết phía bắc** (thánh địa trên cao) → **cao nguyên ánh sáng & đại giang ở giữa** → **duyên hải phía nam** (biển ấm, rừng mưa) → **hoang mạc Khu 9 phía đông nam** (hậu tận thế, tách biệt). Đại giang Behadona là trục xương sống, Flycam đi dọc sông thì gặp gần hết các vùng.

| Mã | Công trình | Vùng | Tâm (X, Y) m | Mặt đế z (m) | Hướng | Loại | Kích thước (m) | Tam giác | Ô |
|---|---|---|---|---|---|---|---|---|---|
| E4B | Quần Phong Tuyết Sơn Meru | Dãy Tuyết Bắc | (−330, 700) | 175 (v1: 280) | 0° | mặt đất | 57×57×58 | 297k | [−1, −3] |
| A1 | Đền Ngũ Giác Zyberon & Tabaoki | Dãy Tuyết Bắc | (250, 650) | 210 (v1: 280) | 0° | mặt đất | 50×50×21 | 968k | [1, −3] |
| A5 | Quần Đảo Bay Thiên Không | Cao Nguyên Mây | (600, 470) | 200 (lơ lửng, đáy cách đất 125,5 m) | 0° | đảo bay | 55×48×55 | 165k | [2, −2] |
| E7 | Sồi Avalon & Stonehenge | Đồi Xanh Tây Bắc | (−700, 420) | 20 | 0° | mặt đất | 72×72×39 | 215k | [−3, −2] |
| E6 | Pháo Đài Dún Scáith | Vịnh Bão Tây | (−925, 200) | 3 | −90° (nhìn ra biển tây) | ven biển | 68×46×58 | 215k | [−4, −1] |
| A2 | Thánh Thôn Eldarin | Cao Nguyên Ánh Sáng | (−200, 330) | 97 | 0° | mặt đất | 45×44×47 | 339k | [−1, −1] |
| A3 | Bến Đò Behadona & Rừng Phong Nilanda | Đại Giang Behadona | (40, 60) | 8 | 0° | mặt đất (bờ tây sông) | 50×51×25 | 539k | [0, 0] |
| A4 | Đài Phong Ấn Hồ Bán Nguyệt | Nội Hải Bán Nguyệt | (−520, −20) | 6 | 0° | mặt đất (bán đảo trong hồ) | 46×46×17 | 137k | [−2, 0] |
| E3 | Đền Thần Đạo Kyoto | Đồi Phong Đông | (470, 180) | 62 | 0° | mặt đất | 29×34×28 | 450k | [2, −1] |
| E4A | Xưởng Rèn Kalyan | Hạ Lưu Đại Giang | (170, −300) | 6 | 0° | mặt đất (bờ sông) | 26×24×15 | 418k | [1, 1] |
| E1A | Tháp Đồng Hồ Eryndor | Cao Nguyên Eryndor | (420, −260) | 30 | 0° | mặt đất (gò bên sông) | 20×19×33 | 129k | [2, 1] |
| E1B | Đô Thị Xoáy Ốc Eryndor | Cao Nguyên Eryndor | (620, −120) | 64 | 0° | mặt đất | 67×67×51 | 388k | [2, 0] |
| E2 | Đại Thụ Dầu Rái Nam Bộ | Rừng Mưa Phương Nam | (−160, −600) | 41 | 0° | mặt đất | 46×36×28 | 515k | [−1, 2] |
| E5 | Học Viện Samos & Olympus | Bán Đảo Tây Nam | (−600, −560) | 3 | 0° (nhìn ra biển nam) | ven biển | 48×70×46 | 339k | [−2, 2] |
| E8A | Phế Tích Khu 9 | Hoang Mạc Khu 9 | (800, −640) | 4 | 0° (nhìn ra biển nam) | ven biển | 71×70×57 | 181k | [3, 2] |
| E8B | Phòng Thí Nghiệm Ngầm Khu 9 | Hoang Mạc Khu 9 | (740, −480) | −8 (dưới đất, hầm dẫn xuống) | 0° | phòng ngầm | 11×10×5 | 153k | [3, 2] |
| E8C | Buồng Lõi Laser Khu 9 | Hoang Mạc Khu 9 | (758, −481) | −8 (buồng nối phía đông E8B) | 0° | phòng ngầm | 3×2×3 | 60k | [3, 2] |

Khoảng cách: mọi cặp nhà trên mặt đất cách nhau ≥ 60 m tính từ mép đế (thực tế đa số 250–450 m). Bay 30 m/s thì từ nhà này sang nhà kế mất 8–15 giây; đi bộ 5 m/s thì mất 1–1,5 phút.

**Nguồn file:** 16 nhà dùng thẳng `<slug>.glb`. Riêng **Tháp Eryndor** bản runtime đã nén KTX2 (Blender không đọc được texture KTX2) nên dùng `clockwork/_master/eryndor-clocktower-concept.glb` (cùng bản thật, trước khi nén). Không file `.glb` gốc nào bị sửa.

## 4. Địa hình (heightmap, numpy, tất định)

Script: `bin/scripts/world/world_heightmap.py` → `world/data/heightmap_2m.npz`. Thứ tự các lớp:

1. **Lục địa**: hình elip méo bằng nhiễu (bờ biển lồi lõm), núi/cao nguyên thoải dần trong dải 16% ven bờ để không có vách đứng cắt ngang mép biển.
2. **Đồi**: fBm 6 tầng + nhiễu sống núi (ridged) 110 m, biên độ ~34 m.
3. **Dãy Tuyết Bắc**: ridged fBm 60–290 m + 3 đỉnh (Tabaoki 240 m phía sau Zyberon), đỉnh cao nhất 434 m. Tuyết bắt đầu từ ~250 m (có nhiễu).
4. **Cao nguyên**: Ánh Sáng (Eldarin, ~95 m) và Eryndor phía đông (~60 m).
5. **Đại giang Behadona**: tuyến Catmull-Rom 11 điểm từ hồ nguồn chân núi bắc (−40, 640) ra cửa biển nam (245, −1010), rộng 34 → 90 m có nhiễu, đáy −3 m (dưới mực nước biển nên chung một mặt nước), bờ dốc không đều. Chỉ khắc trong 170 m quanh sông.
6. **Nội Hải Bán Nguyệt**: đĩa R 215 m trừ đĩa lệch R 165 m ⇒ lưỡi liềm ôm bán đảo có Đài Phong Ấn.
7. **Biển trước nhà ven biển** (Dún Scáith, Samos, Khu 9): mở nước ngay trước mép đế phía mặt chính.
8. **Đường đất**: 17 tuyến nối nhà (Catmull-Rom qua 1 điểm giữa lệch), rộng ~6 m, làm phẳng theo cao độ trượt trung bình; đoạn băng qua nước được ghi thành **cầu** (4 cầu: A4–E5 184 m qua nội hải, A3–E3 92 m và E4A–E1A 116 m qua đại giang, A1–E4B 104 m qua hồ nguồn).
9. **"Ổ cắm" sa bàn** (ưu tiên cao nhất): cả 17 nhà đều là sa bàn có đế vuông/tròn cắt cạnh. Trong lòng đế (+1 ô lưới) đất phẳng tuyệt đối đúng cao độ mặt đế, vách cắt của đế chìm bị chôn; đế **nổi** (đáy ≥ −0,5 m: Meru, Stonehenge, Xoáy Ốc, Khu 9) được đắp **gờ đất** cao tới viền đế đo từ lưới (2–6 m) rồi thoải ra trong 14 m; ngoài đế là vành chuyển tiếp **chữ nhật bo tròn** rộng 40–55 m có nhiễu (không thành miếng vuông). Cao độ đế chọn theo **trung vị thế đất tự nhiên** quanh nhà (lệch ≤ 12 m), để nhà không nằm trong hố đào.

## 5. Bản gốc Blender ("link, không chép")

Script: `bin/scripts/world/build_world_blend.py` (chạy nền, chỉ CPU).

- **Cache nhà**: mỗi `.glb` nhập 1 lần vào `world/cache/<slug>.blend` (collection `<slug>`, gốc dời về tâm mặt bằng). Cache tự dựng lại khi `.glb` đổi mtime/kích thước. Tổng 800 MB, tái tạo được, không vào git.
- **File thế giới** `akunalia_world.blend` (41 MB ở G1, 70 MB sau G2): chỉ chứa địa hình + nước + trời, còn 17 nhà là **collection instance link tương đối** từ cache. Sửa nhà nào thì dựng lại nhà đó, thế giới tự nhận.
- **Một hệ ánh sáng chung**: Sky Texture (multiple scattering) + Sun khớp hướng mặt trời (cao 24°, phương vị 225°). Đổi giờ trong ngày = tham số `--time` (đã làm ở G2, R30).
- **Vật liệu địa hình**: texture Poly Haven (`aerial_grass_rock`, `aerial_sand`, `rock_face_03` chiếu hộp, `brown_mud_leaves_01` cho đường), trộn theo độ dốc / cao độ / thuộc tính `road`, cộng biến thiên màu cỡ trăm mét để che mô-típ lặp. Phối cảnh khí quyển (sương xa) làm trong shader theo khoảng cách camera.

## 6. Flycam

Script: `bin/scripts/world/flycam.py`.

- **Chấm điểm trên bản đồ** (`pos` tuyệt đối, hoặc `[X, Y]` + `agl` = độ cao so với mặt đất) + điểm nhìn `look` → spline **Catmull-Rom centripetal** (không vòng lố ở góc gắt) → tham số theo chiều dài cung có ease-in/out ⇒ tốc độ đều, không giật.
- **Chống va chạm**: mỗi khung đo độ cao trên mặt đất/mặt nước (≥ `min_agl`) và khoảng hở 3D tới hộp bao 17 nhà (≥ `min_house_gap`). Khung nào sát quá thì nâng camera bằng một gò mượt (cửa sổ Hann ~1 s), lặp tới khi sạch.
- **Đầu ra**: `frames` (Blender) và `three_frames` (Three.js) trong cùng file JSON; Blender gắn keyframe từng khung cho `CAM_FLY`.
- **Che tầm nhìn**: mỗi khung dò 48 điểm trên tia camera → điểm nhìn; đất chắn thì báo `occluded_frames`. Điểm nhìn nội suy giữa 2 mục tiêu luôn được giữ trên mặt đất ≥ 3 m (bản đầu có 16 khung nhìn thẳng vào sườn đồi).
- **Đường thử `eryndor_test.json`** (16 s, 384 khung): từ cửa sông phía nam, lướt dọc khúc sông uốn, vòng sát Tháp Eryndor (gần nhất 6,5 m), rồi bốc lên 150 m lộ Đô Thị Xoáy Ốc phía sau. Đo được: tốc độ trung bình 32,5 m/s, tối đa 44,6 m/s, gia tốc ≤ 9,1 m/s², thấp nhất 18,4 m trên mặt đất, 0 khung bị che, không cần nâng gò.
- **Câu mô tả → đường bay** (chuyển sang Giai đoạn 3, R33: camera vừa tự đặt vừa có AI hỗ trợ, chưa thiết kế chi tiết): em đọc câu, chọn chuỗi nhà/vùng trên bản đồ, đặt waypoint theo quy tắc khung hình (tiếp cận 3/4, độ cao bằng 1–1,5 lần chiều cao nhà, nhìn trước 1–2 s), rồi chạy cùng bộ giải va chạm này. Raycast trên lưới thật trong Blender dùng để soát lần cuối.

## 7. Render & xuất phim

- `run_world_render.py` chỉ chiếm GPU khi **ComfyUI riêng `:8189` tắt** và **GpuJobQueue không còn job queued/running**; đo đỉnh VRAM bằng `nvidia-smi` mỗi giây; ghi `render_report.json`.
- `render_world_draft.py`: 4 ảnh toàn cảnh (camera `CAM_OV_NAM/DONG/BAC/TAY`, cao 1.250 m, cách tâm 1.750 m) + clip Flycam **beauty** (`flycam_beauty.mp4`) + **depth** (`flycam_depth.mp4`, gần sáng xa tối, thang log tới 1.500 m; `flycam_depth_mid.png` 16-bit). Depth dùng vật liệu phủ khoảng cách camera nên chạy được cả Eevee lẫn Cycles, không phụ thuộc compositor.
- **Từ R33: máy nhà không render chính thức nữa**, render lên Colab ([`colab_render_plan.md`](colab_render_plan.md), anh chạy tay trước). Mode `world_render` trong app và preset Cycles để sau (bảng ★ C4, D).

## 8. Ngân sách tam giác & VRAM

| Hạng mục | Số đo / mục tiêu |
|---|---|
| 17 nhà bản thật | **5,51 triệu** tam giác, 372 MB GLB (nặng nhất: Zyberon 968k) |
| Địa hình nháp 2 m | 2,65 triệu tam giác |
| **VRAM render Eevee đo thật** (17 nhà + địa hình; 4 ảnh 1920×1080 + clip 384 khung 1280×720 beauty + depth, tổng 256 s) | **đỉnh 10,9 GB** / 16 GB (render chiếm 9,8 GB) → trần đặt ra ≤ 12 GB |
| Cây/đá/cỏ (Phase 2) | Geometry Nodes instance: tăng tam giác hiển thị nhưng gần như không tăng VRAM hình học; đo lại sau khi phủ |
| Bản chơi: địa hình | 128×128×2 = 33k tam giác/ô × 25 ô (bán kính 2) = 0,82 triệu |
| Bản chơi: nhà trong cửa sổ 5×5 ô nặng nhất | ô `[0,−1]`: **3,83 triệu**, vượt mục tiêu ⇒ **bắt buộc LOD**: nhà cách > 1 ô dùng bản giản lược 15–20% (meshopt simplify) hoặc ảnh impostor |
| Bản chơi: mục tiêu khung hình | ≤ 3 triệu tam giác, ≤ 2 GB VRAM với texture KTX2 (anh nén trên Colab) |

## 9. Phủ chi tiết

Đã dựng ở G2, xem mục 12. Vật thể fantasy đặc biệt: danh sách + vị trí ở [`vat_the_fantasy_du_toan.md`](vat_the_fantasy_du_toan.md).

## 10. Câu hỏi Cổng Duyệt bố cục

Đã trả lời hết, xem mục 11 (câu hỏi gốc bỏ đi cho gọn).

## 11. Quyết định Cổng Duyệt bố cục (2026-12-10, anh trả lời; câu 1–4 anh giao Claude tự quyết)

- **Q1 → giữ tỷ lệ 1:1.** Phóng ×2 làm cửa, bậc thang, lan can to gấp đôi người, hỏng cảnh đi bộ và cảnh ghép nhân vật. Bù độ hoành tráng bằng địa hình: dọn khoảng trống quanh nhà địa danh, đặt trục tiếp cận (đường dẫn, cầu, bậc đá) và cho camera tầm thấp.
- **Q2 → giữ bố cục vùng như bản đồ v1.** Chỉ chỉnh vịnh biển trước 3 nhà ven biển cho bờ tự nhiên (bỏ hình bán nguyệt đều).
- **Q3 → nâng Quần Đảo Bay A5 lên mặt đế 200 m** (đáy đảo ~170 m, cách đất ≥ 120 m), có lớp biển mây bên dưới, kèm hồ núi nhỏ và thác dưới bóng đảo.
- **Q4 → chôn hẳn bệ Đô Thị Xoáy Ốc** trong một gò đá phủ tuyết cao tới mép trên của bệ, để thành phố như mọc trên đỉnh đồi (hợp với phần đá tuyết sẵn có của mô hình).
- **Q5 → làm cửa hầm.** Cửa hầm bê tông/thép cạnh phế tích Khu 9, đường dốc + hành lang ngầm dẫn xuống phòng E8B, buồng laser E8C nối tiếp. Flycam có đường bay riêng chui xuống.
- **Q6 → mặt bắc dãy tuyết làm thoải** thành sườn băng/bờ đá xuống biển, không còn vách đứng.

## 12. Giai đoạn 2 đã dựng (2026-12-10)

**Việc 1 — áp Cổng Duyệt (heightmap/bản đồ v2/Flycam, test 22/22):**
- **Vịnh E6, E5, E8A:** miệng vịnh lệch, bờ méo nhiễu, bãi thoải ~18°, mũi đá cong ôm một bên; bỏ vách bán nguyệt 6 m của v1 (R15).
- **Đảo bay A5:** mặt đế 200 m, đáy cách đất 125,5 m; bên dưới là lòng chảo + hồ núi (mực 40 m) + thác F3 rơi 46 m + biển mây 4 lớp (R18, R29).
- **Đô Thị Xoáy Ốc:** gò đá cao đúng tới thềm trên của bệ (+12 m) ôm kín 4 phía, sườn có mỏm đá, tuyết loang (R21).
- **Hầm Khu 9:** cửa hầm cạnh phế tích → hào hở 44 m có tường chắn → cổng bê tông + cửa thép mở → hành lang kín 6 × 4,5 m → phòng E8B (vỏ bê tông) → đoạn nối → buồng laser E8C; dốc 10,7%, sàn −8 m; Flycam `khu9_ham.json` 24 s chui từ trời xuống tới buồng laser (R16, R17, R23, R24).
- **Mặt bắc:** sườn băng thoải ra biển, bờ đá dưới 5 m; dốc ≤ 52° mọi đoạn 10 m, 200 m đầu ≤ 39°. **Cái giá: đỉnh cao nhất còn 260 m, Meru/Zyberon hạ đế còn 175/210 m** (R19, R20). Muốn núi 400 m trở lại thì phải nới bản đồ thêm 1 hàng ô phía bắc.

**Việc 2 — phủ chi tiết bằng code (test 10/10):** rừng Geometry Nodes 6 vùng (~18,2 nghìn cây + 1,9 nghìn đá), biển sóng + bọt bờ + sông chảy theo dòng, 5 hồ trên cao, 3 thác có nguồn (F1 34 m sau cầu A1–E4B, F2 54 m, F3 46 m), mây, 8 làng (68 nhà + 8 chòi canh), 4 cầu (2 đá vòm, 2 gỗ trụ đá), 61 đèn đường, giờ trong ngày 5 mẫu (`--time`). Đỉnh VRAM render Eevee ~11,4–11,6 GB tổng (trần 12 GB).

**Chưa làm:** xem bảng ★ trong [`implementation_plan.md`](implementation_plan.md).
