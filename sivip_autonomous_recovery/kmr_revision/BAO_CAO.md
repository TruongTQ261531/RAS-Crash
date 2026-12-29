# KMR-Select — năm cập nhật trên bộ bằng chứng đã có

Phiên bản hiện hành ở kmr_revision. Bản trước ở kmr_core được giữ nguyên. Đây là phân tích hồi cứu, không có bản ghi mới.

## 1. Đối chiếu số liệu và bản thảo

- Bảng 5 đúng là 360/432. direct.csv và stress.csv cùng cho 360 đúng, 72 từ chối, 0 nhận sai ở B3 khi chỉ đổi mặt dưới MAGF-ID. RH4, CB1, RB1 mỗi bản ghi từ chối 24 lần. Số 60 thuộc hàng xoay cả hai mặt, mẫu số 72. PDF gốc trong workspace đã ghi đúng.
- Mục 3.1 ở phiên bản lưu sẵn dùng trục x. Bản mới ghi rõ đó là trục ngang thứ nhất. Phụ lục S4 được dựng từ LaTeX và bảng lịch sử, cùng kiểu chữ và số trang liên tục. Bốn bản ghi phát triển hiển thị là D1–D4. development_ids.csv giữ liên kết với khóa dữ liệu.
- Crossref khớp tên, tác giả, năm và thông tin xuất bản của [7] 10.1088/1361-6501/ae131d và [12] 10.1109/tim.2026.3676210. Thêm số kỳ 10 cho [7]. Mục Declarations tách sử dụng AI, dữ liệu thứ cấp và phần còn cần xác nhận của tác giả.

## 2. Cơ chế nén tỷ số

Bảng 7 đối chiếu độc lập 96 chi phí. Đặt c₀ là phần dư affine nhỏ nhất trên 24 cách gán của từng phương pháp và từng bản ghi. Cộng cùng c₀ giữ thứ hạng nhưng kéo tỷ số về 1. Với M1, c₀ chiếm hơn 80% chi phí tốt nhất. Nếu chỉ loại c₀ để chẩn đoán, tỷ số tăng từ 1,219 lên 2,372 ở CH4 và từ 1,587 lên 4,598 ở CB0. Với B3, hai ứng viên dẫn đầu có cùng phần dư affine. Khoảng cách tới tập ma trận âm bán xác định phân biệt chúng. Cửa sổ và ứng viên thứ hai cũng khác nhau. Không đổi ngưỡng hoặc quyết định CH4.

## 3. Cổng chống rò rỉ tịnh tiến

Dùng giới hạn lệch trục 2° từ thiết kế mô phỏng cho cả tám cảm biến. Yêu cầu ít nhất một giây cộng dồn vượt ngưỡng nghỉ cộng √8 tan(2°) lần chuẩn của gia tốc trung bình. Cận vật lý giả định quay lắp cố định và tín hiệu chung không nhiễu. Biên 2° trên phần cứng thực chưa được đo độc lập.

| Chỉ số | M1 cũ | M1 hiện hành |
|---|---:|---:|
| Tịnh tiến nhận sai | 2/3.240 | 0/3.240 |
| Số quyết định sai trên 16.200 lượt | 5 | 0 |
| Độ phủ | 48,48% | 42,90% |
| Xoay cả hai mặt MAGF-ID | 72/72 | 72/72 |
| Xoay cả hai mặt MIMU4444 | 40/40 | 40/40 |

Khớp 48.600 dòng tính lại với đầu ra gốc. Giữ nguyên quyết định trên 36 bản ghi MAGF-ID và 10 bản ghi MIMU4444. Cổng loại thêm 900 quyết định đúng và 5 quyết định sai. Không kết luận rủi ro ngoài mẫu bằng 0. Giữ kết quả cũ ở S3.

## 4. Tác động đến vận tốc góc

Bảng 8 dùng sáu lượt MC1 đồng bộ với MEMSense, loại TT4 và TT5 theo quy tắc cũ. Hai sơ đồ dùng cùng bộ giải và cùng miền thời gian. Cả 12 lượt hội tụ cục bộ. Trung vị RMSE vector giảm từ 0,3090 xuống 0,0891 rad/s. Trung vị mức giảm ghép cặp là 69,30%. Các trục x, y, z lần lượt giảm 36,33%, 46,87%, 90,14% theo trung vị ghép cặp.

TT1 tăng từ 0,280 lên 1,272 rad/s. Tái tính sáu nghiệm đã sửa nhãn khớp từng trục với sai số tuyệt đối tối đa 10⁻¹². Trên TT1, cosine trục z bằng −0,979 và RMSE độ lớn bằng 0,081 rad/s. Giữ nguyên dấu. Tính gộp mọi thời điểm làm RMSE vector tăng từ 0,317 lên 0,531 rad/s. Vì vậy không tuyên bố lợi ích đồng đều. Bốn cách gán cùng chọn 17 trên MC1, nên không thể quy riêng hiệu ứng này cho M1.

## 5. Bản thảo

Đã biên tập Abstract, Related Work và Conclusion. Phạm vi đóng góp nằm ở điều kiện phân biệt phép gán, cơ chế truyền skew–trace và giới hạn do sai lệch trục. C1 có ít bằng chứng chính và các phép xoay lặp lại cùng bản ghi. Giữ nguyên các quyết định nghiên cứu lịch sử. Chưa push, nộp bài hoặc mở Stage AA.
