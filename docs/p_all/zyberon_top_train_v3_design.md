# A1 `temple-of-zyberon` — Thiết kế lại chuỗi bánh răng đỉnh cho đền Zyberon cũ (v3) + bỏ toàn bộ lư

> Bước 1 (Claude, 2026-11-16). **Anh duyệt Cổng 1 cùng ngày (cả 3 câu: bỏ g_dome1/2, vành thay lan can + trục −135°, đền cũ sang kim loại); Claude thi công xong, xem ledger.**
> Sơ đồ: [`screenshots/LAYOUT_zyberon_top_train_v3.png`](screenshots/LAYOUT_zyberon_top_train_v3.png) (mặt bằng + mặt cắt, số đo thật).
> Đặc tả nháp đã kiểm: [`zyberon_top_train_v3.mechanism.draft.json`](zyberon_top_train_v3.mechanism.draft.json).
> Test mới: [`zyberon_top_train_v3_geometry_test.py`](zyberon_top_train_v3_geometry_test.py) · Kiểm va chạm: [`zyberon_top_train_v3_clash_check.py`](zyberon_top_train_v3_clash_check.py).

## 1. Vì sao phải làm lại

Đo bản thật đã lắp `legacy_temple_2026-11-11.glb` (tỷ lệ 1,156, tâm T3 `(1,2 ; 7,6)`, đặt từ z 11,0) và đối chiếu spec cơ khí hiện tại:

| # | Lỗi | Số đo |
|---|---|---|
| 1 | `g_ring` 120T (r 2,44, z 12,25), `g_trp`, `s_tr`, `s_tr0`, `s_ring` nằm trong bệ ngũ giác đặc của đền cũ | bệ r ≤ 5,15 m, z 11,0–12,35 |
| 2 | `s_dome1` (r 2,8, z 12,1→18,7) đâm xuyên diềm + trống vòm; `g_dome1/2` (z 18,5) nằm trong vòm vàng đóng kín | diềm/trống ngũ giác: cạnh trong r 1,95, z 15,82–16,63; vòm z 16,61–19,85 |
| 3 | `g_ring` (z 12,25) "ăn khớp" `g_dome1` (z 18,5): lệch mặt phẳng **6,25 m**. `validate()` chỉ đo khoảng cách tâm nên không bắt được | — |
| 4 | `g_ls` 12T m9 có chân răng r 42,8 mm, nhỏ hơn thân vít `ls_seal` r 75 mm (bánh nằm lọt trong vít) | — |
| 5 | `s_ls` trùng tâm và chồng lên `s_main` (z 10,2→12,55), `s_ring` cũng chồng lên `s_main` | — |
| 6 | Khối đá phong ấn của đền cũ là `sculpted_sealing_stone_monolith` (z 12,74–15,53, r ≤ 0,95). `ZY_sealing_stone` không còn | — |

Lỗi 3–5 đã có từ trước khi lắp đền cũ.

## 2. Bao đền cũ (vùng cấm, toạ độ trụ quanh tâm T3)

| z (m) | r lớn nhất (m) | Thành phần |
|---|---|---|
| 11,00–11,28 | 5,15 | bậc đá 0 (đỉnh góc ngũ giác ở 18°, 90°, 162°, −126°, −54°) |
| 11,28–11,56 | 4,85 | bậc 1, trụ đầu thang |
| 11,56–12,69 | 4,63 | bậc 2–4, trụ góc, má thang, mặt sàn điện z 12,35 |
| 12,46–15,76 | 3,50 | 5 cột hộ pháp tâm r 2,85 (r 2,20–3,50) ở 5 góc |
| 15,82–16,63 | 3,50 | diềm + trống vòm ngũ giác, cạnh trong r 1,95 |
| 16,61–19,85 | 3,75 | vòm vàng TRELLIS, mesh kín |
| 12,35–14,05 | 1,49 | bàn thờ, 5 cọc xích, 5 xích (đầu xích r 0,43 cắm vào khối đá) |

Thêm 2 vật cản ngoài đền: **núi Tabaoki lấn lên mặt T3** ở phương vị 24°–88°, sâu tới r 4,21 (z 11,2–11,7). **Má phải `ZY_stair_4`** lấn tới r 4,88 (z ≤ 11,50); nẹp vàng của má phải lấn tới r 5,07 (z ≤ 11,70).

Kết luận: phía trên sàn điện không còn chỗ cho bánh răng nếu không muốn xuyên cột/vòm. Vòm đóng kín theo luật L3, nên **chuỗi đỉnh dời xuống vành ngoài T3**, đúng vị trí lan can `ZY_t3_parapet`. Concept cơ khí cũng có một vành răng lớn ở chỗ này.

## 3. Thiết kế v3

### 3.1 Chuỗi truyền

```
s_main ─ g_mt 24T m40 (z 5,6, ẩn trong thân T2)
          → g_tr0 120T m40 (bánh trung gian, s_tr0 ở 2,88 m về −135°, ẩn)
          → g_tr 30T m40 (z 5,6) ═ trục đứng s_tr (r 5,88, −135°, z 5,45→11,62, LỘ THIÊN trên sàn T2)
          ═ g_trp 16T m60 (z 11,42, ly hợp [4,44]) → g_ring 180T m60 kiểu ring (z 11,42) → bộ phận tholos_ring
s_main ─ g_mv 96T m13 (z 10,0, ly hợp [30,40]) → g_vs1 12T m13 ═ g_vs2 120T m9 (z 10,55)
          → g_ls 36T m9 (z 10,55) ═ vít me ls_seal Ø150 bước 90, z 10,45→13,40 → nâng sculpted_sealing_stone_monolith 600 mm
```

### 3.2 Bảng thay đổi spec (`temple-of-zyberon.mechanism.json`)

| Mục | Cũ | Mới v3 |
|---|---|---|
| `s_main` | origin z 6800, dài 11500 (1,05→12,55) | origin z 5650, dài 9200 (1,05→**10,25**); `g_main` / `g_mb` / `g_mv` giữ cao độ tuyệt đối, đổi `z_mm` |
| `g_mt` | z 11,6 | **z 5,6** (`z_mm −50`) |
| `s_tr0` + `g_tr0` | (1,2 ; 6,24) z 11,8 · 44T | **(−0,8365 ; 5,5635)** z 5,3→5,9 · **120T** m40 |
| `g_tr0b` | 24T | **bỏ** (`g_tr0` vừa nhận vừa truyền) |
| `s_tr` + `g_tr` | (1,2 ; 4,88) z 11,45→12,65 · 44T | **(−2,9578 ; 3,4422)** z 5,45→11,62, r 70 · **30T** m40 z 5,6 |
| `g_trp` | m40 16T z 12,25 | **m60 16T dày 180**, z 11,42, ly hợp [4,44] |
| `s_ring` + `g_ring` | z 12,25 · m40 120T (r 2,4) | ống lồng ngắn r 110 quanh vít, z 11,34→11,50 · **m60 180T `ring`**: vành r 5,193→5,46, dày 160, z 11,34→11,50 |
| `s_dome1/2`, `g_dome1/2`, `out_dome1/2` | trong vòm | **bỏ** (vòm đóng kín, L3) |
| `s_vs1` | z 9,75→10,65 | z 9,9→10,7 |
| `g_vs2` | 144T z 10,35 | **120T** z 10,55 |
| `s_ls` + `g_ls` | z 10,2→12,6 · 12T | z **10,45→13,40** · **36T** z 10,55 (chân răng r 150,8 > vít r 75) |
| `ls_seal` | bước 25, dài 2200 | **bước 90**, dài 2950, nâng 600 (6,667 vòng × 90) |
| motion `tholos_ring` | pivot z 12250 | pivot z 11420 |
| step `step_tholos_ring` | `rotate_tholos_120T_ring_and_dome_cage_gears` | `rotate_t3_crown_ring_180T` |
| step `step_ignite` | nhịp 40–46 `ignite_braziers` | **bỏ** (không còn lư) |

Số bánh 45 → **43**. Kết quả:
- **Vành:** quay +25,6° trong nhịp 4–44, mép vành chạy được 2,4 m.
- **Đá phong ấn:** nâng 0 → 300 → 600 mm ở nhịp 30 / 35 / 40. Đỉnh đá lên tới 16,13, còn cách đáy vòm 0,48 m. Lúc nghỉ, đầu vít nằm trong lòng đá; khi đá nâng thì lộ đoạn ren 12,76→13,34.
- **Clip `idle`:** sau nhịp 48 chỉ khối tim chạy, giữ đúng chuẩn H.

### 3.3 Đổi trong `temple_of_zyberon_mechanism_parts.py`

1. `zp.build_tholos_and_seal(ctx, mon)` → `zp.build_legacy_temple(ctx, mon)`, gọi **sau** `build_sculpt_props`.
2. `DROP`: bỏ `"ZY_tholos_dome_shell"`, thêm `"ZY_t3_parapet"` (vành răng thay lan can).
3. **Rãnh vành `CW_ring_channel_cutter`:** khối vành khuyên r 5,10→5,56, z 11,29→11,65. Boolean DIFFERENCE (EXACT) rồi apply lên `ZY_mountain_mass`, `ZY_stair_4_cheek_R`, `ZY_stair_4_cheek_gold_R`, sau đó xoá cutter. Đã chạy thử: 0,2 s. Chỉ áp ở bản cơ khí.
4. `build_tholos_ring_carrier` viết lại: 12 vấu đồng chỉ góc trên mặt vành (r 5,23–5,43, z 11,50–11,60), quay theo `g_ring`. Bỏ dải vàng r 4,46–4,92 + 36 vấu + 8 mốc cũ vì chúng đâm vào bệ đền cũ.
5. **8 con lăn đỡ cố định** `CW_crown_roller_<az>`: r 5,33, Ø 0,22, z 11,13→11,32 (đứng trên gờ T3), ở các phương vị −170, −120, −45, −15, 5, 105, 135, 165. Các phương vị này đã tránh núi, thang và bánh `g_trp`.
6. `build_tholos_movement_frame`: bỏ `CW_dome_gear_bridge`. Thêm gối đỡ trục `s_tr` gồm:
   - đế đồng trên sàn T2 (z 8,0→8,3);
   - tay đỡ ngang từ thân T3 (r 5,5→5,88, z 10,5→10,7, dưới gờ 10,88).
7. `parts["seal_stone"] = _regroup(..., ["sculpted_sealing_stone_monolith"], root)`. Tìm theo tiền tố và assert duy nhất, vì importer có thể thêm hậu tố `.001`. 5 sợi xích đứng yên (đầu xích vẫn cắm trong đá khi nâng, đã kiểm).
8. **Đền cũ sang kim loại (L1, đề xuất):** gán lại vật liệu theo tên:

   | Vật liệu cũ | Vật liệu cơ khí |
   |---|---|
   | `zyberon_imperial_sandstone` | `basalt` |
   | `zyberon_volcanic_obsidian` | `marble_dark` |
   | `zyberon_antique_gold`, `zyberon_solar_clerestory` | `gold` |
   | `zyberon_sanctum_marble` | `well_stone` |

   Các chi tiết nặn `mat_hero_*` (vòm, cột, đá) giữ PBR gốc.

### 3.4 Bỏ toàn bộ lư (anh chốt 2026-11-16: "bỏ hết mọi lư")

Áp dụng cho **cả bản thật và bản cơ khí** (bản cơ khí dựng lại từ các hàm `build_*` của bản thật):

| Nhóm | Ở đâu | Cách bỏ |
|---|---|---|
| 20 lư `ZY_brazier_*` + `ZY_brazier_flame_*` (16 sân, 2 T1, 2 T2) | `build_sculpt_props`, `BRAZIER_PLACEMENTS` | bỏ khối dựng lư và hằng `BRAZIER_PLACEMENTS`; bỏ vòng gỡ 6 lư T3 trong `build_legacy_temple` |
| 5 lư đền cũ `ritual_braziers` (gồm đế, cổ, lư nặn) | `legacy_temple_2026-11-11.glb` | thêm `"ritual_braziers"` vào `LEGACY_DROP_ROOTS` |
| Lư lửa trên nóc 4 điện vuông | `build_fire_shrines`: `{sname}_altar`, `{sname}_flame` | bỏ 2 mảnh này, giữ mái và diềm |

- **9 mâm `CW_brazier_platter_*` của bản cơ khí vẫn giữ.** Đó là mâm đồng gắn tâm `g_c1..g_c9`, không phải lư. Bỏ đi thì 9 bánh sân thành bánh trang trí.
- Tên `brazier_platter_*` giữ nguyên để không phải đổi motion/output.
- Vật liệu `flame` không còn mảnh nào dùng. Bỏ khỏi `materials()` nếu exporter cảnh báo.
- File `parts/a1_bronze_brazier.glb` (cả bản `clockwork/parts/`) không còn dùng. Giữ trên đĩa, chờ anh quyết.

## 4. Đã kiểm chứng (2026-11-16, Claude, chỉ CPU, không GPU, không KTX2)

- `validate(draft) == []`, `idle_seam_errors == []`, 43 bánh.
- Test hình học mới `zyberon_top_train_v3_geometry_test.py`, 4 test:
  - **Spec hiện tại: đỏ 4/4, đúng lý do.** `g_ring`–`g_dome1` lệch 6.250 mm · `g_ls` chân răng 42,75 < vít · `s_main` chồng `s_ring` 600 mm · `s_tr0` lấn đền cũ.
  - **Bản nháp v3: xanh 4/4.**
- BVH overlap trên bản thật đã lắp đền cũ (`zyberon_top_train_v3_clash_check.py`):
  - Đối tượng kiểm: vành, 12 vấu, `g_trp`, `s_tr`, vít me, 8 con lăn, đá nâng 0,6 m.
  - Kết quả: **0 mảnh chạm** ngoài danh sách xuyên được phép (trục qua sàn/thân T2, vít qua trống T3 + bệ + bàn thờ, đá chạm đầu xích).
  - Phương vị +45° cho trục `s_tr` bị loại: bánh trung gian chạm `ZY_pentagon_wall_2_parapet_in`.

## 5. Rủi ro

- Ở 5 góc ngũ giác, vành chỉ cách đỉnh góc bậc 0 khoảng **4,3 cm** theo mặt bằng và **6 cm** theo chiều đứng. Dựng xong phải kiểm bằng `clash_check` trên `.glb` thật, không chỉ dựa vào khối bao.
- Khối đá nâng mà xích đứng yên nên xích bị kéo căng hơn. Ở góc 0°/90°, cần soát mắt xem có chỗ xích tách khỏi đá không.
- Vành m60 180T khoảng 5.000 điểm biên dạng, ước 20–30k tam giác. Ngân sách vẫn dư (bản cũ 15 MB, giới hạn ≤ 900k).

## 6. Test phải sửa khi thi công (TDD: sửa test trước, thấy đỏ rồi mới sửa mã)

- `tests/test_temple_of_zyberon_mechanism.py`:
  - Thay `test_tholos_ring_and_dome_cage_outputs` bằng `test_crown_ring_output`. Nội dung: `g_ring` 180T m60 kiểu `ring`; `g_dome1/2` không còn; danh sách output bỏ dome.
  - `test_seal_stone_lead_screw_lifts_600mm_on_30_40`: `pitch_mm` 25 → **90**.
- Chép `zyberon_top_train_v3_geometry_test.py` vào `bin/scripts/clockwork/tests/test_temple_of_zyberon_top_train.py`.
- `tests/test_temple_of_zyberon_mechanism_glb.py`:
  - Danh sách drop: bỏ `ZY_tholos_dome_shell`, thêm `ZY_t3_parapet`.
  - Thay kiểm `ZY_tholos_rib_*` bằng kiểm có `sculpted_imperial_golden_dome`, `sculpted_guardian_pillar_0..4`, `CW_ring_channel` đã apply (không còn node cutter).
  - `test_sculpts_face_outward`: 44 → **18** (6 thông + 3 + 3 cây + 6 cột đèn).
- `monuments/tests/test_temple_of_zyberon_real.py`:
  - `ZY_brazier_` 20 → **0**; `brazier_pedestal_base_` 5 → **0**.
  - Thêm assert không còn `ZY_fire_shrine_*_flame` / `_altar`.
  - Regex face-outward bỏ `brazier`.
