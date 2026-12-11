# Thiết kế Đợt 5 + 6: Visual Novel 7 tuyến & Phim bộ (Kho cảnh chung)

> Bàn với anh ngày 2026-12-11 (2 đợt hỏi). **Anh duyệt 2026-12-11** kèm 3 sửa: (1) **làm 1 tuyến cho ổn trước**, 7 tuyến tính sau; (2) Codex chỉ để dự phòng, anh cài Codex rồi mới làm; (3) phim **không tải tệp lên Selorson bản web**: bản web dùng **link YouTube**, bản desktop (Beta) thử đẩy tệp như thiết kế. Thay cho Chặng 4–5 cũ của `AKUNARCH_MASTER_PLAN.md`. Mục nào ghi **(em quyết)** là em chọn khi anh để trống, anh đọc thấy không ưng thì sửa. Còn lại là anh chốt.
> Kèm theo: `implementation_plan.md` (lập sau khi anh duyệt tài liệu này), `ledger.md` (ghi `Ruling:` khi làm lệch thiết kế), `walkthrough.md` (nghiệm thu).

## 1. Mục đích

Anh muốn đưa truyện *Akunalia* thành **hai sản phẩm xem/chơi được trên Selorson**:

1. **Visual Novel** (bản đầu 1 tuyến, về sau mở rộng thành chọn nhân vật) theo cảm giác Steins;Gate bản làm lại hoạt hình (cảnh quan trọng là clip hoạt hình thật, chữ chạy bên dưới), có màn chọn nhân vật và độ thân thiết như FGO / Date A Live Spirit Pledge, nhân vật có thể hiện thành **hologram** như ảnh Pha anh gửi.
2. **Phim bộ**: mỗi tập khoảng 15 phút (intro, các đoạn, ending, giới thiệu tập sau), không có người dẫn chuyện.

Hai thứ **dùng chung clip hoạt hình**, nên trung tâm là một **Kho cảnh** trong Akunarch (Akunarch là nơi chứa mọi asset).

**Phạm vi của em: chỉ code** (anh chốt 2026-12-11). Em làm app, cổng và test; **không** dựng tài nguyên (clip, giọng thật, mô hình 3D), **không** render GPU thật, **không** đẩy R2 thật. Nội dung (kịch bản, giọng, cảnh) anh và em làm cùng nhau sau, từng bước, trên chính các công cụ này.

## 2. Mục tiêu / Không làm / Làm vậy là hỏng

**Mục tiêu**
- Soạn VN 7 tuyến trong Akunarch, mỗi bước có trạng thái duyệt, AI (Claude, Antigravity, Codex) điều khiển được qua MCP, anh xem, duyệt, sửa nhỏ.
- Selorson chơi được VN trên web, Android, máy tính với đủ tính năng người chơi.
- FilmForge ghép được tập phim 15 phút từ Kho cảnh, xuất chất lượng cao, đẩy Nháp lên `/videos`.

**Không làm (đợt này)**
- Hiệu ứng kiểu After Effects trong app (khói/lửa/nước): để ComfyUI lo hết; cần thêm thì sau này dùng phần mềm chuyên dụng.
- Người dẫn chuyện trong phim.
- Khớp miệng theo giọng (ghi vào nghiên cứu sau). Cảnh cần thấy miệng nói thì dùng clip, kịch bản tránh cận mặt lúc nói.
- Giọng tiếng Anh (bản đầu: giọng Việt + phụ đề EN).
- VN trong thế giới mở (`ChunkVnTrigger` giữ nguyên, không phát triển thêm, vì anh chưa chấp nhận thế giới mở).
- Đẩy R2 thật, tạo tài khoản/bucket R2.
- Đụng NeuroForge.

**Làm vậy là hỏng dù chạy được**
- Tuyến nào đó **bỏ sót hay đảo thứ tự mốc canon** (vi phạm Rule #35).
- AI **ghi đè thứ anh đã duyệt/khóa**.
- Làm một việc ở 2 app (ví dụ dựng phim cả trong Akunarch lẫn FilmForge).
- Chép giao diện, hình, tên của Steins;Gate / FGO / Date A Live. Chỉ học cách vận hành, giao diện là của Akunalia.
- Người chơi web phải tải cả chương nặng trước khi chơi.

## 3. Ràng buộc

- Máy `RTX 4080 16 GB`: mọi việc GPU (OmniVoice, ComfyUI, H3) chạy tuần tự qua `GpuJobQueue`, nhường khi ComfyUI riêng `:8189` bật. Em chỉ viết code + test; chạy GPU thật thì **anh bấm**.
- Đẩy sang Selorson luôn là **Nháp** (`status = "draft"`, `is_active = false`), anh duyệt mới lên Alpha.
- Đọc `co_writer.db` chỉ ở chế độ chỉ đọc.
- Phát hành: commit + tag máy nhà, chưa push, không hot-swap (theo `HOAN_THIEN_PHAN_MEM.md`).
- Chuẩn Rule #36 cho mọi chữ trong giao diện tiếng Việt (không "ạ", không "bát"...).

## 4. Nhân vật (anh chốt)

7 nhân vật, mỗi người một màu cầu vồng:

| Màu | Nhân vật | Mã (em quyết) |
|---|---|---|
| Đỏ | Miyamoto Okita | `okita` |
| Cam | Unikey Chirovan | `unikey` |
| Vàng | Dona Heracles | `dona` |
| Lục | Hokabe Pha | `pha` |
| Lam | Arya Nguyen | `arya` |
| Chàm | Tom Feliscael | `tom` |
| Tím | Fiora Olivia | `fiora` |

- **(em quyết)** Màu hologram của mỗi nhân vật = màu của họ (Pha lục ngọc như ảnh mẫu). Mã màu cụ thể chọn lúc làm bản mẫu giao diện.
- **Bản đầu chỉ 1 tuyến** (anh chốt 2026-12-11). **(em quyết)** Đó là **tuyến chính** theo canon, câu thoại của ai cũng được, chưa khóa góc nhìn một nhân vật. Dữ liệu vẫn có trường `route` (mặc định `chinh`) để sau thêm tuyến riêng không phải đổi định dạng. Nhân vật chạy thử sân khấu 3D/hologram: **Pha** (đã có mô hình).

## 5. Kho cảnh (Akunarch, dùng chung cho VN và phim)

Mỗi thứ trong kho là một **mục** có: mã, loại (`clip`, `still`, `manga`, `voice`, `bgm`, `model3d`, `overlay`), đường dẫn tệp, chương, nhân vật có mặt, thẻ, thời lượng, nguồn (app nào tạo), **trạng thái `nhap → duyet → khoa`**, ngày tạo.

- Tệp nằm dưới `E:\Akunarch\library\<loại>\` **(em quyết)**; chỉ mục lưu trong `akunarch.db` (bảng mới).
- FilmForge **nộp clip vào kho qua cổng của Akunarch**, không ghi thẳng vào DB của Akunarch. Cách nối (HTTP cục bộ hay qua lệnh) do người làm chọn theo đường MCP đang dùng.
- Trong app: một trang **Kho cảnh** (lọc theo chương/nhân vật/loại/trạng thái, xem thử, duyệt, khóa).

**Luật khóa (anh chốt, làm cứng ở tầng lõi Rust, không chỉ ở giao diện):** mục `khoa` thì mọi lệnh sửa/xóa từ MCP bị từ chối với thông báo rõ. Anh mở khóa trong app mới sửa được. Anh sửa nhỏ trực tiếp trong app được ở mọi trạng thái.

## 6. Visual Novel

### 6.1 Cấu trúc nội dung (anh chốt ý, em quyết tên)
- **Bộ VN** (series) → **tuyến** (bản đầu chỉ 1: `chinh`) → **tập** = 1 chương. Ra dần theo chương.
- **Mốc canon** khai báo **theo chương** (sau này mọi tuyến dùng chung): mã, thứ tự, tóm tắt, dòng thời gian (1 hoặc 2). Câu thoại/cảnh nào là mốc thì gắn `milestone_id`.
- Giữa các mốc là cảnh tự do (lựa chọn, cảnh phụ).
- **Lựa chọn**: cộng/trừ **độ thân thiết** (biến số nguyên theo nhân vật) và cờ; lựa chọn có thể có điều kiện. Có **kết xấu** (dừng tuyến, quay lại điểm lưu); **kết thật luôn đúng canon**.
- **Bộ kiểm tuyến (lint) bắt buộc**: mọi đường đi từ đầu tập tới kết thật phải đi qua đủ mốc canon đúng thứ tự; kết thật phải tới được; không có câu thoại mồ côi; mọi mục kho được nhắc tới phải tồn tại. Đóng gói/đẩy Nháp bị chặn khi lint còn lỗi.

### 6.2 Cách trình bày mỗi cảnh (anh chốt cả 3)
Mỗi câu thoại/cảnh chọn một kiểu:
- **Clip**: clip hoạt hình từ Kho cảnh (kiểu Steins;Gate làm lại). Dự kiến khoảng 20–30 % thời lượng.
- **Sân khấu 3D**: ảnh nền (hoặc clip lặp ngắn) + nhân vật 3D đứng trên sân khấu: vị trí, tư thế, biểu cảm, **bật/tắt hologram** cho từng nhân vật trong từng cảnh.
- **Manga**: khung tranh từ Kho cảnh.

Chuyển cảnh bản đầu: mờ dần, trượt, rung, chớp trắng.

### 6.3 Nhân vật 3D & hologram
- Mô hình `.glb` (Tripo, có rig) lấy từ Kho cảnh loại `model3d`.
- Cử động bản đầu: thở nhẹ khi đứng yên, vài động tác (chỉ tay, quay đầu, cầm vũ khí), đổi biểu cảm. Không khớp miệng.
- **Hologram** = shader Three.js: viền sáng theo góc nhìn (fresnel) màu nhân vật, sọc quét chạy dọc, nhấp nháy nhẹ, trong suốt cộng sáng, quầng mờ quanh thân. Bản đầu dùng ở cảnh đặc biệt (màn chọn 7 hologram để tới lúc làm 7 tuyến) (ký ức, liên lạc qua Viên Đá, Pha thấy tương lai).
- **(em quyết)** Cùng một tệp shader chép sang cả Akunarch và Selorson (2 repo riêng, tệp nhỏ, không làm thư viện chung).
- Mô hình đưa lên Selorson phải nén (meshopt/Draco) để điện thoại tải nổi; trần dung lượng mỗi mô hình người làm đo rồi ghi `Ruling:`.
- Nhân vật chưa có mô hình thì hiện trạng thái "chưa có mô hình" rõ ràng, **không dùng hình giả** (luật Zero-Placeholder của Akunarch).

### 6.4 Trường quay VN trong Akunarch
Nâng cấp `VnDirectorStagePanel.svelte` (đang có ~1.800 dòng: nhánh thoại, lựa chọn, hotspot, lồng tiếng từng câu, chụp nền 3D, đóng gói zip) thành:
- Cây **Bộ → Tuyến → Tập**, sơ đồ nhánh của tập, bảng mốc canon theo chương.
- Biên tập câu thoại: người nói, biểu cảm, kiểu cảnh, nhân vật trên sân khấu, lựa chọn + hiệu ứng thân thiết, hotspot, TIPS, Mảnh Ký Ức.
- Xem thử chơi ngay trong app (dùng chung lõi chơi với Selorson nếu được, không thì giữ hành vi khớp nhau bằng test).
- Trạng thái duyệt hiện ngay trên từng câu/cảnh.
- Định dạng tập **v2** (mở rộng `VnEpisodeDocument` hiện có, giữ đọc được bản v1).

### 6.5 Phòng giọng (OmniVoice, làm cùng anh từng bước)
- Mỗi nhân vật có **hồ sơ giọng**: đoạn giọng mẫu anh nạp + thông số OmniVoice; anh nghe thử, chỉnh, chốt (khóa).
- Lồng từng câu hoặc cả tập qua `GpuJobQueue` (đã có `tts_omnivoice` trong `gpu_queue.rs`). **Mọi câu thoại đều có giọng**, kể cả nhân vật của tuyến.
- Mỗi giọng là một mục kho loại `voice`, gắn với câu thoại; câu bị sửa chữ thì giọng cũ tự chuyển về `nhap` (lỗi thời).
- Giọng tiếng Việt trước; tiếng Anh chỉ phụ đề.

### 6.6 Kịch bản
- Anh và em xây dựng, chốt rồi làm (không tự động từ đầu tới cuối).
- Cổng MCP cho phép AI **dựng bản nháp** từ chương đã khóa (Co-Writer chỉ đọc) để anh sửa; chỉnh chữ VI xong, anh ra lệnh mới dịch EN theo `glossary.md`.

## 7. Selorson: người chơi

Selorson đã có 3 bản (web Cloudflare, Android Capacitor, máy tính Tauri), mỗi bản có loại người đọc và quản trị. Trình chơi VN viết bằng Svelte một lần, chạy cả 3.

- **Trang riêng `/vn`**: danh sách bộ → danh sách tập (theo chương) → chơi. Thêm nút "Xem bản VN" trong trang chương.
- **Trình chơi**: nâng `VNScenePlayer.svelte` (hiện chỉ dùng trong thế giới mở) thành trình chơi đứng riêng, có đủ: nhiều ô lưu, xem lại câu cũ + nghe lại giọng, tự chạy, tua đoạn đã đọc, chỉnh tốc độ chữ, tắt nhạc/giọng, thư viện clip/tranh đã mở, **sơ đồ tuyến**, TIPS, Mảnh Ký Ức, thành tích, độ thân thiết.
- **Lưu tiến độ**: lưu trên máy; người chơi đăng nhập thì đồng bộ lên tài khoản (backend thêm chỗ lưu tiến độ theo tài khoản).
- **Clip phát trực tuyến**: gói tập chỉ chứa kịch bản + tệp nhỏ; clip/giọng nặng tải theo cảnh khi chơi tới **(em quyết)**. App Android/máy tính có thêm nút **tải chương về chơi không cần mạng**.
- **Backend**: bảng bộ VN / tập VN theo kiểu Nháp-trước, nhận gói từ Akunarch, xem trước trong Admin, nút 🚀 Alpha như các tài nguyên khác.
- **Lưu trữ tệp**: tầng lưu trữ có 2 lựa chọn Cloudinary (đang dùng) và **Cloudflare R2 (viết code + test bằng giả lập, tắt mặc định)**. Anh tự tạo R2 và bật sau; đợt này không đẩy thật.
- Dung lượng: chưa đặt trần cứng; đóng gói tự nén ảnh `.webp`, giọng `.opus`, và báo tổng dung lượng tập.

## 8. Phim bộ (FilmForge)

**Chia việc (anh chốt):** Akunarch chỉ xuất nguyên liệu (clip bay camera kèm lớp chiều sâu, ảnh cảnh, giọng, nhạc trong Kho cảnh). **FilmForge là nơi duy nhất dựng phim.**

- **Tập phim** (loại dự án mới trong FilmForge, ở tầng trên dự án cảnh hiện có): intro → các đoạn (dự kiến 3 đoạn × 4–5 phút) → ending → giới thiệu tập sau. Intro/ending làm một lần, dùng lại nhiều tập. Giới thiệu tập sau: app tự ghép nháp từ clip tập kế, anh chỉnh.
- Nguồn hình: clip trong Kho cảnh (do FilmForge dựng rồi nộp vào kho, hoặc từ Akunarch).
- Phim kể **tuyến chính canon theo thứ tự thời gian**; VN là nơi đào sâu từng nhân vật **(em quyết)**.
- **Tiếng**: thoại nhân vật lấy giọng từ Phòng giọng (không người dẫn chuyện); nhạc anh xuất từ ToneForge rồi nạp; tự hạ nhạc khi có thoại; tổng −14 LUFS (đã có).
- **Chữ**: tiêu đề, phụ đề VI/EN (xuất thêm `.vtt`), lớp chữ cổ ngữ dạng ảnh/SVG có thời điểm. Hiệu ứng khác: không làm trong app.
- **Xuất**: bản chính 1080p 24 khung/giây nén chất lượng cao (một tập 15 phút khoảng 1–1,5 GB); tùy chọn nâng 1440p/4K bằng SeedVR2 và 48 khung/giây bằng FILM (đã có); tùy chọn cắt khung 9:16. Web phát bản 1080p.
- **Khối lượng**: một tập khoảng 120–180 clip H3 → hàng đợi chạy suốt đêm, chạy tiếp được sau khi ngắt, dùng làn Colab của Trạm Mây sẵn có.
- **AI hỗ trợ**: anh tả bằng câu, AI dựng dòng thời gian nháp qua MCP, anh kéo thả chỉnh.
- **Lên Selorson (anh chốt 2026-12-11):** bản web (Alpha) **dùng link YouTube**, không tải tệp phim lên; anh tự đăng YouTube rồi dán link (FilmForge có ô ghi link + cổng MCP gắn link vào Nháp `/videos`). **Bản desktop (Beta)**: thử đẩy tệp Nháp như thiết kế; backend đang giới hạn 512 MB nên tệp 1–1,5 GB phải tải từng khúc, người làm chọn cách.

## 9. Cổng điều khiển (MCP)

Dùng chung cho Claude và Antigravity. **Codex để dự phòng**: khi anh cài Codex/Codex CLI thì mới đăng ký cổng cho nó (một việc nhỏ, ngoài đợt này).

- **akunarch-mcp** (thêm vào server hiện có): Kho cảnh (liệt kê, nộp, đổi trạng thái), Bộ/Tuyến/Tập VN (tạo, đọc, sửa câu thoại, mốc canon, lựa chọn), lint tuyến, hồ sơ giọng + lồng tiếng (xếp hàng GPU, không tự chạy khi anh chưa bấm), đóng gói, đẩy Nháp Selorson, dựng nháp kịch bản từ chương.
- **filmforge-mcp** **(em quyết: server riêng cùng khuôn akunarch-mcp)**: tạo tập phim, dựng dòng thời gian nháp, lấy clip từ kho, xếp hàng dựng/xuất, đẩy Nháp `/videos`.
- Mọi lệnh ghi đều tôn trọng luật khóa (mục 5) và ghi nhật ký ai sửa gì.

## 10. Kiểm thử & nghiệm thu

- Unit test lõi Rust (luật khóa, lint tuyến với các đồ thị có nhánh/kết xấu/đảo mốc, đọc v1 → v2), test giao diện, test MCP, test backend Selorson (Nháp-trước, lưu tiến độ, R2 bằng giả lập).
- Chạy app thật (bản debug cách ly như Flycam) để bấm qua các luồng chính bằng dữ liệu mẫu nhỏ (vài câu thoại, ảnh có sẵn, mô hình Pha). **Không** render H3/ComfyUI, **không** chạy OmniVoice thật trừ khi anh cho; **không** đẩy R2 thật.
- Mỗi giai đoạn: `/code-review`, ghi `walkthrough.md`, commit (không push).

## 11. Thứ tự làm (anh chốt)

0. Bản mẫu giao diện (khung thoại, menu, hologram, trường quay) → anh duyệt.
1. Kho cảnh + luật khóa + cổng MCP nền.
2. Bộ máy VN: định dạng v2, tuyến, mốc canon, lint, trường quay, sân khấu 3D + hologram.
3. Phòng giọng OmniVoice.
4. Selorson: backend VN, trang `/vn`, trình chơi đủ tính năng, đồng bộ tiến độ, tải về máy, tầng lưu trữ R2 (tắt).
5. FilmForge: tập phim, xuất, filmforge-mcp, đẩy `/videos`.

Mỗi giai đoạn một cửa sổ chat.

## 12. Để người làm tự quyết
- Tên bảng, tên lệnh, bố cục tệp mã, cách FilmForge nói chuyện với Akunarch.
- Chi tiết shader hologram (miễn đúng cảm giác ảnh mẫu, đổi màu theo nhân vật).
- Cách tải tệp lớn lên Selorson.
- Lõi chơi VN dùng chung hay viết đôi giữa Akunarch và Selorson.

## 13. Nghiên cứu để sau
- Khớp miệng (H3 sinh tiếng khớp hình vs giọng OmniVoice).
- Giọng tiếng Anh.
- VN trong thế giới mở.
