# Nén KTX2 cuối đợt trên Colab (anh tự nối tay) — 2026-12-10

Soạn từ `NHAT_KY_TONG.md` + `project.akun.json` + quét header từng `.glb` lúc 2026-12-10. Chỉ liệt kê đúng tệp app đang nạp (`clockwork/<slug>.glb` và `clockwork/<slug>_mechanism.glb`).

> **✅ Xong 2026-12-11:** 21/21 tệp Nhóm 1 đã tráo thành KTX2 (Outbox `2026-12-10` 12 tệp + `2026-12-11` 9 tệp, chạy `apply --day <ngày> --commit` từng ngày). Số đo T4 High-RAM: 06:48 ngày 10 → 16:16 ngày 11, ~90 phút/tệp. 
> **Nhóm 2 (2026-12-11 tối):** anh duyệt cả 11 tệp mục 3 → `ktx2_drive_roundtrip.py stage --group 2` (139 MB). Bản Inbox cũ cất `Inbox\.da_nen_2026-12-11\` (trạm bỏ qua thư mục chấm, không nén lại). Colab chạy qua đêm; xong thì `apply --day <ngày UTC> --commit` từng thư mục ngày như Nhóm 1.
>
> ✅ **Nhóm 2 xong 2026-12-12:** Colab nén 11/11 (Outbox `2026-12-12`, 01:28 → 09:39, ~45 phút/tệp), `apply --day 2026-12-12 --commit` tráo 11/11, 0 bỏ qua. Toàn kho: 34/34 tệp công trình `clockwork/` là KTX2 + có `_master/` (chỉ còn `pha/` và `e3v4_maple_trunk_sculpt.glb` là JPEG, cố ý). Inbox Nhóm 2 + manifest cất `Inbox\.da_nen_2026-12-12\`.

## 0. Cách anh chốt dùng (2026-12-10): Drive Inbox, chỉ nén KTX2, không mở cổng

1. `python E:\Akunarch\bin\scripts\ktx2_drive_roundtrip.py stage` → chép 21 tệp Nhóm 1 vào `G:\My Drive\Selorson-Cloud-Inbox\<slug>\clockwork\` + manifest SHA-256 (đã chạy). Tệp eldarin cũ 03/12 cất ở `Inbox\.cu_2026-12-03\` (trạm bỏ qua thư mục chấm).
2. Chờ Google Drive tải lên xong (~390 MB) → Colab chọn **📦 Nén KTX2 Hàng Loạt** → `▶` (runtime nào cũng chạy, nhánh này không cần GPU).
3. Bản nén về `Outbox\<ngày UTC>\<slug>__clockwork__<tệp>.glb` → `ktx2_drive_roundtrip.py apply` (chạy thử) → `apply --commit` (tráo: `_master` cũ → `_master\history\`, JPEG → `_master\`, KTX2 → chỗ cũ; tệp ở nhà đổi sau khi chép thì bỏ qua).

Các mục 1–2 dưới đây là đường dán tay qua app (cần chế độ mở cổng), giữ lại để tham khảo.

## 1. Nối tay

1. Mở `E:\Selorson-Ecosystem\cloud\Selorson_Cloud_GPU.ipynb` trên Colab, **đổi runtime sang `L4`** (T4 đời SM 7.5, trạm tự từ chối và trả máy).
2. Ô chọn việc: **✨ Làm Nét SeedVR2 & Làm Mượt FILM 48fps (nạp 3.8 GiB ~ 20 giây)** → bấm `▶` → **Cho phép** Google Drive. Chọn chế độ này chỉ vì nó nạp nhẹ nhất mà vẫn mở cổng; cổng nào cũng nhận `POST /selorson/ktx2`.
   ⚠ **Không chọn dòng 📦 Nén KTX2 Hàng Loạt**: chế độ đó chỉ nén tệp thả sẵn trong `MyDrive/Selorson-Cloud-Inbox` rồi tự tắt, **không mở cổng, không có dòng kết nối**, và app không tự cất `_master` (`colab_worker.py` nhánh 1).
3. Hiện khung xanh **🟢 TRẠM GPU ĐÃ SẴN SÀNG** → bấm **📋 BẤM CHÉP 1 DÒNG KẾT NỐI**.
4. `akunarch.exe` → Hàng đợi GPU → thẻ **Trạm Mây Colab** → chọn **Dán tay URL#Token** (app đang để `SSH`) → dán dòng vừa chép.
5. Khối **📦 Nén KTX2 trên mây**: chọn dự án → tick tệp → **📦 Nén N tệp trên mây** → xác nhận. Đổi dự án là mất tick, nên làm **từng dự án một**.

> ⚠ Đẩy liền tay hết các dự án. App tự trả máy mây khi không còn tệp nào đang nén, lỡ đợt đầu nén xong trước khi anh đẩy đợt sau thì phải nối lại. Mẹo: đẩy **Kyoto trước** (tệp lớn nhất, nén lâu nhất), rồi tick các nhà còn lại.

Đường dán tay chỉ gửi được tệp ≤ 95 MB. Tệp lớn nhất ở đây là 49,6 MB, nên lọt hết.

## 2. Nhóm 1 — đã duyệt chốt theo nhật ký (21 tệp, ~390 MB)

| Mã | Dự án (chọn trong ô) | Bản thật `<slug>.glb` | Bản cơ khí `_mechanism.glb` |
|---|---|---|---|
| E3 Kyoto | `singularity-kyoto-sanctuary` | ☐ 49,6 MB ⚠ xem ghi chú | ☐ 15,9 MB |
| E7 Stonehenge | `singularity-stonehenge-avalon` | ☐ 30,5 MB | ☐ 15,1 MB |
| E4-A Kalyan | `singularity-ganges-kalyan` | ☐ 29,3 MB | (chờ duyệt, xem Nhóm 2) |
| E1-B Spiral | `eryndor-spiral-city` | ☐ 25,7 MB | ☐ 23,3 MB |
| E2 Nam Bộ | `singularity-nam-bo-forest` | ☐ 24,9 MB | (chờ duyệt) |
| A2 Eldarin | `eldarin-sanctuary-village` | ☐ 20,0 MB | ☐ 7,6 MB |
| E5 Olympus | `singularity-samos-olympus` | ☐ 19,5 MB | ☐ 12,6 MB |
| E6 Dún Scáith | `singularity-dun-scaith` | ☐ 18,2 MB | ☐ 6,2 MB |
| A3 Behadona | `behadona-nilanda` | ☐ 17,3 MB | ☐ 13,1 MB |
| A1 Zyberon | `temple-of-zyberon` | ☐ 15,5 MB | (chờ duyệt) |
| E4-B Meru | `singularity-mount-meru` | ☐ 15,5 MB | (chờ duyệt) |
| E8-B Khu 9 ngầm | `khu9-underground-lab` | ☐ 14,2 MB | (bản cũ 11-16, Nhóm 2) |
| E8-A Grey Ash | `singularity-grey-ash-buffer` | ☐ 10,4 MB | (chờ duyệt) |
| E8-C Laser lab | `khu9-futuristic-laser-lab` | ☐ 5,2 MB | (bản cũ 11-16, Nhóm 2) |

✅ Anh xác nhận 2026-12-11: lấy bản Kyoto mới dựng lại 12-07 (đã nén KTX2). Ghi chú cũ: **Kyoto bản thật:** nhật ký ghi bản anh duyệt ngày 12-06 là `493,1k` tam giác / `30,76 MB`, còn tệp hiện tại được dựng lại lúc `12-07 15:25` trong lượt làm bản cơ khí v13, chỉ còn `449,9k` tam giác / `49,6 MB`. Log lượt đó ghi "bảo toàn bản thật 100%" nhưng tệp thực tế đã khác. Anh liếc bản thật Kyoto trên sân khấu một lần, ưng thì tick.

## 3. Nhóm 2 — nhật ký còn ghi "chờ anh duyệt" (11 tệp, ~139 MB)

Anh đã duyệt miệng mà chưa ghi log thì tick luôn, chưa thì để lại.

| Dự án | Tệp | Cỡ | Trạng thái trong log |
|---|---|---|---|
| `crescent-ward-altar` (A4) | bản thật | 29,5 MB | v3 chờ duyệt (12-05) |
| `crescent-ward-altar` (A4) | `_mechanism` | 8,8 MB | v4 chờ duyệt (12-07) |
| `sky-sanctum-spire` (A5) | bản thật | 16,7 MB | chờ duyệt (12-05) |
| `sky-sanctum-spire` (A5) | `_mechanism` | 8,0 MB | v2 chờ duyệt (12-07) |
| `temple-of-zyberon` (A1) | `_mechanism` | 11,6 MB | v3 chờ duyệt (12-07) |
| `singularity-nam-bo-forest` (E2) | `_mechanism` | 14,7 MB | v5 chờ duyệt (12-08) |
| `singularity-ganges-kalyan` (E4-A) | `_mechanism` | 9,2 MB | chờ duyệt (12-08) |
| `singularity-mount-meru` (E4-B) | `_mechanism` | 6,8 MB | v6 chờ duyệt (12-08) |
| `singularity-grey-ash-buffer` (E8-A) | `_mechanism` | 3,9 MB | chờ duyệt (12-08) |
| `khu9-underground-lab` (E8-B) | `_mechanism` | 20,5 MB | bản Antigravity 11-16, chưa ai soát lại |
| `khu9-futuristic-laser-lab` (E8-C) | `_mechanism` | 8,9 MB | bản Antigravity 11-16, chưa ai soát lại |

## 4. Không tick

- `eryndor-clocktower-concept` (cả 2 tệp): đã là KTX2 từ 11-14, ô tick bị khóa sẵn.
- `pha/`: nhân vật, chưa duyệt rig.
- `.glb` ở gốc dự án (`crescent-ward-altar.glb`, `singularity-kyoto-sanctuary.glb`, `singularity-samos-olympus.glb`, `sky-sanctum-spire.glb`, `khu9-*.glb` ngày 11-16): bản Antigravity cũ, app không nạp. Ô chọn vẫn liệt kê mấy tệp này (nó quét cả gốc dự án), nên **chỉ tick dòng có chữ `clockwork\`**.
- `clockwork/e3v4_maple_trunk_sculpt.glb` (0,3 MB): mảnh chi tiết, không phải công trình.

## 5. Sau khi nén — điều gì xảy ra và cách kiểm

- Bản JPEG gốc được cất vào `clockwork/_master/` (không bị đè; bản `_master` cũ khác nội dung thì chuyển qua `history/`). Muốn hoàn tác thì chép bản trong `_master/` ra lại.
- Thế Giới Mở **không vỡ**: `world_layout.py` thấy bản runtime là KTX2 thì tự đọc `_master/` (Ruling R2). Cache `world/cache/<slug>.blend` có thể tự dựng lại 1 lần.
- Test bản thật đọc `_master`, không ảnh hưởng.
- Một bản sao cũng nằm ở `MyDrive/Selorson-Cloud-Outbox/2026-12-10/`.
- Đây là lượt KTX2 trên mây **thật đầu tiên** (Ruling C2 còn `shortcut:` 6 phút/tệp). Anh ghi lại tổng thời gian + CU để em thay hằng số `KTX2_RUN_MIN_PER_FILE_GUESS` trong `cloud_bridge.rs`.

Kiểm nhanh tệp nào đã thành KTX2 và có `_master`:

```bash
cd /e/Akunarch/projects && python -c "import glob,json,struct,os;[print(('KTX2 ' if 'KHR_texture_basisu' in json.loads(open(p,'rb').read(20+struct.unpack('<I',open(p,'rb').read(16)[12:16])[0])[20:]).get('extensionsUsed',[]) else 'JPEG ')+('master ' if os.path.exists(os.path.join(os.path.dirname(p),'_master',os.path.basename(p))) else '------ ')+p) for p in sorted(glob.glob('*/clockwork/*.glb'))]"
```
