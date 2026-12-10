# E5 — 2 tượng vàng mới cần Antigravity vẽ nền trắng rồi đúc TRELLIS (đề xuất của Claude, 2026-12-04)

Anh muốn 3 tượng KHÁC NHAU thay vì 1 mẫu nhân bản. Đề xuất:

| Vị trí | Tượng | Lý do |
|---|---|---|
| **S2** (phải thang giữa) | **Thần nam đứng cầm đinh ba** — GIỮ mẫu hiện có `e5r_statue` | đã soi ✅ |
| **S1** (trái thang giữa, đối xứng S2) | **Nữ thần bán khỏa** (thân trên để trần, váy chiton quấn ngang hông, dáng contrapposto, tay phải cầm nhành ô liu/vòng nguyệt quế, tay trái đỡ vải) | văn hoá điêu khắc Hy Lạp, tương phản với thần nam; hai tượng nhìn nhau qua thang |
| **Đài phun** | **Nhóm hải mã có cánh (hippocamp) đứng trên bệ vỏ sò** — nước phun từ miệng/móng | concept chỉ là cụm vàng có cánh trên bệ nhiều bậc; hợp đài nước, khác hẳn 2 tượng người |

Cả hai chỉ là "nhân vật thần thoại chung chung", không tạc Fiora/Tom/Zeus/Apollo/Pha (chống spoil L2/L4).

## Ảnh cần (nền trắng `#FFFFFF`, 1024×1024, lề 15–30 %, vật đứng riêng, không bóng đổ lên nền, vàng đồng như tượng cũ)
1. `E:\Akunarch\scratch\redo\e5_olympus_samos\trellis_in\nu_than_ban_khoa_agy.png`
   Prompt gợi ý: *a single standing ancient Greek goddess statue, cast in polished gold bronze, half-draped: bare torso, chiton wrapped around the hips, contrapposto pose, right hand holding an olive branch, left hand gathering the drapery, classical idealised face with hair bound in a bun, on a small stepped square plinth, three-quarter front view, centered, full figure visible, isolated on a pure white background, studio product photography, sharp details, no text.*
2. `E:\Akunarch\scratch\redo\e5_olympus_samos\trellis_in\nhom_dai_phun_agy.png`
   Prompt gợi ý: *a single golden fountain sculpture group: a winged sea-horse (hippocamp) rearing on a scallop-shell pedestal with two tiers, fish-tail and feathered wings, flowing mane, polished gold bronze, three-quarter front view, centered, full object visible, isolated on a pure white background, studio product photography, sharp details, no text.*

## Sau khi có ảnh (Claude làm tiếp)
- Đúc TRELLIS qua Trạm Mây (`comfy_workflow` trellis2, `316.value=false`, target remote; anh bấm Cho phép Drive + duyệt chi CU — ước ≈ 2 mảnh × 2,5 phút).
- Chuẩn bị: `sculpt\prep_sculpts.py` (tự tìm góc bù nghiêng, tint vàng) → `projects\singularity-samos-olympus\parts\e5r_goddess.glb`, `e5r_fountain_group.glb`.
- Mã đã sẵn: `pick_stem("e5r_goddess")` / `pick_stem("e5r_fountain_group")` — thấy file là tự dùng, chưa có thì tạm dùng tượng thần nam.
