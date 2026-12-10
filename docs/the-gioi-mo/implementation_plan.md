# Kế hoạch thi công: Xưởng Thế Giới Mở (đại lục Akunalia)

> Thiết kế: [`world_design.md`](world_design.md) · Quyết định lệch kế hoạch: [`ledger.md`](ledger.md) · Render Colab: [`colab_render_plan.md`](colab_render_plan.md) · Vật thể fantasy: [`vat_the_fantasy_du_toan.md`](vat_the_fantasy_du_toan.md)
> Luật chung: máy nhà chỉ chạy việc CPU + xem thử, render chính thức và đúc TRELLIS lên Colab (R33) · không nén KTX2 giữa chừng · không đẩy Selorson khi chưa được lệnh · không sửa `.glb` gốc của công trình · sửa app thì build + hot-swap, phải hỏi anh trước.
> Mã: `E:\Akunarch\bin\scripts\world\` · Test: `bin\scripts\tests\test_world_*.py`, `test_colab_world.py` · Dữ liệu sinh ra: `E:\Akunarch\world\` (không vào git).

## ★ Việc còn lại (gom 2026-12-10 10:40, đây là danh sách duy nhất, các file khác chỉ trỏ về đây)

### A. Anh làm tay

| # | Việc | Ghi chú |
|---|---|---|
| A1 | **KTX2 trên Colab đang chạy** (anh xác nhận 10:50 còn chạy): Outbox mới về **4/21 tệp** (Behadona ×2, Eldarin ×2, tệp cuối 09:51). Mở Colab xem phiên còn sống không; đủ 21 tệp thì báo em chạy `ktx2_drive_roundtrip.py apply` | [`KTX2_CUOI_DOT_2026-12-10.md`](../ops/KTX2_CUOI_DOT_2026-12-10.md). Trước khi `apply --commit`, anh liếc **Kyoto bản thật** (tệp dựng lại 12-07, khác bản anh duyệt 12-06) |
| A2 | **Render thử thế giới trên Colab:** `colab_pack.py pack` → notebook preset `thu` → `colab_pack.py fetch`, ghi số CU trước/sau | [`colab_render_plan.md`](colab_render_plan.md) mục 8. **Chờ em báo** (sau khi A1 `apply` xong + B0 nới bản đồ xong, để chỉ tải gói lên Drive 1 lần). Mở **notebook riêng** `Akunalia_World_Render.ipynb`, không đụng tab KTX2 (R37). Chưa render clip chính thức cho tới khi xây xong |
| ~~A3~~ | ✅ Cổng Duyệt chi tiết G2: anh cho làm tiếp, thấy không ổn thì sửa sau (R37) | |
| ~~A4~~ | ✅ Nới bản đồ: anh giao em tự quyết → thành việc **B0** | |

### B. Em làm, chỉ là script (không đụng app, có thể bắt đầu ngay)

Anh duyệt cả nhóm B (R37) và muốn **đẹp nhất có thể**: chỗ nào nâng cấp được thì em đề xuất kèm dự toán, anh gật mới làm.

| # | Việc | Ghi chú |
|---|---|---|
| ~~B0~~ | ✅ 2026-12-10: nới **11×11 ô** (lưới vuông giữ code đơn giản, phần thêm ngoài bờ là biển), dãy tuyết **472 m**, phía nam giữ nguyên tuyệt đối; đế Meru 245 m, Zyberon 275 m; `.blend` + bản đồ v3 dựng lại | R38 |
| B1 | **Đúc 12 vật thể fantasy:** 14 mảnh TRELLIS trên Colab (`target remote`, `slug = null`) + 2 món Tripo (#1 tượng, #2 cổ thụ, báo credit trước mỗi lần gọi) → module mới `world_props.py` + test cỡ ±10 % | **Ảnh 16/16 đã có** (05:25). Lo nhất: #12 ăng-ten (chi tiết mảnh), #7b tinh thể trong suốt |
| ~~B2~~ | ✅ `export_chunks.py` → `world/chunks/akunalia_world.json`: **76 ô** 65×65 (khớp app, bỏ 45 ô biển sâu), biên kề trùng tuyệt đối. GLB thực vật theo ô: chưa (để chung lượt tài nguyên) | R39 |
| ~~B3~~ | ✅ 17 nhà đúng cao độ tuyệt đối theo đúng công thức app (đảo bay 200 m, phòng ngầm −8 m); điểm xuất phát nhìn về nhà | test 9/9 |
| B4 | 🟡 Đã có **nạp/nhả nhà theo khoảng cách** trong khung xem đại lục (< 700 m nạp, > 1000 m nhả, xa hiện cột sáng). Bản giản lược meshopt cho nhà xa: chưa, làm khi đo thấy cần | |
| ~~B5~~ | ✅ đường bay nằm trong gói ô (`tours`, 12 khung/giây) | |
| B6 | Sau A2: thay số dự toán bằng số đo thật trong `colab_render_plan.md` mục 6 + ledger + NHAT_KY_TONG | |

### C. Em làm, phải sửa app (anh đồng ý hot-swap cho C1–C5 ngày 2026-12-10, R37; build xong báo anh)

| # | Việc | App |
|---|---|---|
| ~~C1~~ | ✅ nút **📥 Nạp ô vào dự án** (lệnh `world_atlas_import`): 76 ô thành dự án Thế giới mở, nạp lại giữ đồ anh tự đặt. Chạy thử thật trên bản debug cách ly: 76/76. **Chưa nạp vào app thật** (đợi bản mới phát hành) | R40 |
| C2 | ✅ Akunarch: nút **🌍 Toàn đại lục** → khung xem cả đại lục + **🎥 Bay tham quan** (tua được) + Đến công trình. ⏸ **Selorson**: để làm cùng lượt đẩy thế giới sang Selorson (Selorson chỉ có dữ liệu ô sau khi đẩy, là bước tài nguyên chờ anh duyệt) | R40 |
| C3 | **Camera vừa tự đặt vừa có AI hỗ trợ** (R33): anh chấm điểm bay hoặc tả bằng câu, AI dựng đường bay qua bộ giải `flycam.py` | **Chưa có thiết kế, bàn với anh trước khi code** |
| C4 | Render tự động trên Colab: mode `world_render` (`gpu_queue.rs`, Làn Remote) + gói `blender_world` của Trạm Mây + `world_render` trong MCP `gpu_enqueue` + nút UI | Chỉ làm sau khi A2 chạy tay ưng (`colab_render_plan.md` mục 7) |
| C5 | Thay hằng số `KTX2_RUN_MIN_PER_FILE_GUESS` trong `cloud_bridge.rs` bằng số đo thật của A1 | Akunarch (nhỏ, gộp chung lần build với C1/C2) |

C1, C2, C4 cùng đụng code Akunarch: làm tuần tự hoặc mỗi việc 1 nhánh riêng.

**Thứ tự chạy:** B0 → B1 → B2–B5 → C1–C3 (+C5) → sau A2: B6, C4. Mỗi chặng 1 cửa sổ chat.

### D. Để sau, chỉ làm khi cần

- Lưới địa hình 1 m quanh nhà + đường, xói mòn nhẹ (khi quay sát mặt đất); normal/roughness cho địa hình
- Preset Cycles cho cảnh đẹp, mây thể tích Cycles
- Soát đủ 17 chỗ ghép ổ cắm (mới soát 21 góc cận cảnh)
- Clip Flycam chính thức (chờ xây xong toàn bộ)
- 🛑 Cổng Duyệt 2 → anh nén KTX2 thế giới trên Colab → (khi anh ra lệnh) đẩy Nháp sang Selorson Beta (`forceDraft: true`); Selorson Thế giới mở dùng chung 1 renderer khi có ô thật

## Giai đoạn 1: Thiết kế & khối thô ✅ (2026-12-10)

- [x] Quy ước ô 256 m, toạ độ cục bộ −128..+128, Y-up, schema placement (đọc `OpenWorldChunkWorkbench.svelte`, `WorldOpenRealm.svelte`, API `/api/v1/world/chunks`)
- [x] Hộp bao + tam giác 17 `.glb` → `world/data/house_bounds.json`
- [x] `world_layout.py`, `world_heightmap.py`, `world_map.py`, `flycam.py`, `build_world_blend.py`, `run_world_render.py` + `render_world_draft.py`
- [x] Test `test_world_layout.py` 13/13 (tự phá 3 lần)
- [x] 🛑 Cổng Duyệt bố cục: anh trả lời 2026-12-10 (`world_design.md` mục 11, ledger R14)

## Giai đoạn 2: Phủ chi tiết bản gốc Blender ✅ phần code (2026-12-10)

Mã: `world_features.py` (numpy, test được), `world_detail.py` (dựng Blender), `render_world_views.py` (soát cận cảnh). Test `test_world_layout.py` 22/22 + `test_world_features.py` 10/10. Quyết định: ledger R15–R32.

- [x] Áp Cổng Duyệt: giữ 1:1, 3 vịnh tự nhiên, A5 200 m + hồ núi + thác F3 + biển mây, gò tuyết chôn bệ Xoáy Ốc, hầm Khu 9, mặt bắc thoải; Flycam chui hầm `world/flycam/khu9_ham.json`
- [x] Rừng Geometry Nodes 6 vùng, nước (biển, sông chảy, 5 hồ, 3 thác), mây đĩa alpha, 8 làng + 4 cầu + 61 đèn, giờ trong ngày `--time`
- [x] Vật liệu địa hình theo tuyết/băng/dốc/rừng/bãi cát
- [x] 4 ảnh toàn cảnh + clip thử Eryndor → `renders/` (clip chỉ là bản thử, R33)
- [x] Danh sách 12 vật thể fantasy: anh duyệt làm đủ (R33), prompt xong (R35), ảnh AGY 16/16 xong → việc tiếp là B1
- [x] Kế hoạch + script render Colab (R34) → việc tiếp là A2

Các việc G2 chưa làm đã chuyển lên bảng ★ (C4, D).

## Giai đoạn 3: Bản chơi realtime (ô 256 m)

Xem bảng ★ mục B2–B5 và C1–C3.
