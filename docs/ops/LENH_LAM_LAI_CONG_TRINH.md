# Lệnh làm lại 1 công trình (mỗi cửa sổ = 1 nhà)

> **Cách nhanh (2026-11-29):** gõ `/lam-lai-cong-trinh <MÃ>` — skill ở `C:\Users\Admin\.claude\skills\lam-lai-cong-trinh\SKILL.md`, chạy trọn 1 lần (tự soi lỗi thay bước anh chỉ lỗi). Phần dưới là cách 2 lượt thủ công, giữ để tham khảo.

Khuôn này chép từ phiên đã làm được Kyoto ("E3 Kyoto v2 sửa sau phản hồi mốc (b)"). Phiên đó đạt vì 3 thứ:
1. Chạy bằng `/goal` → không dừng giữa chừng cho tới khi đủ điều kiện hoàn thành.
2. Danh sách lỗi **cụ thể, đánh số** (A1–A10): cái gì sai, bỏ cái gì, dựng lại thế nào — do anh nhìn ảnh chỉ ra.
3. Test viết trước (đỏ đúng lý do → xanh), render so concept qua hàng đợi GPU, tối đa 3 vòng, chụp 4 góc trong app thật.

Nên mỗi nhà chạy **2 lượt** (mỗi lượt nên mở cửa sổ mới, Claude đọc ledger là nối tiếp được): Lượt 1 dựng + so ảnh → anh nhìn, chỉ lỗi → Lượt 2 sửa theo danh sách lỗi (lặp lại Lượt 2 đến khi anh duyệt).

Bộ công cụ có sẵn (đường dẫn thật): `E:\Akunarch\_archive\p_all\scratch\e3\` — `camfit.py` (giải camera từ concept), `overlay.py` + `compose.py` (ảnh CMP/OVL), `qa4.mjs` + `tauri_window.ps1` (chụp 4 góc trong akunarch.exe, đã vá lỗi xoay/bung cửa sổ).

---

## Lượt 1 — dán vào cửa sổ mới (đổi `<MÃ>` và `<slug>`)

```
/goal <MÃ> bản thật — làm lại từ đầu cho khớp concept, theo đúng cách đã làm E3 Kyoto.
Đọc: E:\Akunarch\AGENTS.md; docs\ops\KINH_NGHIEM.md (mục 12 chuỗi raw r"..." đường dẫn Windows, mục 14 TRELLIS/Pixal3D); 5 dòng đầu docs\ops\NHAT_KY_TONG.md; mẫu chuẩn docs\e3_pilot\{implementation_plan.md, kyoto_v3_design.md, ledger.md}; module mẫu bin\scripts\monuments\singularity_kyoto_sanctuary_real_parts.py + tests\test_singularity_kyoto_sanctuary_real.py.
Concept: E:\Tools-3D\concepts\great_houses_locked_3d\concept_house_<MÃ>_real_hero.jpg. Bản cũ của nhà này (glb, script, docs\p_all) CHỈ để tham khảo — anh đã chê xấu, không tái dùng hình học xấu.
Việc:
1. Kiểm kê concept: liệt kê + đếm mọi hạng mục nhìn thấy (công trình, mái, cột, cầu thang, cây, đá, nước, lớp đất cắt sa bàn, màu vật liệu) → docs\redo\<MÃ>\design.md.
2. Giải camera từ concept bằng camfit.py → <stem>.camera.json. Dựng khối dáng, chiếu khung dây lên concept, chỉnh tới khi lệch nhỏ.
3. Đổ chi tiết trong module MỚI bin\scripts\monuments\<slug>_real_parts.py: khung kiến trúc + địa hình dựng bằng code đúng bố cục/cao độ/số lượng; Hunyuan3D/TRELLIS chỉ cho cấu kiện hữu cơ đơn lẻ (kín, manifold); địa hình là khối kín có đáy, mặt cắt sa bàn nhiều vỉa như Kyoto.
4. TDD: viết test trước cho số lượng hạng mục, vị trí chính, khối kín, không xuyên nhau — xem đỏ đúng lý do rồi mới dựng cho xanh.
5. Render qua GpuJobQueue (render_preview_card), ghép CMP + OVL bằng compose.py, tự chấm từng hạng mục ✅/🟡/❌ TRUNG THỰC, ghi ledger mỗi vòng (Ruling nếu lệch thiết kế). Tối đa 3 vòng.
6. assemble_glb chính thức + chụp 4 góc trong akunarch.exe bằng qa4.mjs → QA4_detail_v1.
Ràng buộc: ≤ 600k tam giác; không KTX2; không đẩy Selorson; chưa làm bản cơ khí; không commit git; không xoá bản cũ; không đụng nhà khác (cửa sổ khác đang làm song song); GPU qua hàng đợi, 1 job một lúc.
Điều kiện hoàn thành: docs\redo\<MÃ>\screenshots\{CMP_detail_v1.png, OVL_detail_v1.png, QA4_detail_v1_{0,90,180,270}.png + _sheet} có thật, test xanh, ledger docs\redo\<MÃ>\ledger.md ghi đủ + bảng tự chấm. Dừng báo anh nếu qua 3 vòng vẫn chưa giống concept.
```

## Sau Lượt 1 — anh nhìn ảnh, chỉ lỗi

Mở `CMP_detail_v1.png` (concept bên trái, bản dựng bên phải) + `QA4_detail_v1_sheet.png`. Nói thẳng cái gì sai, kiểu:
> "đồi sau là lưới rỗng đâm xuyên mái", "dải xanh ngoài sông là mặt cắt nước chứ không phải bờ cỏ", "tháp đứng trên bệ đá xây là sai, phải trên gò đất"

Claude trong cửa sổ đó sẽ đánh số thành bảng A1…An trong ledger, rồi anh dán Lượt 2.

## Lượt 2 — vòng sửa (lặp được: v2, v3…)

```
/goal <MÃ> bản thật — vòng sửa v<N> sau phản hồi anh. Đọc docs\redo\<MÃ>\ledger.md (bảng phản hồi A1–An), design.md, so concept với screenshots\{CMP_detail_v<N-1>.png, QA4_detail_v<N-1>_sheet.png}.
Sửa trong bin\scripts\monuments\<slug>_real_parts.py theo từng mục A1–An (bỏ gì, dựng lại gì).
TDD trước: mỗi mục sửa có test đỏ đúng lý do rồi mới dựng cho xanh; giữ nguyên test cũ.
Render CMP + OVL qua GpuJobQueue, tự chấm từng hạng mục, ghi ledger mỗi vòng. Xong thì assemble_glb chính thức + QA4_detail_v<N>.
Ràng buộc như Lượt 1. Điều kiện hoàn thành: CMP_detail_v<N>.png + OVL_detail_v<N>.png + QA4_detail_v<N>_{0,90,180,270}.png, test xanh, ledger đủ. Dừng báo anh nếu qua 3 vòng chưa giống.
```

## Khi anh duyệt bản thật

Làm bản cơ khí (`_clockwork_hero.jpg`) theo cùng 2 lượt. Duyệt xong cả 2 bản → Claude hỏi anh rồi mới xoá bản cũ của nhà đó (KHÔNG bao giờ xoá tháp Eryndor P0) và ghi `docs\ops\runs\` + `NHAT_KY_TONG.md`.

---

## 15 nhà cần làm lại (`<MÃ>`)

a1_zyberon_tabaoki_complex · a2_eldarin_sanctuary · a3_behadona_nilanda · a4_crescent_moon_sea · a5_sky_archipelago · e1_eryndor_spiral_city · e2_nambo_wild_cavern · e4a_kalyan_forge · e4b_meru_sanctuary · e5_olympus_samos · e6_dun_scaith · e7_stonehenge_avalon · e8_khu9_futuristic_laser_lab · e8_khu9_underground_lab · e8_post_apoc_america_khu9

`<slug>` = slug dự án trong app (xem cột trái Akunarch, vd `singularity-stonehenge-avalon` → module `singularity_stonehenge_avalon_real_parts.py`).

Đã đạt: e3_kyoto_shrine. Giữ nguyên: e1_eryndor (tháp P0).

## Model / effort

| Nhà | Model | Effort |
|---|---|---|
| Nhiều hạng mục: a1, a3, a4, e1 spiral, e6, e7, e8 post_apoc | Opus 5.5 | xhigh |
| Còn lại | Opus 5.5 | high |

Phiên Kyoto v2 chạy dài tới mức chạm giới hạn sử dụng → mỗi cửa sổ chỉ 1 lượt, xong lượt thì mở cửa sổ mới cho lượt sau (Claude đọc ledger là nối được). GPU 1 job một lúc → tối đa 2–3 cửa sổ song song.
