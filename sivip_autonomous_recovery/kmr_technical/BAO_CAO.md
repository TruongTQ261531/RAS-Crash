# KMR-Select • Kiểm toán và sửa năm vấn đề kỹ thuật

**Kết luận.** Bằng chứng rõ nhất cho việc dùng ràng buộc vật rắn là trường hợp quay đồng thời cả hai mặt. Trên bài toán mặt dưới, bình phương tối thiểu với tọa độ mặt trên đã biết cũng khớp 18/18 bản ghi lịch sử. Không có căn cứ thay M1 bằng Dual cho mọi chế độ chuyển động. Có thể giữ Dual như một biến thể nghiên cứu để xử lý nén lề. Kiểm tra nhánh vận tốc đã sửa TT1 trong phân tích hồi cứu. Chưa có xác nhận trên thiết bị khác.

## 1. Tách kết quả cũ khỏi kiểm tra bằng số ngẫu nhiên mới

Trước đây, bộ lọc được thiết kế sau khi thấy năm lỗi, rồi thử lại trên chính 16.200 lượt đó. Kết quả cũ và 900 quyết định đúng bị mất vẫn ở Phụ lục S3. Lần này đã ghi công thức, điều kiện nhận và seed trong PROTOCOL.md và records/simulation.sha256 trước khi sinh lưới mới. Đây là kiểm tra trên lượt rút mới của cùng mô hình sinh. Chưa kiểm định phân bố sai lệch lắp đặt ngoài thực địa.

| Phương pháp | Nhận trên 16.200 | Sai | Độ phủ | Nhận sai khi chỉ tịnh tiến trên 3.240 |
|---|---:|---:|---:|---:|
| B2 | 16.200 | 6.491 | 100% | 3.240 |
| B2 có yêu cầu kích thích và tỷ số | 8.055 | 114 | 49,72% | 59 |
| Gated-B2 | 6.970 | 1 | 43,02% | 0 |
| M1 trước veto | 7.875 | 7 | 48,61% | 3 |
| M1 sau veto | 6.952 | 0 | 42,91% | 0 |
| Dual | 7.020 | 0 | 43,33% | 0 |
| Ước lượng tọa độ liên tục LS | 16.200 | 6.510 | 100% | 3.240 |
| Đối khớp phổ thích nghi | 16.200 | 10.966 | 100% | 3.240 |

Veto loại 923 quyết định của M1, gồm 916 đúng và 7 sai. Mẫu số FAR là tổng lượt, mẫu số rủi ro có điều kiện là số nhận. Khi không có kích thích quay, mọi lần tự gán đều tính sai. Giả định nhị thức đồng nhất, cận trên hai phía 95% cho 0/16.200 xấp xỉ 0,0228%. Đây chỉ là minh họa vì lưới có phân tầng cố định.

**Giới hạn do nghiêng.** Trong 9.072 lượt đối chiếu ghép cặp, thay đổi góc lệch 1°, 2°, 2,1°, 2,5°, 3°, 4° và 5° trên cùng nhiễu. Với tư thế nghiêng cố định 10° sau chuyển tiếp không quan sát, lệch đối xứng 2,5° cho 212/216 lần qua veto nhưng Dual cuối cùng không nhận lần nào. Với trục lệch ngẫu nhiên, Dual nhận sai 3/216 ở 3° và 6/216 ở 5°. Cần tách việc qua veto khỏi quyết định cuối.

| Dạng chuyển động | Lượt | Sai Gated-B2 | Sai M1 | Sai Dual |
|---|---:|---:|---:|---:|
| Tịnh tiến ngang | 3.024 | 49 | 2 | 2 |
| Nghiêng cố định | 3.024 | 60 | 11 | 15 |
| Nghiêng liên tục quanh y | 3.024 | 145 | 62 | 71 |
| Tổng mô tả | 9.072 | 254 | 75 | 88 |

Nghiêng động 0–10–0° ở 0,5 Hz có cả gia tốc góc và hướng tâm thực. Ở mức lệch ngẫu nhiên 2°, Dual sai 13 trong 18 quyết định nhận trên 216 lượt. M1 sai 11/14. Chênh lệch lớn giữa rủi ro khi nhận và FAR cho thấy chỉ nêu lỗi trên tổng số lượt có thể che rủi ro. Mã nội bộ rolling mô tả pitch quanh y. Các hàng dùng lại nhiễu để so điều kiện, không cộng thành số quan sát độc lập.

**Thử nghiệm bổ sung.** Sau khi thấy các lỗi này, GUARD_LOCK.md cố định kiểm tra riêng trên mặt trên có nhãn. Kiểm tra dùng cận sai lệch phép quay 5° và ngưỡng nhiễu tĩnh thực nghiệm. Với 2.304 lượt mới, nó từ chối cả 1.728 lượt tịnh tiến hoặc nghiêng đơn trục, gồm 31 quyết định sai trước đó. Vẫn đúng 576/576 lượt có thêm quay quanh trục đứng. Trên dữ liệu đo, chỉ giữ 9/18 lịch sử, 7/8 MC1, 10/10 MIMU4444 và bỏ cả CH4, D3, CB0, CN0. Không gộp ưu điểm của hai cấu hình thành một kết quả. Xem S4, results/guard_real.csv và results/degradation.pdf.

## 2. Đối chứng công bằng

Gated-B2 dùng chính vị trí thắng của B2 để kiểm tra kích thích, cùng điều kiện thời lượng, tỷ số 1,50 và veto với M1. Hai phương pháp chỉ lệch nhau một lỗi trên lưới chính, kiểm định dấu hai phía p = 1. Gated-B2 có 24 quyết định đúng riêng, M1 có 7. Phần lớn cải thiện khi so với B2 bắt buộc gán đến từ cơ chế từ chối. Trên quay chung hai mặt, đối chứng afin không phân biệt được các ứng viên, kể cả khi đã cấp cổng.

Đã thêm phép hồi quy vị trí mặt dưới và gán song ánh gần nhất, cùng phiên bản điều chỉnh từ công thức ghép phổ của Liu và Scaglione, IEEE TSP 2025, DOI 10.1109/TSP.2025.3590466. Phương pháp phổ ước lượng mômen lý tưởng từ mặt trên và chênh trung bình hai mặt, trừ nhiễu tĩnh khỏi mômen đo, ghép trị tuyệt đối thành phần vectơ riêng. Hai đối chứng cần nhãn mặt trên nên bỏ trống ô xoay đồng thời. Chúng không có cổng từ chối theo lề. Không dùng số liệu này để tuyên bố vượt phần mềm gốc hay SOTA.

## 3. Sửa nén lề

Dual giữ quyết định M1 đã nhận. Với trường hợp bị từ chối, nó xếp hạng lại theo căn bậc hai tích chi phí bốn và tám cảm biến. Chỉ nhận nếu hai chi phí và tích cùng chọn một ứng viên, đạt kích thích, qua veto và tỷ số mới đạt 1,50. Không nhân hai xác suất. Hai chi phí chia sẻ cảm biến.

| Bản ghi | Tỷ số M1 | Tỷ số hình học | Quyết định |
|---|---:|---:|---|
| CH4 | 1,219 | 3,279 | Bổ sung 17 |
| D3 | 1,237 | 3,001 | Bổ sung 17 |
| CB0 | 1,587 | 4,032 | Giữ 17 |
| CN0 | 1,449 | 1,854 | Bổ sung 17 |

D3 thuộc development, CN0 là C1. Chỉ CH4 làm số khớp của nhóm 18 tăng từ 17 lên 18. Tỷ số ở CB0 là chẩn đoán vì M1 đã nhận. Tăng 68 quyết định đúng trên lưới mới nhưng thêm 13 lỗi trong kiểm tra độ nhạy. Chưa thể kết luận không đánh đổi an toàn ở mọi điều kiện.

## 4. Truy nhánh TT1

Kiểm tra trực tiếp từng bước lọc tiến. Trong 84–96 giây, tích phân skew đứng đóng góp +0,835154 rad/s, hiệu chỉnh từ phần dư tensor −1,520004 và hạng hiệp phương sai chéo −0,100446. Tổng −0,785296. Tại giây 96, lọc tiến đạt −1,060, RTS −1,072 và nghiệm gốc −1,071 rad/s. MEMSense đo +1,049. Nghiệm từ khởi tạo đối dấu đạt +1,041. Sai dấu đã xuất hiện trước bộ giải cuối. Cơ chế số đã được phân rã nhưng nguồn vật lý của phần dư chưa được xác định.

Hai hướng khởi tạo trên mỗi bố trí đều được tối ưu lại, không đảo dấu hậu nghiệm đầu ra. Cả 24 nghiệm hội tụ. Khóa các quỹ đạo trước khi đọc chuẩn ngoài để chấm. 12 nghiệm khởi tạo gốc khớp sai số cũ với dung sai tuyệt đối 1e-12. Trên TT1 đã gán lại, hàm mục tiêu giảm từ 211.389,97 xuống 194.132,76 và lỗi nhất quán gia số từ 0,12127 xuống 0,01583. Cosine trục đứng tăng từ −0,979 lên +0,970.

| Chọn nhánh | RMSE gộp bản vẽ | RMSE gộp sau gán | RMSE TT1 sau gán | Số bản ghi cải thiện so với bản vẽ |
|---|---:|---:|---:|---:|
| RTS gốc | 0,317 | 0,531 | 1,272 | 5/6 |
| Khớp gia số skew | 0,799 | 0,141 | 0,202 | 6/6 |
| Đồng thuận với hàm mục tiêu | 0,317 | 0,141 | 0,202 | 6/6 |

Đơn vị rad/s. Quy tắc chỉ dùng skew làm xấu TT1 và TT3 phía bản vẽ. Vì vậy kiểm tra tiếp theo yêu cầu đồng thời giảm chi phí tối ưu và lỗi gia số. Chỉ TT1 đã gán đổi nhánh. Chọn theo chi phí tối ưu đơn thuần cho cùng 12 quyết định. Chưa có bằng chứng về lợi ích tăng thêm của skew trong lựa chọn này. Lần lượt bỏ từng bản ghi vẫn cho RMSE gộp sau gán thấp hơn bản vẽ. Đây là sửa lỗi hồi cứu, chỉ 1/6 tốt hơn chính nghiệm đã gán cũ. TT4 và TT5 không đạt đồng bộ vẫn bị loại khỏi chấm điểm.

## 5. Đơn vị thống kê và giới hạn

Giữ C1 trong lịch sử với kết quả ban đầu chỉ 1/6 đạt điều kiện chính. Bốn bản ghi robot thiếu đoạn tĩnh chung chỉ có giá trị thăm dò. Không gán C1 làm chuẩn âm. Dùng MIMU4444 cho kiểm tra giữ nhãn danh nghĩa. Với giả định các bản ghi độc lập, khoảng Clopper–Pearson hai phía 95% là 69,15–100% cho 10/10 giữ nguyên, 81,47–100% cho 18/18 khớp quy ước 17 và 54,07–100% cho 6/6 cải thiện tốc độ. Một bảng mạch không cho phép suy ra biến thiên liên thiết bị. Không có kiểm tra sơ đồ dây độc lập để xác nhận FAR vật lý MAGF-ID. Các lượt 72 và 40 là bốn phép biến đổi trên mỗi bản ghi của hai nhóm, không phải 112 lần xác nhận độc lập.

## Kiểm tra và phạm vi bàn giao

Hồ sơ mới nằm riêng trong kmr_technical. SHA-256 trước và sau ở records/input.json và results/integrity.json. README.md mô tả cách chạy kiểm tra không cần dữ liệu gốc. Xem results/verify.log, results/replay.log và HUMAN_CHECKLIST.md. Chưa gửi bài, chưa đẩy GitHub, chưa thay hồ sơ lịch sử. Cần tác giả xác nhận khai báo, quyền dữ liệu, quy định hiện hành và các tài liệu chưa đủ toàn văn trước khi nộp.
