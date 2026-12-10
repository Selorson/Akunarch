# Vật thể fantasy đặc biệt: danh sách + dự toán (✅ anh duyệt làm đủ 12 món · ✅ ảnh 16/16 · ☐ chưa đúc)

> Ngày: 2026-12-10 · Người soạn: Claude · Đợt: Xưởng Thế Giới Mở, Giai đoạn 2.
> Toàn bộ địa hình, rừng, làng, cầu, đèn, thác, mây, hầm đã dựng bằng code (0 CU, 0 credit). Danh sách dưới là những món **cần dáng điêu khắc hữu cơ**, code Blender làm sẽ thành "khối đồ chơi", nên phải đúc từ ảnh nền trắng.

## Cách tính

- **TRELLIS.2 trên Trạm Mây Colab:** đợt 2026-12-03 đúc 17 mảnh trên G4 hết **5 CU** (gồm nạp model + chờ), tức **~0,3 CU/mảnh trọn gói**. Riêng thời gian GPU nóng thì L4 ~0,1 CU/mảnh, G4 ~0,17 CU/mảnh; em dự toán theo con số trọn gói 0,3 cho chắc.
- **Tripo Studio (giá tham chiếu, chưa phải hoá đơn thật):** ảnh → mô hình HD v3.5 **30** + texture 2K **10** + PBR **5** = **~45 credit/món**. Chỉ dùng cho món "hero" mà camera bay sát.
- **Ảnh nền trắng `#FFFFFF`:** Antigravity vẽ (0 CU, tốn quota AGY của anh); mỗi món 1 ảnh, món nhiều biến thể thì 1 ảnh/biến thể.
- Sau khi đúc: em tự chuẩn hoá (cắt đĩa sàn, xoay bù, nướng xoay, đo bao, QA 4 góc như KINH_NGHIEM mục 14/17), giảm lưới, rồi gắn vào `akunalia_world.blend` bằng cache link (không sửa `.glb` gốc của 17 nhà).

## Danh sách đề xuất (12 món, 16 mảnh)

| # | Món | Đặt ở đâu (toạ độ m) | Công cụ | Mảnh | Dự toán | Vì sao đáng làm |
|---|---|---|---|---|---|---|
| 1 | **Tượng thần khổng lồ cầm đuốc** canh cửa sông Behadona (cao ~30 m, chân ngập nước) | cửa sông (245, −1000) | **Tripo** (hero) | 1 | **~45 credit** | Mốc nhận diện từ biển vào; Flycam dọc sông bắt đầu từ đây |
| 2 | **Cổ thụ thiêng khổng lồ** trên mép Cao Nguyên Ánh Sáng, rễ ôm đá cạnh thác F2 | (−150, 360) | **Tripo** (hero) | 1 | **~45 credit** | Tán cây khác hẳn rừng thủ tục; ghép với thác F2 thành cảnh poster |
| 3 | **Bộ xương rồng** nằm vắt qua cồn cát hoang mạc Khu 9 | (680, −560) | TRELLIS | 2 (đầu + thân/sườn) | 0,6 CU | Kể chuyện hậu tận thế mà không spoil; nhìn rõ từ đường bay chui hầm |
| 4 | **Vòm đá tự nhiên** ở mũi đá Vịnh Bão (cạnh Dún Scáith) | mũi đất phía nam E6 (−985, 110) | TRELLIS | 1 | 0,3 CU | Mũi đất mới làm ở Việc 1 đang trơn; vòm đá làm bờ vịnh "có hồn" |
| 5 | **Cổng đá cổ khắc rune** ở đầu đèo Meru → Avalon | đường E7–E4B (−520, 560) | TRELLIS | 1 | 0,3 CU | Đánh dấu ranh vùng tuyết; khung hình Flycam đẹp khi bay xuyên cổng |
| 6 | **Xác thuyền buồm đắm** nghiêng trên bãi vịnh Samos | bãi trước E5 (−560, −640) | TRELLIS | 1 | 0,3 CU | Vịnh E5 có bãi thoải mới, thiếu điểm nhấn |
| 7 | **Đá bay nhỏ** lơ lửng quanh Quần Đảo Bay (3 biến thể, rải 8–10 hòn) | quanh A5, z 150–230 | TRELLIS | 3 | 0,9 CU | Nối đảo bay với biển mây, tăng chiều sâu cảnh A5 |
| 8 | **Miếu nhỏ ven đường** (2 biến thể: đá phương Tây / gỗ phương Đông) | ngã ba đường, 6 chỗ | TRELLIS | 2 | 0,6 CU | Làng đang là nhà khối code; miếu chạm trổ làm đường đi bộ đỡ trống |
| 9 | **Guồng nước gỗ** cho Bến Nhà Sàn (quay bằng animation code) | bờ sông (60, −140) | TRELLIS | 1 | 0,3 CU | Bến sông "sống" trong clip (guồng quay) |
| 10 | **Hải đăng đá cổ** trên mỏm Vịnh Bão | mỏm bắc E6 (−960, 300) | TRELLIS | 1 | 0,3 CU | Đèn quay trong cảnh đêm (dùng tham số giờ `dem`) |
| 11 | **Cột mốc đá khắc** ở 3 ngã ba lớn | A2, A3, E1B | TRELLIS | 1 (dùng lại 3 chỗ) | 0,3 CU | Rẻ, giúp người xem định hướng |
| 12 | **Ăng-ten rađa đổ gãy** cạnh cửa hầm Khu 9 | (735, −600) | TRELLIS | 1 | 0,3 CU | Cửa hầm hiện chỉ có cổng bê tông; ăng-ten gãy báo hiệu "căn cứ" |

**Tổng nếu làm đủ:** TRELLIS **14 mảnh ≈ 4,2 CU** (~1,4 giờ G4) + Tripo **2 món ≈ 90 credit** (anh còn ~3.200 credit, hết hạn 2027-01-07) + **16 ảnh nền trắng** do AGY vẽ.

## Đã chốt & trạng thái (cập nhật 2026-12-10 10:40)

- Anh chốt (R33): **làm đủ 12 món**; #1, #2 dùng **Tripo** (báo credit trước mỗi lần gọi); ảnh do **Antigravity** vẽ.
- Prompt 16 ảnh: [`concepts/prompts/the_gioi_mo_fantasy.md`](../../concepts/prompts/the_gioi_mo_fantasy.md) (R35).
- ✅ **Ảnh 16/16 đã có** (05:25) tại `concepts/the_gioi_mo_fantasy/<tên>_agy.png` + `_sheet.png`.
- ☐ **Chưa đúc món nào**: việc B1 trong bảng ★ của [`implementation_plan.md`](implementation_plan.md).
