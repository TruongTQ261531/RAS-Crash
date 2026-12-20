# QAF-SV v3 · Chẩn đoán thành phần q_I_v3

**BLOCKED_QI_CONFOUNDING giữ nguyên.** M1 vẫn là mặc định. PDF v1 tiếp tục HOLD.

Chỉ dùng train và tune trên 5 fold của cùng bộ SynSHRP2. Không huấn luyện mô hình. Không đọc chỉ mục cal hoặc test. Mỗi fold lọc IMU và metadata theo phân vùng rồi khôi phục thứ tự mẫu trong split đã khóa. Không dùng đặc trưng ảnh.

## Tái hiện Step 0

Dùng trực tiếp fit_proxy, components, quality và degrade_imu từ mã gốc. Đối chiếu cả 10 số gap và sep với audit ở độ chính xác đã lưu (atol 1e-12, rtol 0). Các giá trị trong bảng được làm tròn để đọc. Quyết định dùng số đầy đủ.

| Fold | Seed | Dấu | Crash | Near-Crash | Δq sạch | gap | sep | Sai số lớn nhất |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 1000 | +1 | 0.761711 | 0.847840 | -0.086130 | 0.086130 | 0.828243 | 0 |
| 1 | 1001 | +1 | 0.807339 | 0.874413 | -0.067074 | 0.067074 | 0.858526 | 0 |
| 2 | 1002 | +1 | 0.811410 | 0.874761 | -0.063351 | 0.063351 | 0.859198 | 0 |
| 3 | 1003 | +1 | 0.793675 | 0.872549 | -0.078873 | 0.078873 | 0.852425 | 0 |
| 4 | 1004 | +1 | 0.796944 | 0.871743 | -0.074799 | 0.074799 | 0.853940 | 0 |

Trên train sạch, chọn dấu giảm thiểu trung vị của sai số tuyệt đối theo từng bước. Fold 0, 1, 2 và 4 hòa giữa hai dấu nên mã gốc chọn +1 trước. Fold 3 ưu tiên +1. Tốc độ được chia cho 3,6 để đổi sang m/s. Gia tốc dọc nhân 9,80665 rồi tích phân trong 0,1 s cho mỗi trong 15 khoảng thời gian.

## Chênh lệch có dấu theo thành phần

Δ lớp = trung bình Crash trừ trung bình Near-Crash trên tune sạch. Δ suy giảm = trung bình tune suy giảm trừ trung bình tune sạch, gộp hai lớp. Raw là giá trị gốc. z là phần vượt p50, chia cho max(p95 − p50, 1e-6) rồi chặn dưới ở 0. Các phân vị lấy từ train sạch của đúng fold. Chỉ so sánh trực tiếp giữa các thành phần sau chuẩn hóa.

| Fold | Thành phần | Δ lớp raw | Δ lớp z | Δ suy giảm raw | Δ suy giảm z |
|---:|---|---:|---:|---:|---:|
| 0 | jitter | -0.0002501667 | -0.020362 | +0.2061964 | +36.701011 |
| 0 | flatline | +0.04877371 | +0.302685 | -0.2869066 | -0.203335 |
| 0 | kin_res | +0.01866613 | +0.078543 | +4.024351 | +16.548600 |
| 1 | jitter | -0.0001343273 | -0.003824 | +0.1988038 | +34.464613 |
| 1 | flatline | +0.02044953 | +0.131169 | -0.2834865 | -0.135994 |
| 1 | kin_res | +0.04277079 | +0.146844 | +5.504788 | +22.199183 |
| 2 | jitter | -0.0001869487 | -0.015653 | +0.2046361 | +35.988504 |
| 2 | flatline | +0.01931384 | +0.112176 | -0.2841501 | -0.126646 |
| 2 | kin_res | +0.04088602 | +0.143800 | +5.459171 | +22.266126 |
| 3 | jitter | -0.0002299415 | -0.016550 | +0.2028239 | +36.791859 |
| 3 | flatline | +0.03537898 | +0.192703 | -0.2864216 | -0.139510 |
| 3 | kin_res | +0.03403522 | +0.127640 | +5.506554 | +22.983559 |
| 4 | jitter | -0.0001896252 | -0.009833 | +0.2034306 | +37.442357 |
| 4 | flatline | +0.02723377 | +0.140100 | -0.2856815 | -0.134303 |
| 4 | kin_res | +0.04712797 | +0.163351 | +5.415831 | +22.392611 |

## Đủ 7 tổ hợp

Với mỗi sự kiện, q = exp(−trung bình z của các thành phần đang xét). gap = |Δq sạch|. sep = trung bình q sạch trừ trung bình q suy giảm. Mỗi fold phải có gap ≤ 0,05 và sep ≥ 0,15. Hai cực trị có thể nằm ở các fold khác nhau.

| Thành phần giữ lại | Thay đổi | Fold đạt | gap lớn nhất | sep nhỏ nhất | Đạt cả 5 |
|---|---|---:|---:|---:|---|
| jitter+flatline+kin_res | Gốc | 0/5 | 0.086130 | 0.828243 | Không |
| flatline+kin_res | Bỏ jitter | 0/5 | 0.122032 | 0.727135 | Không |
| jitter+kin_res | Bỏ flatline | 4/5 | 0.055217 | 0.835477 | Không |
| jitter+flatline | Bỏ kin_res | 3/5 | 0.087370 | 0.836894 | Không |
| jitter | Đơn | 5/5 | 0.014147 | 0.852424 | Có |
| flatline | Đơn | 0/5 | 0.135311 | -0.116374 | Không |
| kin_res | Đơn | 1/5 | 0.101699 | 0.770802 | Không |

## Diễn giải

- Cả 5 fold đều có q gốc trung bình thấp hơn ở Crash. Phần vượt chuẩn hóa của flatline và kin_res đều cao hơn ở Crash, còn jitter thấp hơn. Hàm mũ phi tuyến và việc đổi số thành phần trong mẫu số khiến các hiệu ứng bỏ từng biến không cộng được.
- Bỏ flatline làm số fold đạt tăng từ 0 lên 4. Bỏ kin_res cho 3 fold đạt. Bỏ jitter vẫn có 0 fold đạt. Không có cặp nào đạt cả 5 fold.
- Jitter đứng riêng có gap nhỏ nhất ở fold xấu nhất và sep tối thiểu lớn nhất. kin_res cũng tách được suy giảm nhưng giữ chênh lệch theo lớp. Flatline đứng riêng cho sep âm vì các bước liên tiếp bằng nhau ít xuất hiện hơn khi có nhiễu.

Đây là phép quy thuộc mô tả trên cửa sổ hồi cứu 0:16 (−2.000 đến −500 ms). Nội suy hai chiều của gói đầu vào và RMS cả 80 mẫu dùng để tạo nhiễu giới hạn diễn giải. Kết quả chỉ xác định thành phần chi phối Δ lớp, gap và sep trong giao thức này. Không suy ra cơ chế vật lý nhân quả hoặc mở khóa QAF-SV v3. Mọi biến thể tương lai, kể cả M6_no_qI hay thay đổi q_I, phải được ghi thành thiết kế thăm dò mới, giữ B1_EarlyConcat làm đối chứng và giữ nguyên bản ghi BLOCKED_QI_CONFOUNDING trong audit.json.

Xem [35 dòng theo fold](qi_component_summary.csv) và [thống kê, dấu, phân vị, kiểm tra replay cùng hai ảnh chụp SHA-256](qi_component_diagnostics.json). Từ thư mục này chạy `sha256sum -c evidence.sha256` để xác minh ba tệp kết quả.
