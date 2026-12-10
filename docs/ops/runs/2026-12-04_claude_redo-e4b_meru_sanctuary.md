# 2026-12-04 · Claude · E4b Meru bản thật — sửa thang (v3d)

- Việc: 3 lỗi thang anh chỉ (thang trong chắn sân trước; lan can chắn đầu F5; F3/F4/F5/F2 không khớp chiếu nghỉ, chui lan can).
- File: `bin/scripts/monuments/singularity_mount_meru_real_layout.py` (F5_X, inner_stairs, supports, stair_mouths, cut_rail, court_rails, front_court_obstacles; C3 lùi 3 m), `singularity_mount_meru_real_parts.py` (bệ sân trong xẻ 2 khe, lan can theo court_rails), `tests/test_singularity_mount_meru_real.py` (+4 test `MeruStairLayoutTest`).
- Kết quả: job #399 → `projects/singularity-mount-meru/clockwork/singularity-mount-meru.glb` 297,3k tam giác; test 25/25; QA4 `docs/redo/e4b_meru_sanctuary/screenshots/QA4_stairs_*`; cận `STAIRS_closeup_*.png`.
- Xoá bản cũ ≈ 271 MB (đã xoá từ 2026-12-03, kiểm lại không còn). Chi tiết: `docs/redo/e4b_meru_sanctuary/ledger.md` mục v3d.

## v3e (cùng ngày)
- Lỗ đen chóp = vết tối texture TRELLIS (lưới kín) → `_clean_dark_blotches` lúc nạp (8 % → 1,5 %).
- Sảnh cánh `mandapa_1` đặt 33,4 → chìm vào bệ 37, mái lơ lửng, chòi D1/D2 treo → nền = Z_SUMMIT; test mới `test_wing_hall_and_roof_kiosks_not_floating`.
- Job #402 vào app, 26/26 test, QA4 `QA4_final_*`, cận `PALACE_closeup_final.png`.
