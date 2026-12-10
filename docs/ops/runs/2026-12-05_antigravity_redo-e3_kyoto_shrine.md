# Nhật ký chạy phiên — Tinh chỉnh cục bộ E3 Đền Thần Đạo Ngoại Ô Kyoto (`singularity-kyoto-sanctuary`)

- **Ngày:** `2026-12-05`
- **Agent:** `Antigravity`
- **Chế độ:** `/lam-lai-cong-trinh e3_kyoto_shrine` — Chế độ A (Tinh chỉnh cục bộ chân gốc Cây Phong Đỏ bên phải sân chùa, đá rêu quang trắc bờ sông, đáy thuyền kín khô ráo & bến bậc đá – cầu gỗ lên xuống thuyền hợp lý; bảo toàn 100% toàn bộ kiến trúc và cảnh quan còn lại).

## 1. Chẩn đoán gốc rễ & Giải pháp kỹ thuật
1. **Xử lý dứt điểm gốc Cây Phong Đỏ kín 360° & 0 mảnh nhọn lòi lên phía sau:**
   - Cắt bỏ sạch bằng `bmesh` tấm phông nền trúc xanh dư phía sau cổ cây của phôi Pixal3D (`y > 9,32 m, z < 8,85 m`) và tỉa sạch răng cưa gấu váy (`maple_stretched_poly_count = 0`).
   - Đúc đặc lõi gò đá rêu `2-manifold` **`KY_maple_root_core`** (`z = 4,56 → 6,52 m`, `open_edges = 0`) + **`26` tảng đá núi granite – đá cuội `KY_maple_boulder_cluster`** + **`22` mạch rễ dẹt `KY_maple_surface_roots`** ôm tròn gọn sát quanh gốc cây phong `(6,28; 8,42)` (`r <= 2,6 m`, không kéo dài ra góc sau-phải sân trên; vòng sỏi cào Zen đồng bộ về `(6,28; 8,42)`).
2. **Vật liệu đá – địa y – rêu phong quang trắc thật (0 cảm giác sơn tam giác):**
   - Nướng bộ 3 vật liệu PBR RGB thật từ ảnh quét quang trắc Poly Haven (`KY3_stone_lichen`, `KY3_stone_lush_moss`, `KY3_moss_velvet` từ `mossy_rock` + `rock_face_03` + `aerial_grass_rock`), giữ nguyên sắc độ hạt granite xám phong hóa, đốm địa y trắng xám, viền đá ẩm sẫm màu và thảm rêu đa sắc độ liền khối trên từng tảng đá; hạ gọn `30` tảng đá bờ sông `KY_riverbank_boulders` dưới chân tường kè.
3. **Khắc phục triệt để thuyền bị tràn nước ("lủng đáy") & bổ sung lối bậc đá – cầu bến gỗ lên xuống thuyền:**
   - Dùng `mathutils.geometry.tessellate_polygon` khoét hõm rẽ nước `2-manifold` trên mặt trên `KY_river_water` khớp đúng mớn vỏ thuyền (`open_edges = 0`, `boat_water_inside_hull = 0`), đồng thời đóng kín tấm lót đáy phụ + 5 tấm ván sàn gỗ tuyết tùng khô ráo (`z_local = 0,205 m > Z_WATER`), đà sườn đáy, sàn mũi tam giác (`omote-ita`), bậc bước xuống lòng thuyền và sàn lái (`tomo-ita`).
   - Dựng **`KY_boat_landing_dock`** (`open_edges = 0`) gồm chiếu nghỉ đá nối liền sân dưới `KY_lower_plaza` (`z = 2,0 m`) hạ qua **6 bậc đá xanh `Gangi`** (`20,8 cm/bậc`, có gờ hộ lan đá rêu) xuống **cầu bến gỗ tuyết tùng `Funatsuki-sanbashi`** (`z = 0,76 m`, 5 cặp trụ gỗ đen đóng xuống đáy sông) chạy dọc chân tường kè `W4` tới sát mạn sàn mũi thuyền (khe bước `6 cm`), kèm cọc trụ gỗ **`KY_boat_mooring_pole`** quấn 3 vòng dây thừng neo võng tự nhiên từ cọc bích mũi thuyền khớp hướng dây trong ảnh concept gốc.

## 2. Kết quả kiểm định & Nghiệm thu
- **Đóng gói chính thức:** `job #1190` (`assemble_glb`, đã dời cầu đỏ giữa cổng Torii `BRIDGE_Y = -10,2` & đưa đèn đá trái khỏi bụi trúc về `(-9,05; -8,85)`) → `E:\Akunarch\projects\singularity-kyoto-sanctuary\clockwork\singularity-kyoto-sanctuary.glb` (`30,76 MB` JPEG+Draco, **`493.064` tam giác** `<= 600.000`).
- **Bộ test tự động hậu kiểm (`35/35` xanh 100%):**
  - `test_singularity_kyoto_sanctuary_real.py`: **`15/15` OK** (`10/10` khối đặc `open_edges = 0`, `maple_max_foot_z = 4,56 m`, `maple_360_gap_sectors == []`, `maple_stretched_poly_count == 0`, `boat_water_inside_hull == 0`, `prop_bvh_overlaps == []`).
  - `test_jp_roof_kit.py`: **`6/6` OK**.
  - `test_singularity_kyoto_sanctuary*.py` (Bản cơ khí): **`14/14` OK**.
- **Bộ ảnh đối chiếu & nghiệm thu:** Lưu tại `E:\Akunarch\docs\redo\e3_kyoto_shrine\screenshots\` (`CMP_final.png`, `CLOSEUP_final_boat_and_dock.png`, `CLOSEUP_final_stump_branches.png`, `CLOSEUP_final_rear_hollow_check.png`, `CLOSEUP_final_maple_front.png`, `QA4_final_{0,90,180,270}.png` & `QA4_final_sheet.png`).
- **Trạng thái:** **Anh đã duyệt chốt (`OK`)!** Đã dọn sạch `63` tệp nháp (`260,43 MB`) tại `E:\Akunarch\scratch\redo\e3_kyoto_shrine\` (chưa chạy `KTX2` theo quy tắc).
