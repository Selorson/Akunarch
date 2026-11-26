# E3 Kyoto thí điểm — Kế hoạch thực thi (Claude tự làm trọn 3 bước)

Thiết kế: [`kyoto_v3_design.md`](kyoto_v3_design.md) · Ledger: [`ledger.md`](ledger.md) · Ảnh: `screenshots/`

Ràng buộc: bản THẬT trước, chưa đụng bản cơ khí (module `singularity_kyoto_sanctuary_parts.py` dùng chung với cơ khí → **không sửa**, bản thật v3 viết module riêng). GPU chỉ qua hàng đợi. Không KTX2, không đẩy Selorson. ≤ 600k tam giác. `test_singularity_kyoto_sanctuary_real.py` xanh (sửa theo TDD khi đổi cấu trúc).

## Bước 1 — Nghiên cứu & khối dáng

- [x] Sao lưu bản AGY → `_archive\p_all\scratch\agy_e3_backup_2026-11-16\`
- [x] Soi concept từng vùng, lập danh mục 19 hạng mục (design §4)
- [x] Giải camera (az −46,1°, el 19,8°, 81,2 mm), kiểm chéo bằng nền hiên (96°)
- [x] `render_glb_preview_card.py` đọc `<stem>.camera.json` (TDD: `tests/test_preview_camera_sidecar.py` 5/5)
- [x] Bố cục chiếu ngược + khối dáng thô `blockout_v2.glb`, render qua hàng đợi (job #294), ảnh phủ concept
- [x] 🛑 **Mốc (a): trình anh ảnh khối dáng khớp camera + phủ concept** (anh duyệt khối dáng v4)

## Bước 2 — Đổ chi tiết (sau khi anh duyệt mốc a)

- [x] Module bản thật mới `singularity_kyoto_sanctuary_real_parts.py` (bố cục v4, giữ tên node test cần); `assemble_singularity_kyoto_sanctuary.py` gọi module mới
- [x] Bộ module chi tiết dùng chung: mái ngói hongawara (`_jp_roof_kit.py` 6/6 test: onigawara, ván diềm, mắt cáo hồi viền vàng, karahafu, mái chóp tháp) (hàng ngói lòng máng + ngói úp, đầu đao vểnh, nóc + onigawara), kết cấu gỗ (cột, xà, kèo, lan can), đá xếp có vát (ishigaki đa giác & khối chữ nhật), lát đá phiến
- [x] Texture Poly Haven + normal cục bộ (`japanese_stone_wall`, `mossy_stone_wall`, `grey_roof_tiles_02`, `mossy_cobblestone`, `brown_planks_03`, `fine_grained_wood`, `thatch_roof_angled`…)
- [x] TRELLIS.2 / Pixal3D qua hàng đợi cho hữu cơ: cây phong trên mỏm đá, 2 mỏm đồi, đá tảng (ảnh nền trắng cắt từ concept, giữ lưới dày)
- [x] Sửa test theo TDD (3 tōrō, bái điện quay +X, đáy −3,2) → xanh 11/11
- [x] Render so sánh HDRI + đèn chính, 3 vòng CMP, tự chấm 19 hạng mục (8 ✅ · 10 🟡 · 1 ❌), ghi ledger
- [ ] 🛑 **Mốc (b): trình anh CMP vòng chi tiết đầu + 4 góc chụp trong akunarch.exe** (đã có `CMP_detail_v1.png`, `QA4_detail_v1_*.png` — chờ anh duyệt)

## Bước 3 — Audit (sau khi anh duyệt mốc b)

- [ ] Kiểm toán độc lập test + số đo, ghi `walkthrough.md`
- [ ] Cổng 2 → anh quyết KTX2 + đẩy Selorson
