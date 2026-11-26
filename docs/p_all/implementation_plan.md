# Đợt `p_all` — 16 Đại Công Trình (32 `.glb` Bản Thật & Bản Cơ Khí) — Kế hoạch triển khai

> **Bước 1 (Claude, 2026-11-15):** xong. Hồ sơ thiết kế: [`wave1_design.md`](wave1_design.md) · [`wave2_design.md`](wave2_design.md) · [`wave3_design.md`](wave3_design.md) · [`wave4_design.md`](wave4_design.md). Nhật ký: [`ledger.md`](ledger.md).
> **Bước 2 (Antigravity `/swarm`):** 4 `builder-N` + 1 `gpu-qa` theo [`KICH_BAN_SWARM_16_CONG_TRINH.md`](../ops/KICH_BAN_SWARM_16_CONG_TRINH.md).
> **Bước 3 (Claude):** Audit, ghi `walkthrough.md`.
>
> **Ground truth:** `E:\Akunarch\concepts\great_houses_locked_3d\` (34 ảnh đã khoá). Không vẽ lại concept tổng thể.
> **Quy trình gốc:** `docs/ops/KINH_NGHIEM.md` mục 3, 10, 11 · `docs/ops/QUY_TRINH_BAN_CO_KHI.md` · mẫu P0 `docs/p0/eryndor_*_design.md`.

---

## 0. Khuôn chung cho cả 16 công trình (đọc 1 lần, áp mọi nơi)

### 0.1 Luật cứng

| # | Luật |
|---|---|
| L1 | Bám 1:1 cặp concept đã khoá. Thứ concept không có thì **không thêm**; thấy concept vẽ lỗi thì ghi `Ruling`, không tự sửa dáng. |
| L2 | **Không nhét đá phát sáng** ngoài những khối đã có trong concept. Khối phát sáng có sẵn trong concept: emission ≤ giới hạn ghi ở từng công trình. |
| L3 | **Không mái/vòm mở xòe như cánh hoa.** Sườn vòm, mái vảy đồng là chi tiết tĩnh. |
| L4 | **Chống spoil (Luật #5):** không tạc nhân vật, thần, vũ khí thần thoại, viên đá thức tỉnh, chữ tên nhân vật. Danh sách cấm riêng ghi ở từng công trình. |
| L5 | **Cấm KTX2** (`optimize_glb_runtime`) suốt Bước 2. Chỉ `.glb` JPEG. |
| L6 | GPU chỉ qua `gpu_enqueue`, chỉ `gpu-qa` được gọi. Builder chỉ chạy Blender dựng nháp CPU (không render). |
| L7 | Ngân sách: **bản thật ≤ 600k tam giác**, **bản cơ khí ≤ 900k**. |
| L8 | Nhập `.glb` TRELLIS: đặt `rotation_mode = 'XYZ'` **trước** khi xoay; mặt trước lúc nặn hướng **−Y**; chi tiết gắn lỗ tường thì khoét bằng `silhouette_opening`; bắt buộc `test_sculpts_face_outward`. |
| L9 | `kit.MODELS_OUT_DIR` đặt về thư mục xuất **trước** `init_blender_optix_scene()`. Thư mục tạm phải tự xoá. |
| L10 | Đường dẫn Windows trong Python luôn `r"..."`. |

### 0.2 File của từng công trình (`<s>` = slug gạch dưới, ví dụ `behadona_nilanda`)

| Loại | Đường dẫn | Chủ |
|---|---|---|
| Hàm dựng bản thật | `bin/scripts/monuments/<s>_parts.py` (các `build_*(ctx, parent)`) | builder |
| Script lắp bản thật | `bin/scripts/monuments/assemble_<s>.py` | builder |
| Test bản thật | `bin/scripts/monuments/tests/test_<s>_real.py` | builder |
| Đặc tả máy | `projects/<slug>/clockwork/<slug>.mechanism.json` | builder |
| Bộ phận cơ khí | `bin/scripts/clockwork/<s>_mechanism_parts.py` (`build(scene, root, mech, raw)`) | builder |
| Test cơ khí | `bin/scripts/clockwork/tests/test_<s>_mechanism.py`, `test_<s>_mechanism_glb.py` | builder |
| Ảnh tham chiếu & mesh nặn | `projects/<slug>/comfy/`, chép mesh chốt vào `projects/<slug>/parts/` (bản thật) và `projects/<slug>/clockwork/parts/` (bản cơ khí) | gpu-qa |
| Ảnh so sánh | `docs/p_all/screenshots/CMP_real_<s>_vN.png`, `CMP_mech_<s>_vN.png`, `QA4_<s>_{0,90,180,270}.png` | gpu-qa |

**File dùng chung, builder không sửa:** `_monument_builders.py`, `_aaa_monument_kit.py`, `clockwork/mechanism.py`, `gear_math.py`, `gear_kit_blender.py`, `assemble_mechanism_glb.py`, `eryndor_parts.py`.
**`bake_canonical_monument.py` → `SLUG_TO_SCRIPT`:** chỉ `gpu-qa` thêm dòng đăng ký (1 dòng/slug) khi builder bàn giao. Cần hàm mới trong thư viện chung thì ghi `Ruling` vào ledger, coordinator giao **1 worker** làm tuần tự.

### 0.3 Khối tim chuẩn `H` (mọi bản cơ khí)

Động cơ `mechanism.py` chỉ có **một loại nguồn: con lắc → bánh thoát**. Mọi bản cơ khí dùng khối tim giống P0:

```
con lắc (amplitude 8°) ⇄ neo ⇄ g_esc 20T (9°/nhịp)
  s_esc: g_e2 40T ─ăn─ g_t1 20T (18°/nhịp)
  s_t1 : g_t1b 16T [ly hợp 0–48] ─ăn─ bánh đầu của nhánh chính
```

- Idle 8 nhịp: chỉ `g_esc`, `g_e2`, `g_t1`, con lắc còn chạy (72° và 144°, trọn bước răng, trọn 5 nan) → `idle_seam_errors == []`.
- **Mọi bánh khác** nằm sau ly hợp `g_t1b` hoặc có ly hợp riêng `[a, b]` với `b ≤ 48`.
- Ly hợp chỉ đặt trên bánh nhận chuyển động **qua trục**.
- Bánh nào hiện ra ngoài mà chỉ "để quay" thì khai báo là `outputs` (mâm xoay, hoa thị…) để không bị `validate` coi là trang trí.
- Bánh xe nước, tua-bin gió, guồng: **là đầu ra** được đoàn bánh kéo (nhìn như đang được nước/gió đẩy). Ruling chung: động cơ không có nguồn nước/gió.
- **Chuyển động qua lại** (sóng, thuyền nhún, mái chèo, tay đòn): dùng `motions` với `by: "pendulum"` (sin chu kỳ 2 nhịp, tự liền trong idle). Không dùng cam cho sóng: `cam.lift` là răng cưa (nhấc dần rồi rơi), chỉ hợp búa gõ.
- `lead_screws.lift_mm`, `racks.travel_mm`, `hinges.max_deg` phải **bằng đúng** giá trị động học cuối cửa sổ ly hợp (`validate` kiểm ±0,1 mm / ±0,5°). Chỉnh bằng `pitch_mm`, số răng hoặc cửa sổ ly hợp; số trong hồ sơ là giá trị đích.
- Module `m` ghi ở từng công trình. Khoảng cách tâm = m·(z₁+z₂)/2, tính bằng Python, không tính nhẩm.

### 0.4 Dòng thời gian khung (1 nhịp = 0,5 s; `assemble` 48 nhịp = 24 s; `idle` 8 nhịp = 4 s)

| Nhịp | Khung chung |
|---|---|
| 0–10 | Bệ/khối chính trồi lên (`steps` translate) |
| 6–20 | Kiến trúc tầng trên trồi lên |
| 10–40 | Các nhánh bánh răng vào khớp so le (ly hợp) |
| 30–46 | Sự kiện riêng của công trình (vít me, cam, thanh răng, bản lề) |
| 46–48 | Mọi thứ dừng, tư thế cuối = tư thế idle |
| idle | Chỉ tim đập |

Từng công trình chỉ ghi phần khác khung.

### 0.5 Ảnh tham chiếu cho TRELLIS.2 (Antigravity `image-generator`, Cloud, 0 MB VRAM)

- Một chi tiết duy nhất, nhìn thẳng (orthographic front), nền **#FFFFFF**, không chữ, không bóng đổ, toàn bộ vật thể trong khung, bám 1:1 concept đã khoá (đưa crop concept làm tham chiếu).
- Khổ bội số 64: 768×1152 đứng · 640×1344 chóp · 1152×768 ngang · 1024×1024 vuông.
- Bản thật và bản cơ khí dùng chung mesh nặn nếu concept cơ khí giữ nguyên chi tiết đó (đổi vật liệu).
- gpu-qa xếp cả lô của một công trình vào hàng đợi một lượt; xem ảnh trước khi tin mesh. TRELLIS.2 int8 đỉnh 11,2 GB, ~1,5 phút/chi tiết.

### 0.6 Quy trình mỗi công trình (đúng `KINH_NGHIEM.md` mục 3)

1. Builder viết `<s>_parts.py` + test → dựng nháp CPU `_archive/p_all/scratch/<s>_real_vN.glb`.
2. gpu-qa: `render_preview_card` → `compose_compare.ps1` → `CMP_real_<s>_vN.png`; soát danh mục bộ phận; tối đa 3 vòng.
3. Đạt: gpu-qa đăng ký `SLUG_TO_SCRIPT`, chạy `assemble_glb`.
4. Builder viết test cơ khí (đỏ) → JSON (xanh) → `<s>_mechanism_parts.py` → nháp `assemble_mechanism_glb.py` (CPU, xem `[MECHANISM] … tam giác` và `[CẢNH BÁO idle]`).
5. gpu-qa: `render_preview_card` → `CMP_mech_<s>_vN.png` → `assemble_mechanism_glb` chính thức → `ui_open_project(slug, {stage3d:true, variant:'mechanism', seekSec:N})` chụp 3 mốc nhịp + nút "Xoay" 4 góc cho cả 2 bản.
6. Ghi ledger. **Không KTX2.**

---

## 1. Bảng phân công 4 Wave

| Wave | builder-1 | builder-2 | builder-3 | builder-4 |
|---|---|---|---|---|
| 1 | A1 `temple-of-zyberon` | A2 `eldarin-sanctuary-village` | A3 `behadona-nilanda` | A4 `crescent-ward-altar` |
| 2 | A5 `sky-sanctum-spire` | E1-B `eryndor-spiral-city` | E2 `singularity-nam-bo-forest` | E3 `singularity-kyoto-sanctuary` |
| 3 | E4-A `singularity-ganges-kalyan` | E4-B `singularity-mount-meru` | E5 `singularity-samos-olympus` | E6 `singularity-dun-scaith` |
| 4 | E7 `singularity-stonehenge-avalon` | E8-A `singularity-grey-ash-buffer` | E8-C `khu9-futuristic-laser-lab` | E8-B `khu9-underground-lab` |

**Phụ thuộc chéo (chỉ 2 chỗ):**
- **E8-B dùng bàn điều khiển laser của E8-C** (`khu9_futuristic_laser_lab_parts.build_laser_console(ctx, parent, scale)`, import chỉ-đọc). Wave 4 giao E8-C cho builder-3 **trước** E8-B; E8-B dựng khối giữ chỗ tới khi E8-C xong task Real Code.
- **E1-B import `eryndor_parts.py` (P0) chỉ-đọc** cho tháp đồng hồ.

Project đã có sẵn: `temple-of-zyberon`, `singularity-samos-olympus`, `singularity-stonehenge-avalon` (+ `avalon-mage-sanctum`). 13 slug còn lại Claude đã tạo ngày 2026-11-15 (id 1922–1934).

---

## 2. Checklist từng công trình

> Mỗi ô: **Real Code** = `<s>_parts.py` + `assemble_<s>.py` + test bản thật xanh + nháp CPU · **Sculpt Refs** = ảnh nền trắng + mesh TRELLIS.2 đã chép vào `parts/` · **Clockwork JSON & Code** = `validate == []`, `idle_seam_errors == []`, test đặc tả xanh, `<s>_mechanism_parts.py` · **GLB Assembly & 4-Angle QA** = `assemble_glb` + `assemble_mechanism_glb` qua hàng đợi, `CMP_*` + `QA4_*` 4 góc cả 2 bản, test `.glb` xanh (2 clip, góc ≤ 0,5°, tam giác trong ngân sách).

### Wave 1 — Akunalia 1 ([`wave1_design.md`](wave1_design.md))

- **A1 `temple-of-zyberon`** (m/px 0,045 · 42×42×24 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **A2 `eldarin-sanctuary-village`** (0,06 · 40×40×50 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **A3 `behadona-nilanda`** (0,04 · 36×36×30 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **A4 `crescent-ward-altar`** (0,042 · Ø44×20 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA

### Wave 2 — Akunalia 2 & Á Đông ([`wave2_design.md`](wave2_design.md))

- **A5 `sky-sanctum-spire`** (0,056 · 43×30×44 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E1-B `eryndor-spiral-city`** (0,089 · 64×64×48 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E2 `singularity-nam-bo-forest`** (0,05 · 44×34×32 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E3 `singularity-kyoto-sanctuary`** (0,03 · 28×28×22 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA

### Wave 3 — Ấn Độ, Hy Lạp, Celtic 1 ([`wave3_design.md`](wave3_design.md))

- **E4-A `singularity-ganges-kalyan`** (0,015 · 17×13×14 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E4-B `singularity-mount-meru`** (0,08 · 56×56×72 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E5 `singularity-samos-olympus`** (0,07 · lục giác Ø60×64 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E6 `singularity-dun-scaith`** (0,063 · 68×46×45 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA

### Wave 4 — Celtic 2 & Khu 9 ([`wave4_design.md`](wave4_design.md))

- **E7 `singularity-stonehenge-avalon`** (0,07 · Ø72×32 m · 3 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E8-A `singularity-grey-ash-buffer`** (0,1 · 70×70×52 m · 4 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E8-C `khu9-futuristic-laser-lab`** (0,0033 · 3,2×1,9×1,9 m · 2 ref) — **làm trước E8-B**
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA
- **E8-B `khu9-underground-lab`** (0,015 · 11×10×5 m · 2 ref)
  - [x] Real Code
  - [x] Sculpt Refs
  - [x] Clockwork JSON & Code
  - [x] GLB Assembly & 4-Angle QA

---

## 3. Điều kiện xong Bước 2 (gpu-qa ghi vào ledger)

- 16/16 × 4 ô checkbox đã tick, kèm đường dẫn file và số liệu (tam giác thật/cơ khí, số bánh, thời gian dựng).
- 32 `.glb` JPEG: `projects/<slug>/…glb` (thật) và `projects/<slug>/clockwork/<slug>_mechanism.glb`.
- Ảnh `CMP_real_*`, `CMP_mech_*`, `QA4_*` đủ trong `docs/p_all/screenshots/`.
- Mỗi công trình có mục "Chỗ còn lệch concept" trong ledger (nếu có).
- **Chưa chạy KTX2, chưa đẩy Selorson.** Báo anh "chờ anh duyệt Cổng 2".

## 3B. Bổ sung A1 `temple-of-zyberon` — chuỗi đỉnh v3 cho đền cũ + bỏ hết lư ([`zyberon_top_train_v3_design.md`](zyberon_top_train_v3_design.md))

> Anh duyệt Cổng 1 ngày 2026-11-16, Claude thi công xong cùng ngày (sơ đồ `screenshots/LAYOUT_zyberon_top_train_v3.png`). Chỉ CPU, không TRELLIS, không KTX2.

- [x] Viết test trước và thấy đỏ: sửa 3 file test theo mục 6 của thiết kế, chép test hình học vào `tests/test_temple_of_zyberon_top_train.py`
- [x] Bỏ lư ở bản thật (`BRAZIER_PLACEMENTS`, `ritual_braziers`, lư nóc 4 điện) → `test_temple_of_zyberon_real.py` xanh → `assemble_glb` + chụp 4 góc
- [x] Thay spec bằng `zyberon_top_train_v3.mechanism.draft.json` → `validate == []`, `idle_seam == []`, test hình học 4/4
- [x] Sửa `temple_of_zyberon_mechanism_parts.py` theo mục 3.3 (đền cũ, `DROP`, rãnh vành, vấu, con lăn, gối trục, đá phong ấn, vật liệu kim loại)
- [x] `assemble_mechanism_glb` → `test_temple_of_zyberon_mechanism_glb.py` xanh + `zyberon_top_train_v3_clash_check.py` báo 0 chạm
- [x] Ảnh `CMP_mech_temple_of_zyberon_v3.png` + `QA4_mech_temple_of_zyberon_legacy_{0,90,180,270}` + seek 4/17/23,5 s trong `akunarch.exe`

## 4. Ngoài phạm vi

KTX2 · đẩy Selorson · video intro · VN/cinema · ô thế giới mở · bổ sung canon Khu 9 / Thiên Không vào Co-Writer.
