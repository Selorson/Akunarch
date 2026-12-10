# Nhật ký dọn xóa 13 mô hình nhân vật 3D (`char-c01` → `char-c13`) trong `Akunarch`

- **Ngày:** `2026-12-04`
- **Agent:** `Antigravity`
- **Lý do (Quyết định của tác giả):** Phôi nhân vật đúc từ `TRELLIS.2 / Pixal3D` nội bộ (kể cả sau khi vá lai Blender PBR trên `char-c01-pha`) không đạt đẳng cấp chi tiết lọn tóc, bàn tay và nếp vải liền khối như **Tripo3D**. Tác giả chốt không chấp nhận sản phẩm dưới chuẩn, yêu cầu xóa sạch toàn bộ dữ liệu 13 nhân vật đã dựng hôm nay trong `Akunarch` và để dành đúc bằng `Tripo3D` sau.

## Phạm vi đã xóa sạch (`Giải phóng 1.470,09 MB = 1,436 GB`)
1. **13 thư mục dự án nhân vật tại `E:\Akunarch\projects\`:**
   `char-c01-pha`, `char-c02-tenka`, `char-c03-eryndra`, `char-c04-okita`, `char-c05-unikey`, `char-c06-heracles`, `char-c07-arya`, `char-c08-tom`, `char-c09-fiora`, `char-c10-hinata`, `char-c11-musashi`, `char-c12-scathach`, `char-c13-dragon`.
2. **Thư mục nháp & bảng nháp nhân vật tại `E:\Akunarch\`:**
   - `E:\Akunarch\scratch\characters_trellis` (`731,17 MB`)
   - `E:\Akunarch\scratch\char_c01_pha_upgrade` (`28,00 MB`)
   - `E:\Akunarch\docs\redo\char_c01_pha_2026-12-04` & `characters_trellis_2026-12-04*` (`5,97 MB`)
3. **Cơ sở dữ liệu `%LOCALAPPDATA%\Akunarch\akunarch.db`:**
   - Xóa đúng `13` dòng `projects` (`slug IN ('char-c01-pha'..'char-c13-dragon')`) và `36` dòng `gpu_jobs` của riêng 13 nhân vật.

## Hậu kiểm an toàn công trình (`100% Nguyên Vẹn`)
- Toàn bộ **17 công trình kiến trúc** (`eryndor-clocktower-concept`, `singularity-samos-olympus`, `singularity-stonehenge-avalon`, `temple-of-zyberon`, `eldarin-sanctuary-village`, `behadona-nilanda`, `crescent-ward-altar`, `sky-sanctum-spire`, `eryndor-spiral-city`, `singularity-nam-bo-forest`, `singularity-kyoto-sanctuary`, `singularity-ganges-kalyan`, `singularity-mount-meru`, `singularity-dun-scaith`, `singularity-grey-ash-buffer`, `khu9-underground-lab`, `khu9-futuristic-laser-lab`) còn nguyên vẹn `17/17` trên ổ đĩa, trong `akunarch.db` và trên giao diện sống `akunarch.exe`.
- Kho tư liệu ảnh 2D gốc tại `D:\Chung\Thư mục mới\` không đụng tới `1 byte` để dành cho đợt `Tripo3D` sau này.
