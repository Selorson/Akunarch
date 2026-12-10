# Đợt đúc TRELLIS.2 cho các công trình còn lại (2026-12-03, Claude)

Đúc trên Colab qua Trạm Mây của Akunarch (`comfy_workflow` trellis2, nhánh Pixal3D `316.value=false`, target remote). Máy nhà 0 GPU. **Không dựng nhà, không Gắn vào `parts/`, không KTX2.** Kết quả để "chờ duyệt" trong `projects\<slug>\comfy\`.

- Phạm vi: 17 cặp concept trong `concepts\great_houses_locked_3d\`, trừ `e1_eryndor` (P0), `e3_kyoto_shrine` (đã đạt); `a2_eldarin_sanctuary` chỉ bản cơ khí.
- Ảnh vào: `scratch\redo\<mã>\trellis_in\<món>.png` (cắt từ concept, nền trắng, vuông 1024, lề 15%; BiRefNet của workflow tự tách nền).
- Cách cắt: `scratch\redo\_trellis_batch\crop_all.py` + `items.json` (khung + mặt nạ đa giác) → chạy lại là ra y hệt.
- Sheet ảnh cắt: [`trellis_batch_sheet.png`](trellis_batch_sheet.png) (số thứ tự trùng bảng dưới).

## Tiêu chí chọn món
Một món được đúc bằng TRELLIS khi đủ **cả 3**:
1. **Code Blender không nặn nổi** cho đẹp: hữu cơ (tán lá xù, thân rễ xoắn, tượng người, chạm trổ dày, đá phân lớp có rêu).
2. **Nhìn rõ ở cỡ sa bàn**: là điểm nhấn hoặc lặp nhiều lần (1 mảnh dùng nhiều chỗ). Món cao dưới ~60 px trên concept thì người xem không phân biệt được với bản code.
3. **Ảnh cắt đủ sạch**: có đường viền riêng, không bị vật khác che nhiều, đủ điểm ảnh. Không đạt thì nhờ Antigravity vẽ lại nền trắng (🎨) chứ không đúc bừa.

## Bảng món

✅ đúc lượt này · 🎨 món cần có nhưng ảnh cắt không đủ dùng → nhờ Antigravity vẽ lại nền trắng (ảnh cắt chỉ làm tham chiếu khoá dáng), đúc lượt sau.

| # | Mã | Bản | Món | Ảnh (`scratch\redo\…`) | Vì sao không dựng bằng code | Đúc |
|---|---|---|---|---|---|---|
| 01 | a1_zyberon_tabaoki_complex | thật | Cây thu lá vàng (mọi cây vàng, cả bản cơ khí) | `a1_zyberon_tabaoki_complex\trellis_in\cay_thu_vang.png` | Tán xù nhiều chùm, cành lộ; code ra "cây kẹo bông" thưa lá (lỗi anh từng bắt). Lặp ~5 chỗ | ✅ |
| 02 | a1_zyberon_tabaoki_complex | thật | Tùng phủ tuyết (cả cụm tùng tuyết) | `…\cay_tung_tuyet.png` | Tầng tán dẹt kiểu bonsai, tuyết đọng từng chùm. Lặp ~6 chỗ | ✅ |
| 03 | a2_eldarin_sanctuary | cơ khí | Cây bánh răng: thân dây bạc xoắn, rễ trùm trống, lá bánh răng + pha lê | `a2_eldarin_sanctuary\trellis_in\cay_banh_rang.png` | Thân rễ bện hữu cơ, điểm nhấn trung tâm | ✅ |
| 04 | a3_behadona_nilanda | thật (cắt từ ảnh cơ khí) | Phong đỏ (cả rừng phong 2 bản + cây đỏ A1) | `a3_behadona_nilanda\trellis_in\cay_phong_do.png` | Tán phong nhiều lớp; ảnh bản thật bị mái chùa che, bên cơ khí cây đứng riêng (giống hệt). Lặp >10 chỗ | ✅ |
| 05 | a3_behadona_nilanda | thật | Thuyền mui đầu rồng | `…\thuyen_dau_rong.png` | Mũi rồng chạm cong; nằm giữa khung hình, cỡ lớn | ✅ |
| 06 | a4_crescent_moon_sea | thật | Bia đá khắc trăng lưỡi liềm (cả bản cơ khí) | `a4_crescent_moon_sea\trellis_in\bia_trang_nguyet.png` | Khung bia chạm cuộn lá + trăng nổi, điểm nhấn chính. Góc phải dưới bị sừng che, phải soát lưới | ✅ |
| 07 | a5_sky_archipelago | thật | Đảo đá bay nhỏ + bonsai (3 đảo; bản cơ khí đổi vật liệu) | `a5_sky_archipelago\trellis_in\dao_bay_bonsai.png` | Vách đá phân lớp + rêu + bonsai; mảnh cầu, mây dính vào sẽ cắt khi nhập | ✅ |
| 08 | e2_nambo_wild_cavern | thật | Đại thụ dầu rái, rễ bạnh | `e2_nambo_wild_cavern\trellis_in\dai_thu_dau_rai.png` | Rễ bạnh vè + tán nhiệt đới, điểm nhấn chính. Có vách đá sau lưng, đo bao ngay | ✅ |
| 09 | e2_nambo_wild_cavern | thật | Cây rừng nhiệt đới thân mảnh (lặp cho dải tán rừng trên vách) | `…\cay_rung_vach.png` | Dải tán rừng chiếm ~¼ concept, code lá thẻ sẽ thưa. **Ảnh cắt 92×132 px, dính sườn đồi rêu** | 🎨 |
| 10 | e2_nambo_wild_cavern | cơ khí | Đại thụ bọc thép tán xanh | `…\dai_thu_boc_thep.png` | Tấm thép tán đinh bám theo dáng rễ hữu cơ; đổi vật liệu bản thật không ra được | ✅ |
| 11 | e4a_kalyan_forge | thật | Cây me cổ thụ (bản cơ khí dùng lại + vật liệu đồng tán đinh, đế bánh răng code) | `e4a_kalyan_forge\trellis_in\cay_me.png` | Thân xoắn cổ thụ, trung tâm công trình. **Concept cắt mất ngọn tán, mái tranh che nửa dưới tán** | 🎨 |
| 12 | e4b_meru_sanctuary | thật | Chóp shikhara chính (mọi chóp lớn; bản cơ khí đổi đồng thau) | `e4b_meru_sanctuary\trellis_in\thap_shikhara_chinh.png` | Chóp tháp chạm trổ dày đặc, múi cong. Lặp ~8 chỗ | ✅ |
| 13 | e4b_meru_sanctuary | thật | Điện shikhara nhỏ có hiên (các đền nhỏ) | `…\dien_shikhara_nho.png` | Chạm trổ toàn thân; dính tuyết nền, bỏ mảng đất khi nhập | ✅ |
| 14 | e5_olympus_samos | thật | Cổ thụ hoa tím trên bệ đá | `e5_olympus_samos\trellis_in\co_thu_hoa_tim.png` | Thân bạc xoắn + tán chùm hoa + bệ chạm | ✅ |
| 15 | e5_olympus_samos | thật | Tượng thần vàng (1 mẫu cho cả 3 tượng: 2 tượng bậc thềm + tượng hồ phun nước, cả bản cơ khí) | `…\tuong_than_cam_truong.png` | Tượng người. **Ảnh cắt 46×74 px, mờ** | 🎨 |
| 16 | e5_olympus_samos | cơ khí | Cổ thụ hoa tím thân bạc trong bồn văn Hy Lạp | `…\co_thu_hoa_tim_bac.png` | Thân bạc bện + bồn đồng, khác hẳn bản thật | ✅ |
| 17 | e7_stonehenge_avalon | thật | Đại thụ sồi Avalon, rễ ôm đền pha lê | `e7_stonehenge_avalon\trellis_in\dai_thu_soi.png` | Thân sồi u bướu + rễ trải, trung tâm. Ảnh có lớp kính vòm + cự thạch, có thể dính đền pha lê | ✅ |
| 18 | e7_stonehenge_avalon | cơ khí | Đại thụ sồi đồng lá xanh ngọc | `…\dai_thu_soi_dong.png` | Như trên, thân đồng chạm xoáy | ✅ |
| 19 | e8_khu9_underground_lab | thật | Găng tay cơ khí trên giá (cả bản cơ khí) | `e8_khu9_underground_lab\trellis_in\gang_tay_co_khi.png` | Bàn tay nhiều đốt bọc giáp, vật trung tâm của phòng | ✅ |
| 20 | e8_khu9_futuristic_laser_lab | thật | Đôi găng da (cả bản cơ khí) | `e8_khu9_futuristic_laser_lab\trellis_in\doi_gang_tay.png` | Da nhăn, ngón cong; cảnh cận nên thấy rõ | ✅ |

**Tổng:** 17 món ✅ đúc lượt này · 3 món 🎨 (cây me E4a, cây rừng E2, tượng thần E5) chờ Antigravity vẽ lại.

## Đã xét và để code dựng (không đúc)

| Món | Lý do |
|---|---|
| Thông tuyết E1 thành phố xoáy ốc, thông A4, thông đồng thau A4/E1 cơ khí | Cây lá kim nhỏ (≤ 60 px), dáng nón đều: code tầng nón + tuyết đỉnh đủ đẹp, rẻ tam giác khi lặp hàng chục cây |
| Thuyền Viking E6 | Chỉ ~90 px; thân + buồm sọc + mũi cong code được, ảnh cắt lẫn sóng biển dễ ra rác |
| Phù điêu trán tường E5 | Phẳng, ảnh 166×48 px: dùng chính ảnh cắt làm texture + normal map trên mặt tam giác code |
| Tượng nữ thần + tượng hồ phun nước E5 | Dùng chung mẫu tượng #15 (cỡ nhỏ, người xem không phân biệt) |
| Cây me bọc đồng E4a | Dùng lại lưới #11, đổi vật liệu đồng + đai tán đinh; đế bánh răng code |
| Bụi môn, dương xỉ, hoa tím E2 | Chìm trong nền rừng, không có viền riêng: code lá thẻ (lá tim, lá lược) |
| Cây bụi E7, phong đỏ A1 | Bị kính vòm / cây khác che; A1 dùng phong #04 |
| Núi tuyết E4b, vách đá E2/E5/A4, đảo lớn A5, cột bazan E6, cự thạch E7 | Địa hình/khối đá lớn: dựng theo cách A2 (vạch vùng trên concept + chiếu ngược); TRELLIS ra tấm dẹt với địa hình (KINH_NGHIEM §14) |
| Đền, chùa, lâu đài, bánh răng, lò rèn, nhà tranh, xe lửa, cầu, thuyền mui A3 cơ khí, phi thuyền A5 | Kiến trúc/cơ khí: code đúng kích thước, ăn khớp |
| E8 phế tích hậu tận thế (2 bản) | Không có món hữu cơ đáng đúc |

## Rủi ro đã biết (soát ngay sau khi đúc)
- Pixal3D dựng lưới trong khung camera → mặt đất dốc ~20–26°, khi nhập phải bỏ mảng đất thừa + xoay bù (E3: −22°).
- Mặt khuất có thể ra trắng nhợt (ảnh nền trắng) → soát 4 góc.
- Ảnh có nền rối (#06 sừng che, #07 cầu + mây, #08 vách đá, #17/#18 kính vòm + đền pha lê): đo bao `.glb` ngay, lệch thì làm mặt nạ tay rồi đúc lại.

## Ước tính (bảng đo thật L4 @ 2,33 CU/giờ: nạp 1,05 phút, 2,49 phút/mảnh)

| Lượt | Số mảnh | Phút | CU |
|---|---|---|---|
| 17 món ✅ | 17 | 1,05 + 17 × 2,49 ≈ **43,4** | ≈ **1,69** |
| 3 món 🎨 (sau khi có ảnh vẽ lại) | 3 | ≈ 8,5 | ≈ 0,33 |

Trần chi mặc định Trạm Mây = 2,0 CU/lượt → 17 món lọt trong 1 lượt.

## Kết quả thật (Bước C, 2026-12-03, Claude)

**Lượt chạy:** L4 hết máy (Google trả 503) 2 vòng → nhận **G4** lúc 15:22:02 (anh duyệt chạy G4). Drive: link 15:22:13 → anh bấm Cho phép → tệp báo 15:23:26 → `Credentials propagated` → gắn Drive 15:23:40 (bản sửa Bước B chạy đúng). Nạp model xong, trạm sẵn sàng 15:25:26. Đúc 17 món 15:25:26 → 15:46:53 (**21,5 phút**, trung bình **76 giây/món** kể cả tải `.glb` 45–83 MB về máy). Trả máy G4 15:47:05.
**CU thật:** số dư 995,93 → 990,93 = **5,00 CU** (G4 tính **12,35 CU/giờ** theo Colab, không phải 5,36 như bảng cũ; giữ máy ~25 phút). Anh nâng trần 2 → 5 CU giữa chừng. Nếu có L4 thì ước tính chỉ 1,68 CU.
**Ảnh từng món:** `scratch\redo\_trellis_batch\renders\` (dựng CPU, ẩn card); sheet theo nhà + tổng: [`trellis_results/`](trellis_results/all_trellis_sheet.png).
**Đánh giá:** ✅ dùng được (cắt mảng đất/mảnh dính khi nhập) · 🟡 dùng được nhưng phải sửa · ❌ hỏng, cần ảnh vẽ lại nền trắng rồi đúc lại. Tất cả ~700k tam giác: khi nhập phải giảm lưới; lưới nằm trong khung camera (nghiêng), phải xoay bù như E3.

| # | Món | `.glb` (`projects\<slug>\comfy\`) | Bao x·y·z (đv) | Thời gian | Đánh giá |
|---|---|---|---|---|---|
| 01 | Cây thu vàng A1 | `temple-of-zyberon\…\trellis_cay_thu_vang_3d_ComfyUI_00001.glb` | 0,90·0,94·**0,24** | 51 s | ❌ tấm dẹt (dày ¼ bề ngang) |
| 02 | Tùng tuyết A1 | `temple-of-zyberon\…\trellis_cay_tung_tuyet_3d_ComfyUI_00002.glb` | 0,94·0,70·**0,21** | 41 s | ❌ tấm dẹt, mất màu tuyết |
| 03 | Cây bánh răng A2 cơ khí | `eldarin-sanctuary-village\…\trellis_cay_banh_rang_3d_ComfyUI_00003.glb` | 0,87·0,88·0,84 | 92 s | ✅ rễ bện + lá pha lê ra khối thật |
| 04 | Phong đỏ A3 | `behadona-nilanda\…\trellis_cay_phong_do_3d_ComfyUI_00004.glb` | 0,76·0,95·0,87 | 112 s | 🟡 khối tán đẹp nhưng **mất màu đỏ** (ra xám) → nhân màu khi nhập |
| 05 | Thuyền đầu rồng A3 | `behadona-nilanda\…\trellis_thuyen_dau_rong_3d_ComfyUI_00005.glb` | 0,90·0,55·0,86 | 39 s | ✅ |
| 06 | Bia trăng lưỡi liềm A4 | `crescent-ward-altar\…\trellis_bia_trang_nguyet_3d_ComfyUI_00006.glb` | 0,55·0,89·0,94 | 49 s | ❌ sừng che nuốt mất bia, dáng méo |
| 07 | Đảo bay + bonsai A5 | `sky-sanctum-spire\…\trellis_dao_bay_bonsai_3d_ComfyUI_00007.glb` | 0,56·0,91·0,58 | 53 s | ✅ (cắt mảnh cầu dính) |
| 08 | Đại thụ dầu rái E2 | `singularity-nam-bo-forest\…\trellis_dai_thu_dau_rai_3d_ComfyUI_00008.glb` | 0,61·0,77·0,87 | 78 s | ✅ rễ bạnh rõ |
| 09 | Đại thụ bọc thép E2 cơ khí | `singularity-nam-bo-forest\…\trellis_dai_thu_boc_thep_3d_ComfyUI_00009.glb` | 0,87·0,80·0,81 | 114 s | 🟡 tán ổn, thân bọc thép bị tán che, cần soát 4 góc |
| 10 | Chóp shikhara chính E4b | `singularity-mount-meru\…\trellis_thap_shikhara_chinh_3d_ComfyUI_00010.glb` | 0,42·0,88·0,58 | 46 s | ✅ (cắt chân chóp phụ dính) |
| 11 | Điện shikhara nhỏ E4b | `singularity-mount-meru\…\trellis_dien_shikhara_nho_3d_ComfyUI_00011.glb` | 0,67·0,89·0,70 | 44 s | ✅ (bỏ mảng tuyết nền) |
| 12 | Cổ thụ hoa tím E5 | `singularity-samos-olympus\…\trellis_co_thu_hoa_tim_3d_ComfyUI_00012.glb` | 0,89·0,90·0,67 | 116 s | ✅ |
| 13 | Cổ thụ hoa tím thân bạc E5 cơ khí | `singularity-samos-olympus\…\trellis_co_thu_hoa_tim_bac_3d_ComfyUI_00013.glb` | 0,87·0,90·0,84 | 141 s | ✅ |
| 14 | Đại thụ sồi E7 | `singularity-stonehenge-avalon\…\trellis_dai_thu_soi_3d_ComfyUI_00014.glb` | 0,92·0,86·0,75 | 147 s | ❌ dính kính vòm thành mảng trắng, tán hỏng |
| 15 | Đại thụ sồi đồng E7 cơ khí | `singularity-stonehenge-avalon\…\trellis_dai_thu_soi_dong_3d_ComfyUI_00015.glb` | 0,63·0,89·0,66 | 79 s | 🟡 tán khối thô, rễ dính đền pha lê |
| 16 | Găng tay cơ khí E8 lab ngầm | `khu9-underground-lab\…\trellis_gang_tay_co_khi_3d_ComfyUI_00016.glb` | 0,93·0,69·0,84 | 47 s | ✅ rất sạch (giá đỡ tự bỏ) |
| 17 | Đôi găng da E8 laser | `khu9-futuristic-laser-lab\…\trellis_doi_gang_tay_3d_ComfyUI_00017.glb` | 0,89·0,40·0,75 | 38 s | ✅ |

**Tổng:** ✅ 10 · 🟡 3 · ❌ 4. Món ❌ đều do ảnh cắt có vật khác che/dính (cây A1 lẫn cây + tường, bia A4 bị sừng che, sồi E7 sau kính vòm) → đưa vào danh sách nhờ Antigravity vẽ lại nền trắng cùng 3 món 🎨, rồi đúc lượt sau (~7 món).
**Bài học:** ảnh cắt từ concept chỉ ra khối thật khi vật đứng riêng, viền rõ (#03, #05, #08, #16). G4 nhanh ~3 lần L4 nhưng giá ~5 lần → chỉ dùng G4 khi hết L4 và cần gấp.

## Kết quả lượt 2 (ảnh Antigravity vẽ lại, 2026-12-04, Claude)

**Duyệt ảnh (Bước 1):** 8/8 ✅ — nền trắng `#FFFFFF`, 1024², lề 15–30 %, 0 % điểm đen (< 25), vật đứng riêng thấy trọn. So ảnh: [`agy_redraw_2026-12-04_sheet.png`](agy_redraw_2026-12-04_sheet.png).
**Đúc (Bước 2):** ⏸ **chưa đúc**. Job #425–#432 (`trellis_<món>_agy`, `316.value=false`, target remote) còn nằm "chờ đẩy" trong Trạm Mây → lần sau chỉ cần `comfy_cloud_push_selected [425..432]`.
- 09:18 có L4 → Drive `mount failed` (xác nhận trễ ~4 phút). 09:35 có L4 → gắn Drive xong nhưng cầu nối kiểm `MyDrive` 1 lần sau 2 s nên báo hỏng → đã sửa `E:\Selorson-Ecosystem\cloud\colab_ssh_bridge.py` kiểm lại tối đa 7 lần × 5 s (test 12/12, chạy với `PYTHONUTF8=1`). Bản sửa **chưa thử thật**.
- 09:40–09:54: L4 + G4 hết máy 4 vòng → anh cho dừng. Tốn 0,22 CU (2 lần giữ L4 ngắn).
**Đo (Bước 3):** script sẵn `scratch\redo\_trellis_batch\probe_r2.py` (CPU: bao, tỉ lệ dày/rộng — dưới 0,5 là tấm dẹt —, % điểm tối < ½ trung vị trước/sau làm sạch kiểu Meru, 4 góc). Hiệu chỉnh trên #01 cũ: dày 0,26, tối 10,2 % → 0,43 %.

| # | Món | Ảnh | `.glb` | Bao · dày | % tối (trước → sau) | Đánh giá |
|---|---|---|---|---|---|---|
| R1 | Cây thu vàng A1 | ✅ | — | — | — | chờ đúc |
| R2 | Tùng tuyết A1 | ✅ | — | — | — | chờ đúc |
| R3 | Bia trăng lưỡi liềm A4 | ✅ (có bệ, ấn chìm khi dựng) | — | — | — | chờ đúc |
| R4 | Đại thụ sồi E7 | ✅ | — | — | — | chờ đúc |
| R5 | Sồi đồng E7 cơ khí | ✅ (gò rễ, canh đáy) | — | — | — | chờ đúc |
| R6 | Cây rừng vách E2 | ✅ (tán hơi thưa) | — | — | — | chờ đúc |
| R7 | Cây me E4a | ✅ (phóng thân khi dựng) | — | — | — | chờ đúc |
| R8 | Tượng thần vàng E5 | ✅ | — | — | — | chờ đúc |

## Soi lượt 2 (2026-12-04, Claude, Blender CPU `probe_r2.py`) — 7/7 ✅
Sheet 4 góc: [`agy_r2_probe_sheet.png`](agy_r2_probe_sheet.png). Tất cả ~700k tam giác, texture 4096², % tối sau làm sạch = 0. R2 tùng tuyết lỗi OOM trên L4 hai lần (#426, #433: cần thêm 7,37 GiB khi đã chiếm 15,40/22,03 GiB) → đúc lại bằng **G4**.

| # | Món | `.glb` | Bao x·y·z | Dày | Tối trước→sau | Ghi chú khi nhập |
|---|---|---|---|---|---|---|
| R1 | Cây thu vàng A1 | `temple-of-zyberon\comfy\trellis_cay_thu_vang_agy_…00001.glb` | 0,84·0,88·0,85 | 0,95 | 0,01→0 | tán đầy khối; ngả olive, tint vàng tươi |
| R3 | Bia trăng A4 | `crescent-ward-altar\comfy\trellis_bia_trang_nguyet_agy_…00002.glb` | 0,62·0,61·0,87 | 0,97 | 4,72→0 | **nghiêng** trong khung camera, xoay bù; mặt lưng tối |
| R4 | Sồi E7 | `singularity-stonehenge-avalon\comfy\trellis_dai_thu_soi_agy_…00003.glb` | 0,79·0,85·0,79 | 0,93 | 0,17→0 | cắt gò rễ rộng |
| R5 | Sồi đồng E7 | `…\trellis_dai_thu_soi_dong_agy_…00004.glb` | 0,77·0,92·0,80 | 0,84 | 0→0 | cắt đĩa gò đáy |
| R6 | Cây rừng E2 | `singularity-nam-bo-forest\comfy\trellis_cay_rung_vach_agy_…00005.glb` | 0,65·0,93·0,87 | 0,70 | 1,89→0 | tán hơi thưa, dùng lặp nhiều chỗ |
| R7 | Cây me E4a | `singularity-ganges-kalyan\comfy\trellis_cay_me_agy_…00006.glb` | 0,92·0,80·0,77 | 0,86 | 0,04→0 | phóng thân khi dựng |
| R8 | Tượng thần E5 | `singularity-samos-olympus\comfy\trellis_tuong_than_cam_truong_agy_…00007.glb` | 0,54·0,66·0,88 | 0,83 | 0,19→0 | **nghiêng** về trước, xoay bù |
| R2 | Tùng tuyết A1 (G4, job #434) | `temple-of-zyberon\comfy	rellis_cay_tung_tuyet_agy_3d_ComfyUI_00001.glb` | 0,82·0,90·0,85 | 0,90 | 4,05→0 | ✅ tầng tán bonsai có tuyết đọng, đủ khối; [`agy_r2_tung_tuyet_g4.png`](agy_r2_tung_tuyet_g4.png). Đúc lại trên G4 (95 GiB) sau 2 lần OOM trên L4 |

**Tổng lượt 2: 8/8 ✅.** Không còn chi tiết TRELLIS nào thiếu cho 17 cặp concept.
