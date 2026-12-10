# 2026-12-10 · Claude · Xưởng Thế Giới Mở — Giai đoạn 2 (áp Cổng Duyệt + phủ chi tiết)

## Việc 1: áp quyết định Cổng Duyệt (world_design mục 11)
- `world_layout.py`: A5 lên 200 m; E1B `bury_h = 12`, `socket_margin = 0`; E8B/E8C sàn −8 m, E8C dời sang (758, −481); thêm `Waterfall` + `WATERFALLS` (F1/F2/F3), `A5_TARN`, `TUNNEL`, `CLOUD_SEA`, `NORTH_*`; Meru/Zyberon đế 175/210 m (R20).
- `world_heightmap.py`: vịnh tự nhiên + mũi đá, đất ép liên tục, bờ liền mạch; lòng chảo + hồ núi A5; gò chôn bệ; thác có nguồn; hầm Khu 9 (hào + đất phủ); mặt bắc: khoảng cách tới biển → trần dốc → làm mịn → bao Lipschitz sau ổ cắm; lớp `snow`; `water_mask` chừa khu ngầm; lọc "cầu" < 16 m; lưu `snow`/`tunnel`/`bridges` vào npz.
- `flycam.py`: lòng hầm (`tunnel_clearance`), mốc thời gian PCHIP, điểm `tube_s`; báo cáo `tunnel_frames`/`tunnel_violations`/`min_tunnel_clear_m`. Đường mới `world/flycam/khu9_ham.json` (24 s).
- `world_map.py` → `ban_do_tong_the_v2.png` (băng tuyết, 3 thác, hầm, 2 đường bay).
- Test `test_world_layout.py` 13 → **22/22 xanh**; mỗi test mới tự phá 1 lần (10 lần, đều đỏ đúng lý do); test vịnh đỏ trên địa hình v1 (0,021) trước khi sửa.

## Việc 2: phủ chi tiết
- `world_features.py` (numpy): mật độ 6 loài thực vật, 8 làng (68 nhà + 8 chòi), đèn đường, 4 cầu (độ vồng giải theo tĩnh không 3,5 m), hồ trên cao, 5 mẫu giờ trong ngày, mặt nạ ẩn địa hình trong hầm.
- `world_detail.py` (Blender): cây thủ tục + Geometry Nodes rải theo thuộc tính; biển sóng GN + bọt + sông chảy flow-map; 3 thác; mây; bộ nhà 8 phong cách; cầu đá vòm / gỗ trụ đá; đèn; hầm (hào, tường chắn, cổng, cửa thép, hành lang, vỏ phòng, đoạn nối, buồng, 11 đèn); `apply_time`.
- `build_world_blend.py`: thuộc tính `snow`/`veg_*`/`veg_sum`/`an_dia_hinh` trên địa hình, `CAM_FLY_HAM`, `--time`, QA `world/data/detail_qa.json`. Dựng (CPU) 18 s.
- `render_world_draft.py`: `--fly`, `--prefix`, `--time`. `run_world_render.py`: `--script`, `--tag`, stdin DEVNULL. Mới `render_world_views.py` (21 góc soát).
- Test `test_world_features.py` **10/10 xanh**; tự phá 5 lần (1 lần lọt vì test dùng chung hàm với mã → sửa test cho độc lập → đỏ).
- Soát cận cảnh 3 lượt (`world/soat_g2/`, đã xoá khi dọn cuối phiên), sửa: cây/đá trên tuyết, mây, tán gãy góc, đất xuyên sàn hầm, cửa thép khép, gò Xoáy Ốc phẳng.
- Vật thể fantasy: [`vat_the_fantasy_du_toan.md`](../../the-gioi-mo/vat_the_fantasy_du_toan.md) — 12 món / 16 mảnh ≈ 4,2 CU + 90 credit Tripo; bản rút gọn 5 món ≈ 1,8 CU + 90 credit. **Anh đã duyệt đủ 12 món (R33); chưa đúc gì trong phiên này.**

## Render (Eevee, qua `run_world_render.py`, đã kiểm :8189 tắt + hàng đợi rảnh)
- Soát: 3 lượt, đỉnh VRAM 11,36–11,55 GB tổng (render ~10 GB).
- Chính thức: xem bảng trong NHAT_KY_TONG + `docs/the-gioi-mo/renders/render_report_*.json`.

## Không làm / chờ anh
- Không KTX2, không đẩy Selorson, không sửa `.glb` gốc nào, không gọi TRELLIS/Tripo, không commit.
- Chưa: mode `world_render` trong GpuJobQueue (cần cho phép hot-swap), preset Cycles, lưới 1 m/xói mòn, Flycam từ câu mô tả, soát đủ 17 chỗ ghép ổ cắm.
- Lỗi của em: ghi đè `ban_do_tong_the_v1.png` (ledger R31). Có cài thêm `pyflakes` vào Python hệ thống để rà mã thừa.

## Dọn cuối phiên (anh yêu cầu)
- Anh chốt: clip chỉ để thử; không render clip nào nữa cho tới khi xây xong toàn bộ (clip chui hầm bỏ). Các việc tiếp theo mở ở 3 cửa sổ mới (Colab render, vật thể fantasy, Giai đoạn 3), ledger R33.
- Đã xoá: `world/soat_g2/` (30 MB ảnh soát), `world/renders/` (6,8 MB thử G1), `world/akunalia_world.blend1`, bản trùng G1 trong `docs/the-gioi-mo/renders/` (render.log, render_report.json, toan_canh_4_goc.jpg; bản gốc còn trong `renders/v1/`), log lượt hầm bị dừng, `%TEMP%\wdiag`, `__pycache__`, gỡ `pyflakes`.
- Giữ: `world/cache/` (800 MB, cần để dựng thế giới), `world/tex1k/`, `world/data/`, `world/flycam/` (gồm `khu9_ham.json` cho sau này), `renders/v1/` (bản ghi duy nhất của bố cục v1).

