# Kịch Bản Tổng Lực: Chạy Hết 16 Đại Công Trình (`p_all` — 32 Mô Hình `.glb` Bản Thật & Bản Cơ Khí)

> **Mục tiêu:** Triển khai một mạch toàn bộ **16 cặp công trình còn lại** (ngoài `E1-A Tháp Eryndor` đã hoàn thành ở P0) từ bộ Concept đã khóa sổ tại `E:\Akunarch\concepts\great_houses_locked_3d\`.
> **Nguyên lý vận hành không nghẽn máy (`Factory Assembly Line`):**
> - **Bước 1 (`Claude` — 1 phiên duy nhất):** Nghiên cứu Canon và lập Đặc tả Kỹ thuật cô đọng cho cả 16 công trình vào `E:\Akunarch\docs\p_all\`.
> - **Bước 2 (`Antigravity` dùng `Orchestrator (Argon)` + `/swarm` — 1 phiên duy nhất chạy băng chuyền 4 Wave):**
>   + Dùng **4 Worker Xây dựng (`builder-1..4`)** cuốn chiếu viết code Blender + vẽ ảnh tách chi tiết nền trắng trên Cloud (`0 MB VRAM`) + viết đặc tả cơ khí `.mechanism.json` + unit test.
>   + Dùng **1 Worker Chuyên trách Hàng đợi GPU & Nghiệm thu (`gpu-qa`)** độc quyền điều phối `gpu_enqueue` (`TRELLIS.2`, `assemble_glb`, `assemble_mechanism_glb`) và chụp 4 góc xoay trên `akunarch.exe` (cổng `9241`), giúp 4 `builder` không bao giờ tranh chấp GPU hay đụng cổng app, làm xong công trình này là bốc ngay công trình tiếp theo cho tới hết 16/16.
> - **Bước 3 (`Claude` — 1 phiên duy nhất):** Chạy kiểm toán tự động cả 16 công trình và lập báo cáo nghiệm thu tổng vào `E:\Akunarch\docs\p_all\walkthrough.md`.

---

## 🟢 PROMPT 1 — Giao Cho `Claude` (Bước 1: Thiết Kế Đặc Tả Tổng Lực Cho Cả 16 Công Trình)

```text
Đọc E:\Akunarch\docs\ops\KINH_NGHIEM.md, E:\Akunarch\docs\ops\QUY_TRINH_BAN_CO_KHI.md và bảng ánh xạ 17 cặp Concept đã chốt khoá tại E:\Akunarch\concepts\great_houses_locked_3d\README_DA_CHOT_3D.md.

Anh muốn chạy tổng lực toàn bộ 16 cặp công trình còn lại (trừ E1-A Tháp Eryndor đã xong ở P0) trong một đợt lớn duy nhất đặt tại E:\Akunarch\docs\p_all\. Em thực hiện BƯỚC 1 (thuần CPU/Text, không chạy job GPU, viết súc tích chuẩn kỹ thuật để tiết kiệm Quota):

1. Khảo sát nhanh Canon từ Co-Writer (chế độ RO) và đọc 16 cặp ảnh *_real_hero.jpg + *_clockwork_hero.jpg trong E:\Akunarch\concepts\great_houses_locked_3d\ của 16 công trình:
   - Nhóm Wave 1 (Akunalia 1): A1 (temple-of-zyberon), A2 (eldarin-sanctuary-village), A3 (behadona-nilanda), A4 (crescent-ward-altar).
   - Nhóm Wave 2 (Akunalia 2 & Á Đông): A5 (sky-sanctum-spire), E1-B (eryndor-spiral-city), E2 (singularity-nam-bo-forest), E3 (singularity-kyoto-sanctuary).
   - Nhóm Wave 3 (Ấn Độ & Hy Lạp & Celtic 1): E4-A (singularity-ganges-kalyan), E4-B (singularity-mount-meru), E5 (singularity-samos-olympus), E6 (singularity-dun-scaith).
   - Nhóm Wave 4 (Celtic 2 & Khu 9 Hậu Tận Thế): E7 (singularity-stonehenge-avalon), E8-A (singularity-grey-ash-buffer), E8-B (khu9-underground-lab), E8-C (khu9-futuristic-laser-lab).

2. Khởi tạo đủ 16 project slug trong Akunarch (nếu slug nào chưa tạo) và lập hồ sơ thiết kế tại E:\Akunarch\docs\p_all\:
   - Tạo 4 file thiết kế theo 4 Wave: wave1_design.md, wave2_design.md, wave3_design.md, wave4_design.md. Trong mỗi file, đặc tả rõ cho từng công trình:
     + Kích thước bao (m), tỷ lệ m/px, bảng danh mục bộ phận dựng bằng Code Blender (_aaa_monument_kit.py / _monument_builders.py).
     + Danh sách tối đa 2–4 chi tiết điêu khắc/hữu cơ đắt giá nhất cần Antigravity vẽ ảnh tách nền trắng (#FFFFFF) để đúc bằng TRELLIS.2.
     + Bảng Giữ/Bỏ/Thêm và sơ đồ chuỗi truyền động Bản Cơ Khí (1 nguồn động lực -> đoàn bánh răng thân khai -> đầu ra cam/trục vít/thanh răng, 0 bánh răng trang trí, vòng lặp idle 8 nhịp liền mạch).
   - Tạo E:\Akunarch\docs\p_all\implementation_plan.md chia rõ 16 công trình theo 4 Wave (có checkbox cho từng công trình: [ ] Real Code, [ ] Sculpt Refs, [ ] Clockwork JSON & Code, [ ] GLB Assembly & 4-Angle QA).
   - Tạo E:\Akunarch\docs\p_all\ledger.md ghi nhận hoàn tất Bước 1.
Xong báo anh ngay để anh chuyển sang Bước 2 cho Swarm của Antigravity chạy một mạch.
```

---

## 🔵 PROMPT 2 — Giao Cho `Antigravity` (Chọn Model `Orchestrator (Argon)` + Dán Lệnh `/swarm`)

```text
/swarm Đọc E:\Selorson-Ecosystem\playbooks\AKUNARCH_3D_PIPELINE.md, E:\Akunarch\docs\ops\KINH_NGHIEM.md, E:\Akunarch\docs\ops\QUY_TRINH_BAN_CO_KHI.md, E:\Akunarch\concepts\great_houses_locked_3d\README_DA_CHOT_3D.md và kế hoạch tổng lực tại E:\Akunarch\docs\p_all\implementation_plan.md (cùng wave1..4_design.md).

Anh giao em điều phối Swarm chạy BƯỚC 2 (Thi công hoàn chỉnh cả 16 Đại Công Trình = 32 file .glb Bản Thật & Bản Cơ Khí) theo mô hình Băng Chuyền Nhà Máy (Rolling Wave Pipeline) không ngừng nghỉ cho tới khi hoàn thành 16/16 công trình:

1. KIẾN TRÚC ĐỘI HÌNH SWARM TINH NHUỆ (5 Worker cố định, tái sử dụng cuốn chiếu qua 4 Wave):
   - Đặt tên swarm: "Akunarch 16 Great Houses 3D Pipeline".
   - Tạo 4 Worker Xây dựng: builder-1, builder-2, builder-3, builder-4 (chạy trên model kế thừa của Coordinator hoặc gemini-4-argon-high) và 1 Worker Kiểm định & Điều phối GPU: gpu-qa ( kèm monitor nếu có skill swarm_monitor).
   - NGUYÊN TẮC CHỐNG ĐỤNG ĐỘ 100%:
     + Ở mỗi thời điểm, mỗi builder-N chỉ phụ trách đúng 1 công trình (<slug>), chỉ tạo/sửa file của đúng <slug> đó (bin/scripts/monuments/<slug>_parts.py, bin/scripts/clockwork/<slug>_mechanism_parts.py, projects/<slug>/clockwork/<slug>.mechanism.json, tests/test_<slug>_*.py).
     + Các builder-1..4 TUYỆT ĐỐI KHÔNG tự mở akunarch.exe hay tranh nhau bấm chụp màn hình.
     + Chỉ duy nhất worker @gpu-qa được quyền điều phối đẩy hàng đợi gpu_enqueue (TRELLIS.2, assemble_glb, assemble_mechanism_glb, render_preview_card), mở akunarch.exe (cổng CDP 9241) chụp ảnh nghiệm thu 4 góc xoay, ghép compose_compare.ps1 (CMP_real_*.png & CMP_mech_*.png) và ghi vào E:\Akunarch\docs\p_all\ledger.md.

2. LUỒNG BĂNG CHUYỀN CUỐN CHIẾU 4 WAVE (16 CÔNG TRÌNH):
   - Wave 1: builder-1 nhận A1 (temple-of-zyberon), builder-2 nhận A2 (eldarin-sanctuary-village), builder-3 nhận A3 (behadona-nilanda), builder-4 nhận A4 (crescent-ward-altar).
   - Wave 2: A5 (sky-sanctum-spire), E1-B (eryndor-spiral-city), E2 (singularity-nam-bo-forest), E3 (singularity-kyoto-sanctuary).
   - Wave 3: E4-A (singularity-ganges-kalyan), E4-B (singularity-mount-meru), E5 (singularity-samos-olympus), E6 (singularity-dun-scaith).
   - Wave 4: builder-1 nhận E7 (singularity-stonehenge-avalon), builder-2 nhận E8-A (singularity-grey-ash-buffer), builder-3 nhận E8-C (khu9-futuristic-laser-lab — BẮT BUỘC LÀM TRƯỚC E8-B), builder-4 nhận E8-B (khu9-underground-lab — import chỉ-đọc bàn điều khiển laser từ E8-C).
   - Ngay khi một builder-N hoàn thành phần code CPU + ảnh tách chi tiết nền trắng (#FFFFFF) của công trình hiện tại và bàn giao cho @gpu-qa trên board, Coordinator lập tức giao ngay công trình tiếp theo cho builder-N đó làm luôn mà không ngồi chờ GPU!

3. RÀNG BUỘC KỸ THUẬT & QUYẾT ĐỊNH ĐÃ CHỐT CỦA TÁC GIẢ (BẮT BUỘC TUÂN THỦ):
   - Đọc và áp dụng nghiêm ngặt Mục 0 (Khuôn chung L1–L10, Khối tim H chuẩn P0: con lắc -> g_esc 20T -> g_e2 40T -> g_t1 20T -> g_t1b 16T ly hợp 0–48) trong E:\Akunarch\docs\p_all\implementation_plan.md.
   - Guồng nước, bánh xe nước, tua-bin gió khai báo làm đầu ra (outputs) được đoàn bánh răng kéo quay; chuyển động qua lại (sóng, thuyền nhún, mái chèo) dùng motions by: "pendulum" để vòng lặp idle 8 nhịp liền mạch 100%.
   - File dùng chung (_monument_builders.py, _aaa_monument_kit.py, mechanism.py, gear_math.py, gear_kit_blender.py, assemble_mechanism_glb.py, eryndor_parts.py): các builder TUYỆT ĐỐI KHÔNG tự sửa. Riêng bảng SLUG_TO_SCRIPT trong bake_canonical_monument.py: chỉ duy nhất @gpu-qa được thêm dòng đăng ký khi builder bàn giao.
   - 3 Quyết định Tác giả đã khoá cứng:
     (a) A1 (temple-of-zyberon): KHÔNG khắc chữ Vương (王), bám đúng 100% concept.
     (b) E6 (singularity-dun-scaith): BẮT BUỘC GIỮ ngọn giáo đỏ (Gáe Bulg) và dải xoáy xanh tím giữa sân lễ đài (để quay phim), đồng thời dựng đúng 2 hốc bánh răng chữ nhật có cánh cửa chớp thép mở sang 2 bên + vòng cổ ngữ xanh tím như bản chốt v10.
     (c) Khu 9 & Thiên Không: Đã được bổ sung vào Co-Writer (#596 Quần Đảo Bay Thiên Không & #597 Pháo Đài Khoa Học Khu 9) và gắn đủ cowriter_entity_id cho cả 16/16 project trong Akunarch.
   - Các chi tiết chạm trổ/hữu cơ dùng image-generator subagent vẽ ảnh tách chi tiết nền trắng (#FFFFFF, nhìn thẳng trực diện) -> giao @gpu-qa đẩy qua TRELLIS.2 đúc .glb PBR -> gắn vào khung Blender (bắt buộc đặt rotation_mode = 'XYZ' trước khi xoay, khoét tường bằng silhouette_opening, kiểm bằng test_sculpts_face_outward).
   - Bản Cơ Khí phải pass 100% validate == [] (0 bánh răng trang trí), idle_seam_errors == [], sai số góc ≤ 0.5°, có đủ 2 clip animation (assemble 24s & idle 4s), ngân sách tam giác Bản thật ≤ 600k / Bản cơ khí ≤ 900k.
   - CẤM TUYỆT ĐỐI chạy nén KTX2 (optimize_glb_runtime) và CẤM đẩy sang Selorson trong suốt Bước 2.
   - Sau mỗi công trình, @gpu-qa tick checkbox trong implementation_plan.md và ghi đầy đủ số liệu (tam giác, số bánh răng, thời gian dựng, đường dẫn CMP_* & QA4_*) vào E:\Akunarch\docs\p_all\ledger.md.
   - Nếu bất kỳ worker nào báo hết Quota model hiện tại, Coordinator tự động dùng swarm(action:"model") chuyển worker đó sang gemini-4-carbon-high hoặc gemini-4-hydrogen-high để chạy tiếp không đứt quãng.
```

---

## 🟣 PROMPT 3 — Giao Cho `Claude` (Bước 3: Audit Nghiệm Thu Tổng Thể Cả 16 Công Trình)

```text
Đọc E:\Akunarch\docs\ops\KINH_NGHIEM.md, E:\Akunarch\docs\p_all\implementation_plan.md và E:\Akunarch\docs\p_all\ledger.md.

Swarm của Antigravity đã hoàn thành Bước 2 cho chiến dịch 16 Đại Công Trình (p_all). Em thực hiện BƯỚC 3 (Final Audit & QA độc lập):
1. Chạy toàn bộ bộ test tự động của cả 16 công trình (validate == [], idle_seam_errors == [], test_sculpts_face_outward, kiểm tra số tam giác ≤ 900k và 2 clip animation trong cả 32 file .glb).
2. Kiểm tra đối chiếu toàn bộ ảnh CMP_real_*.png, CMP_mech_*.png và ảnh chụp 4 góc xoay từ akunarch.exe trong E:\Akunarch\docs\p_all\screenshots\ so với 16 cặp Concept gốc tại E:\Akunarch\concepts\great_houses_locked_3d\.
3. Lập báo cáo tổng duyệt đầy đủ cho cả 16 công trình vào E:\Akunarch\docs\p_all\walkthrough.md, cập nhật NHAT_KY_TONG.md, dọn file nháp tạm theo Mục 8 KINH_NGHIEM.md và trình anh duyệt Cổng Duyệt 2.
4. Nhớ kỷ luật sắt: TUYỆT ĐỐI KHÔNG tự chạy nén KTX2 (optimize_glb_runtime) hay đẩy sang Selorson khi anh chưa xem báo cáo và chưa chỉ định công trình nào được nén KTX2.
```
