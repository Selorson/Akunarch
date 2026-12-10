# Thiết kế Flycam 3D: camera tự bay + AI làm nhiếp ảnh gia (Đợt 4)

> Lập 2026-12-10, Claude cùng anh bàn. Nguồn: `E:\Selorson-Ecosystem\Y_TUONG_LAM_PHIM_DAI_TAP.md` mục 4, `docs/the-gioi-mo/ledger.md` R9, R11, R12, R24, R33, R38–R40, `HOAN_THIEN_PHAN_MEM.md` Đợt 4.
> Chạm 2 app: **Akunarch** (chính) và **FilmForge** (nhận bản nháp). Trạng thái: **anh duyệt 2026-12-10**; kế hoạch thi công: [`implementation_plan.md`](implementation_plan.md).

## 1. Vì sao làm

Anh muốn dựng phim dài tập từ thế giới 3D đã có. Mỗi cảnh nền cần một cú máy **ra chất điện ảnh thật**, như các đạo diễn lừng danh vẫn quay, trong khi anh không phải người cầm máy chuyên nghiệp và không muốn ngồi chỉnh từng điểm. Nên AI phải mang tay nghề quay phim: anh nói ý cảnh, AI trình vài phương án như nhiếp ảnh gia trình đạo diễn, anh chọn, chỉnh chút xíu nếu cần, rồi xuất sang FilmForge.

Hiện có: bộ giải `bin/scripts/world/flycam.py` (điểm bay → đường cong Catmull-Rom hướng tâm, dồn tốc mượt, PCHIP theo mốc giây, tự nâng né đất/nhà, biết lòng hầm Khu 9, báo số đo); khung `WorldTourViewer.svelte` chỉ **phát** đường bay có sẵn trong gói ô; `render_world_draft.py` xuất beauty + depth bằng Blender (chính thức phải render Colab theo R33).

## 2. Mục tiêu · Không làm · Phản mục tiêu

**Mục tiêu**
1. Anh tả cảnh bằng câu (trong khung chat với Claude, hoặc ô gõ ngay trong app) → AI dựng **3 phương án** đường bay theo **công thức quay điện ảnh** → xem trước trong app → chọn → kéo điểm sửa nhỏ nếu cần → lưu.
2. Bay được **toàn bộ thế giới mở** (mọi thứ trong đó: 17 công trình, cầu, thác, hồ, làng, hầm, vật thể fantasy, đồ anh tự đặt trong ô) **và** bay được trong **mọi dự án lẻ** của Akunarch (nhà bản thật, sa bàn cơ khí, …).
3. Chọn được **AI nào** (Claude, Antigravity `agy`, Codex), **model nào**, **mức suy nghĩ nào** ngay trong app.
4. **Xuất nháp** beauty + depth ngay từ app sang dự án FilmForge.
5. Độ dài cú máy anh đặt đúng số giây (khớp câu thoại thu trước, theo mục 3 file ý tưởng).

**Không làm ở đợt này**
- Render bản đẹp Blender trên Colab: dùng đường C4 (`implementation_plan.md` ★C) khi C4 xong. Đợt này chỉ bảo đảm **tệp đường bay đọc được bởi Blender** để sau đó render được ngay.
- Dùng ảnh depth trong FilmForge (Wan 2.2 / ComfyUI / phủ hiệu ứng): Đợt 6. Đợt này chỉ đưa tệp sang và lưu cạnh nhau.
- Nút bay tham quan trên Selorson: làm cùng lượt đẩy thế giới sang Selorson (Đợt 3 ⏸). Tệp đường bay giữ khuôn để Selorson đọc lại được.
- Nhân vật trong cảnh (đó là ghép ở FilmForge / Đợt 5).

**Phản mục tiêu (chạy được mà vẫn là hỏng)**
- Cú máy "đúng kỹ thuật" nhưng nhìn như camera game: tốc độ đều, đường chân trời nghiêng, chủ thể trôi ra mép khung, đổi hướng gắt, không có nhịp giữ đầu/cuối.
- Anh phải hiểu thông số (tiêu cự, tọa độ, độ cao) mới dùng được.
- Đường bay xuyên tường/đất/đồ vật, hoặc bị đồi che chủ thể.
- Mỗi AI ra một kiểu khác nhau về cách tính: AI chỉ khác nhau ở *ý tưởng*, còn tính đường, né va chạm, lưu tệp phải chung một lõi.
- Bản nháp và bản đẹp sau này lệch khung (phải thay thế nhau được 1:1).

## 3. Ràng buộc

- **GPU máy nhà (R33):** máy nhà chỉ chạy việc CPU + xem thử trong app. Xuất nháp bằng WebGL của app tính là "xem thử" (nhẹ, không phải Blender/ComfyUI). Không gọi Blender render ở máy nhà.
- **AI CLI:** chỉ gọi tệp thực thi chính chủ đã cài (`claude`, `agy`, sau này `codex`) bằng phiên đăng nhập của anh; tuyệt đối không đọc/chép token, khoá, `.credentials.json` (giữ nguyên chính sách đầu tệp `E:\FilmForge\app\src-tauri\src\ai_cli.rs`). Kiểm 2026-12-10: máy có `claude` và `agy`; **chưa cài `codex`**.
- **Dữ liệu:** đọc `akunarch.db` để lấy đồ đặt trong ô thì chỉ đọc. Không sửa `.glb` gốc của công trình.
- **Phát hành:** Akunarch v2.3.5 và FilmForge v0.1.7 đang khoan phát hành chờ Đợt 4–6. Làm xong thì commit + nâng phiên bản ở máy nhà, **không push**, không hot-swap khi anh chưa gật (`HOAN_THIEN_PHAN_MEM.md`).
- **Không làm anh xử lý Git/CI.**

## 4. Anh đã chốt (2026-12-10)

| # | Chốt | Lời anh |
|---|---|---|
| 1 | Cách C: AI dựng bản nháp từ câu tả, anh kéo điểm sửa, bấm Chốt | "Chọn C" |
| 2 | AI có **2 đường**: Claude trong khung chat qua MCP, và **ô làm việc ngay trong app** gọi AI dòng lệnh | "AI là em trong khung chat qua MCP (thêm một đường nữa thông qua CLI)", "CLI là một đường mà có sẵn khung làm việc trong app" |
| 3 | Trong app chọn được AI (codex, agy, claude), model, mức thinking | nguyên lời |
| 4 | Đường bay **gắn với thế giới mở**, không gắn cảnh phim | nguyên lời |
| 5 | Phạm vi = toàn bộ thế giới mở **và** mọi dự án lẻ ("cả hai") | "tất cả tài nguyên trong Akunarch đều có thể làm được" |
| 6 | Có **bản nháp** xuất ngay từ app sang FilmForge | "một bản nháp cũng được" |
| 7 | Hướng **thư viện công thức quay của đạo diễn lừng danh + AI trình phương án**; mỗi đoạn chọn công thức khác nhau, chưa cần chọn trước công thức ưu tiên | "tạm thời cứ vậy đi em, mỗi đoạn khác nhau sẽ có những lựa chọn khác nhau" |
| 8 | Bố cục màn hình: anh giao em quyết | "anh không biết nữa" |

## 5. Thiết kế

### 5.1 Luồng một cú máy

```
Anh tả cảnh + số giây ──► AI (chat/MCP hoặc ô trong app)
                           │ đọc: Sổ bối cảnh + Thư viện công thức + Luật quay
                           ▼
                 3 "bản đặt hàng" (công thức + tham số + chủ thể)
                           ▼
                 Bộ giải Flycam (một lõi duy nhất): bung công thức → điểm bay
                 → đường cong → né va chạm → giữ khung → chấm điểm luật quay
                           ▼
         App: 3 phương án phát thử, vạch đỏ chỗ phạm luật / bị nâng / bị che
                           ▼
         Anh chọn 1 → (tuỳ) kéo điểm / nói thêm để sửa → giải lại → 💾 Chốt
                           ▼
         🎞 Xuất nháp: beauty.mp4 + depth.mp4 + camera.json → dự án FilmForge
```

### 5.2 Sổ bối cảnh (thay cho "sổ địa danh")

Một tệp mô tả **mọi thứ AI có thể nhắc tới và bộ giải phải né**, sinh tự động, không gõ tay:

- **Thế giới mở:** địa hình (heightmap 2 m sẵn có), 17 công trình (hộp bao đã quay từ `world_layout.py`), cầu, thác, hồ, cửa/lòng hầm Khu 9, 8 làng, vật thể fantasy, **và đồ anh tự đặt trong 76 ô** (đọc chỉ-đọc từ dự án Thế giới mở trong `akunarch.db`). Mỗi mục: tên Việt + tên gọi khác, tâm, hộp bao, chiều cao, mặt chính (hướng cửa/mặt tiền nếu có).
- **Dự án lẻ:** mặt đất phẳng của sân khấu (hoặc mặt khay sa bàn), hộp bao **theo từng node có tên** trong `.glb` (tháp chuông, bánh răng chính, cổng…), mặt chính của công trình. Sa bàn cơ khí có clip `idle`/`assemble`: sổ ghi tên clip + độ dài để đồng bộ với thời gian cú máy.
- Cũng là thứ đưa vào prompt cho AI (rút gọn: tên, tâm, cỡ, mặt chính).

### 5.3 Thư viện công thức quay

Mỗi công thức là **một mẫu có tham số, tính theo chủ thể** (không phải đường bay cố định), gồm: hình dạng đường đi so với chủ thể, tiêu cự (có thể đổi giữa chừng), đường cong tốc độ, chỗ đặt chủ thể trong khung, nghiêng máy, nhịp giữ đầu/cuối, độ dài gợi ý. Bản đầu khoảng 10 công thức:

| Công thức | Ý điện ảnh | Cần bộ giải học thêm |
|---|---|---|
| Hé lộ đại cảnh (nhô lên sau sườn núi/tường) | thành trì hiện dần, kiểu đại cảnh sử thi | chọn vật che tiền cảnh từ sổ bối cảnh |
| Vòng ôm chậm (arc/orbit) | tôn công trình, khối 3D đọc rõ | giữ bán kính theo cỡ chủ thể |
| Đẩy máy đối xứng một điểm tụ | trang nghiêm, căng | khoá trục đối xứng, chủ thể giữa khung |
| Máy thấp ngước lên khối khổng lồ, đi thật chậm | tả độ lớn | giới hạn tốc độ góc theo cỡ chủ thể |
| Lướt sát mặt nước/đất rồi vút lên | phấn khích, mở cảnh | độ cao tối thiểu riêng trên nước |
| Kéo lùi hé lộ quy mô | từ chi tiết ra toàn cảnh | |
| Dolly zoom (máy lùi, ống kính zoom vào) | choáng, bất an | **tiêu cự theo từng khung** |
| Nhìn thẳng từ trên xuống, xoay chậm | góc nhìn thần thánh | **xoay máy (roll)** |
| Một cú máy dài không cắt qua nhiều nơi | liền mạch, nhập vai | nối nhiều chủ thể, chặng trong hầm (R24) |
| Đi ngang có tiền cảnh lướt qua | chiều sâu thị sai | chọn vật tiền cảnh gần đường bay |

Tên hiển thị trong app là tên Việt kèm 1 dòng "cảm giác mang lại"; có thể ghi đạo diễn/phim làm cảm hứng trong phần mô tả.

### 5.4 Luật quay (AI tự giữ, bộ giải tự chấm)

Áp cho mọi phương án, phạm luật hiện **vạch đỏ** trên thanh tua kèm lời giải thích:
- Đường chân trời thẳng (trừ công thức có roll chủ ý).
- Chủ thể nằm trong khung suốt cú máy, đúng chỗ công thức yêu cầu (đường 1/3, hoặc giữa khung nếu đối xứng); bộ giải chỉnh điểm nhìn để giữ, không để chủ thể trôi ra mép.
- Tốc độ góc trên màn hình có trần, vật càng lớn đi càng chậm; gia tốc mượt (giữ tiêu chí R9: không giật).
- Nhịp giữ đầu và cuối cảnh ~0,5 s.
- Không bị đất che chủ thể (R11 `occluded_frames`), không xuyên đất/nhà/đồ vật (giữ cơ chế nâng hiện có), trong hầm đo khoảng hở (R24).
- Khung xem có khung cine (2,39:1 hoặc 16:9) + lưới 1/3 bật tắt được; tệp xuất vẫn 16:9.

### 5.5 Bộ giải: một lõi duy nhất

- Mở rộng `flycam.py` (giữ test cũ xanh): nhận **bản đặt hàng theo công thức** (bung ra điểm bay) bên cạnh điểm bay thô như hiện nay; thêm tiêu cự và roll theo từng điểm; khoá vị trí chủ thể trong khung; chấm điểm luật quay vào `report`; đọc sổ bối cảnh (thế giới hoặc dự án lẻ) thay vì chỉ 17 hộp nhà.
- Cả 2 đường AI và nút kéo điểm trong app đều gọi **cùng bộ giải này** (app đã gọi được Python, như cầu nối Trạm Mây).
- Đầu ra giữ cả `frames` (toạ độ Blender, có fov/roll từng khung để Blender/Colab render lại được) và `three_frames` (cho app/Selorson).

### 5.6 Hai đường AI

**Đường 1: Claude trong khung chat (MCP).** Thêm công cụ vào `mcp/akunarch-mcp`: đọc sổ bối cảnh (thế giới hoặc dự án), giải bản đặt hàng → đường bay + báo cáo, lưu đường bay, và mở app đúng chỗ để anh xem 3 phương án.

**Đường 2: ô "🎬 Tả cảnh bay" trong app.** App gọi AI dòng lệnh chạy ngầm, đưa vào: câu của anh, số giây, sổ bối cảnh rút gọn, thư viện công thức, luật quay; AI **chỉ trả về 3 bản đặt hàng dạng JSON** (đúng khuôn, `agy` có sẵn `--json-schema`); app tự chạy bộ giải. AI ở đường này không cần quyền gì khác.
- Ô chọn **AI** (Claude / Antigravity / Codex: chưa cài thì mờ kèm "chưa cài"), **model** (Claude: danh sách bí danh; `agy`: lấy từ `agy models`), **mức suy nghĩ** (cả `claude` và `agy` có cờ `--effort`). Nhớ lựa chọn gần nhất. Mặc định lần đầu: Claude · Sonnet · vừa.
- **Dùng lại** phần dò cài đặt / đăng nhập / phân loại lỗi đã có trong FilmForge `ai_cli.rs` (Claude + AGY), bổ sung `--effort` và Codex.
- Gõ tiếp vào ô (kiểu "cao lên chút đoạn giữa") = sửa phương án đang chọn, giữ các điểm anh đã kéo tay.

### 5.7 Màn hình (em quyết)

Khung **nhìn qua máy quay thật lớn** có khung cine; **bản đồ nhỏ** nhìn từ trên ở góc (bấm phóng to) để thấy và kéo điểm, chấm trắng = máy đang ở đâu; cột phải: danh sách đường bay + ô Tả cảnh bay + 3 thẻ Phương án 1/2/3; dưới: thanh tua có vạch điểm, vạch đỏ phạm luật, số đo tóm tắt. Nút: ▶ Bay · 💾 Chốt · 🎞 Xuất nháp.
- Thế giới mở: gắn vào khung 🌍 Toàn đại lục sẵn có (`WorldTourViewer.svelte`).
- Dự án lẻ: cùng bố cục, gắn vào khung xem dự án (bản đồ nhỏ = nhìn từ trên của riêng mô hình). Sa bàn cơ khí: clip chuyển động chạy theo thanh tua.
- Bản mẫu bố cục đã xem: `E:\Selorson-Ecosystem\.superpowers\brainstorm\603-1796902893\content\flycam-layout.html` (gần bản A).

### 5.8 Lưu đường bay

- Mỗi đường bay = 1 tệp JSON: tên Việt, câu tả gốc, AI/model/mức suy nghĩ đã dùng, bản đặt hàng (công thức + tham số), điểm bay cuối (kể cả điểm anh kéo tay), kết quả giải, ngày tạo.
- Thế giới mở: chung chỗ dữ liệu thế giới (`E:\Akunarch\world\flycam\`, nơi 2 đường bay cũ `eryndor_test`, `khu9_ham` đang nằm; 2 đường cũ hiện chung danh sách, sửa được). App đọc thẳng thư mục, không cần chạy lại `export_chunks.py` (gói ô vẫn mang `tours` cho Selorson như cũ).
- Dự án lẻ: trong thư mục dự án `E:\Akunarch\projects\<slug>\flycam\`.

### 5.9 Xuất nháp sang FilmForge

- App vẽ **từng khung** (không quay màn hình trực tiếp) → clip đều dù máy giật: **beauty.mp4** (đúng như xem trong app) + **depth.mp4** (xám, gần sáng xa tối, **cùng thang log với `render_world_draft.py`**: 5 m → 1.500 m cho thế giới, R12) + **camera.json** (khung, fov, roll, thang depth đã dùng). 1280×720, 24 khung/giây, đúng số giây anh đặt.
- Dự án lẻ nhỏ hơn nhiều: thang depth theo cỡ mô hình, ghi trong `camera.json`.
- Chọn dự án FilmForge từ danh sách (`E:\FilmForge-Projects\<id>\`), chép vào thư mục con của dự án đó. FilmForge hiện mục **"Nền 3D từ Akunarch"** liệt kê các bộ đã nhận, và cho **gắn beauty.mp4 làm clip điều khiển của một đoạn** qua cơ chế sẵn có `SegmentControl.source_clip` (FilmForge tự rút viền bằng `ffmpeg edgedetect` như luật cũ). depth.mp4 chỉ lưu cạnh, dùng ở Đợt 6.
- Sau này bản đẹp Colab (C4) ra cùng 3 tệp, nằm cạnh bản nháp, anh chọn dùng bản nào.

## 6. Để người dựng quyết

- Cách app vẽ từng khung + ghép mp4 (Akunarch đã có `resolve_ffmpeg_bin`), cách vẽ depth trong Three.js khớp thang Blender.
- Bộ giải gọi một lần mỗi phương án hay gộp 3; cách app gọi Python và báo tiến độ.
- Tên/khuôn chính xác của các công cụ MCP và JSON bản đặt hàng (miễn đường 1 và 2 dùng chung khuôn).
- Cách tính hộp bao từng node của `.glb` dự án lẻ (Python hay app xuất ra).
- Thứ tự làm, chia commit, test.

## 7. Thế nào là xong (kiểm được)

1. Câu *"Bay thấp từ cổng thành lướt qua mặt hồ rồi ngước lên đỉnh tháp, 8 giây"* → 3 phương án khác công thức, mỗi bản đúng 8,0 s, 0 khung xuyên đất/nhà, 0 khung bị che, chân trời thẳng, chủ thể trong khung 100% thời gian. Làm được bằng cả đường chat lẫn ô trong app, với cả `claude` và `agy`.
2. Kéo 1 điểm → giải lại, các điểm khác giữ nguyên, báo cáo cập nhật.
3. Một dự án lẻ (Tháp Eryndor) và một sa bàn cơ khí: dựng được vòng ôm và dolly zoom, không xuyên khối, clip cơ khí chạy theo thanh tua.
4. Một đường bay đi qua đồ anh tự đặt trong ô → bộ giải né được.
5. Xuất nháp 8 s: 2 clip đúng 192 khung, depth đúng thang ghi trong camera.json; xuất hiện trong FilmForge mục Nền 3D, gắn làm clip điều khiển một đoạn được.
6. Tệp đường bay thế giới mở nạp được vào `build_world_blend.py` (tiêu cự/roll từng khung) mà không cần sửa tay; 1 khung Blender và 1 khung app cùng thời điểm trùng khung (mục 8.6).
7. Test cũ của thế giới/flycam vẫn xanh; Codex chưa cài thì app không lỗi.

## 8. Quyết định em tự chốt sau vòng soát (anh soát lại khi đọc)

Người soát (đọc như người dựng chưa từng nghe cuộc bàn) hỏi 5 câu + bắt 1 lỗi; cả 6 em chốt như sau:

1. **Phương án không giải sạch được:** bộ giải tự sửa trước (nâng máy, chỉnh điểm nhìn như hiện nay). Còn phạm luật cứng (xuyên khối, bị che, chủ thể ra khỏi khung) thì **tự gửi lỗi lại cho AI hỏi lại 1 lần** (cả 2 đường). Vẫn còn thì hiện phương án kèm vạch đỏ + lời giải thích, không giấu. Tiêu chí 7.1 là điều bộ giải + 1 lần hỏi lại phải đạt với câu mẫu, không phải lời hứa cho mọi câu.
2. **Điểm kéo tay + sửa bằng lời:** điểm anh kéo trở thành **điểm ghim** (lưu toạ độ tuyệt đối). AI đổi tham số công thức thì các điểm còn lại dựng lại, điểm ghim giữ nguyên; AI được báo có điểm ghim. Đổi chủ thể hoặc số giây: ghim vẫn giữ, nếu ghim làm phạm luật cứng thì vạch đỏ nói rõ "do điểm ghim số N". Có nút **bỏ ghim**. Tệp đường bay lưu cả bản đặt hàng lẫn danh sách ghim.
3. **Mức làm phía Blender ở đợt này:** `build_world_blend.py` nhận **bất kỳ** tệp đường bay đã lưu (không chỉ `CAM_FLY`/`CAM_FLY_HAM`), đọc tiêu cự + roll **từng khung**. Script Blender cho **dự án lẻ** để sang C4/Đợt 6 (khi có render Colab cho dự án lẻ); đợt này chỉ bảo đảm khuôn tệp đủ thông tin. Sửa tiêu chí 7.6 theo đúng phạm vi này.
4. **"Mọi dự án lẻ":** theo lời anh "tất cả tài nguyên trong Akunarch" → mọi dự án app hiện được 3D: nhà bản thật, sa bàn cơ khí, nhân vật (vd Pha từ Tripo), dự án nhiều `.glb`. Cảnh Visual Novel thuộc Đợt 5, khi đó dùng lại cùng bộ Flycam.
5. **Dùng lại `ai_cli.rs`:** **chép sang Akunarch** (gọn lại phần cần), không làm thư viện chung giữa 2 repo, để 2 app phát hành độc lập. Cái giá: sửa lỗi CLI phải sửa 2 chỗ; ghi `shortcut:` ở đầu tệp chép.
6. **Lỗi thật: góc nhìn (fov) đang hiểu 2 kiểu.** Blender đọc `fov_deg` là góc **ngang** (`lens = 18/tan(fov/2)`), còn `WorldTourViewer.svelte` đưa thẳng vào Three.js, Three.js hiểu là góc **dọc** → bản nháp và bản đẹp sẽ lệch khung. Chốt: khuôn mới lưu **tiêu cự mm theo chuẩn full-frame 36 mm ngang** (đúng ngôn ngữ quay phim, công thức cũng ghi bằng mm); tệp cũ có `fov_deg` đọc là góc ngang (vì Blender đã dựng và kiểm 2 clip cũ theo kiểu đó); app đổi sang góc dọc theo tỷ lệ khung trước khi đưa Three.js. Áp chung cho Selorson sau này. Có test đối chiếu 1 khung Blender với 1 khung app.
