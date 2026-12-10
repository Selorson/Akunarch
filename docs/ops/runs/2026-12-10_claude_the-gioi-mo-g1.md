# 2026-12-10 · Claude · Xưởng Thế Giới Mở — Giai đoạn 1 (thiết kế + khối thô)

- Thiết kế, kế hoạch, ledger: `docs/the-gioi-mo/{world_design,implementation_plan,ledger}.md`; bản đồ `ban_do_tong_the_v1.png`.
- Mã mới `bin/scripts/world/`: `world_layout.py` (17 nhà, sông, nội hải, đường, quy đổi placement ô 256 m), `world_heightmap.py` (2 m, 1153²), `world_map.py`, `flycam.py` (centripetal CR, chống va chạm + che tầm nhìn), `build_world_blend.py` (cache link 17 nhà + `world/akunalia_world.blend`), `render_world_draft.py`, `run_world_render.py` (kiểm :8189 + hàng đợi, đo VRAM).
- Test `bin/scripts/tests/test_world_layout.py` 13/13 xanh; tự phá 3 lần đỏ đúng.
- Render Eevee (không qua GpuJobQueue, ledger R1; đã kiểm :8189 tắt, hàng đợi rảnh): 4 ảnh 1920×1080 + clip Flycam 16 s 1280×720 beauty + depth, 256 s, đỉnh VRAM 10,9 GB. Ra `docs/the-gioi-mo/renders/`.
- Không sửa `.glb` gốc nào (Eryndor đọc `_master` vì bản runtime là KTX2). Không KTX2, không đẩy Selorson.
- Dữ liệu sinh ra `E:\Akunarch\world\` (cache 800 MB, blend 41 MB) ngoài git (`.gitignore` thêm `world/**`, giữ `world/flycam/*.json`).
- Chưa commit (repo Akunarch còn nhiều thay đổi dở của phiên khác).
- **Dừng ở Cổng Duyệt bố cục**, chờ anh trả lời Q1–Q5 trong `world_design.md` mục 10.
