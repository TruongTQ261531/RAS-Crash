# Báo cáo kỹ thuật RAS-Crash · IG-CFD

**Chưa đủ căn cứ để tuyên bố hoàn tất toàn bộ tiêu chí SIViP.** Bộ chẩn đoán nhận đúng thứ tự danh nghĩa trên bo mạch thứ hai và biết từ chối trên CB0. Khi có sai số lắp đặt trong mô phỏng, phiên bản đầu vẫn ra quyết định với một số chuyển động tịnh tiến. Đây là hạn chế thực nghiệm quan trọng nhất.

| Cổng | Trạng thái | Bằng chứng |
|---|---|---|
| G-ALG | PASS | Kiểm 24 hoán vị ở năm tỷ lệ hình học. Sai khác tuyệt đối lớn nhất giữa công thức và phép chiếu trực tiếp là 1,33 × 10⁻¹⁵. |
| G-SIM | PARTIAL | CB0 từ chối ở cả hai cửa sổ. Phiên bản đầu chấp nhận sai 25/12.960 ca tịnh tiến, vi phạm yêu cầu bằng 0. Phiên bản bổ sung đạt yêu cầu trên lượt mô phỏng riêng. |
| G-IND | PASS có giới hạn | Trên MIMU4444, khôi phục 10/10 thứ tự danh nghĩa và 230/230 phép đổi kênh có kiểm soát. Một bo mạch vật lý và 10 bản ghi. Không có 240 lần xác nhận độc lập. |
| G-SENS | PASS theo phạm vi | Khớp 22/22 bản ghi ở bước kiểm đồng hồ. Có 36 đối chiếu sai số đạo hàm tại 2, 4 và 6 Hz. Đây là mức nhạy ước tính. Chưa có chứng chỉ sai số vật lý. |
| G-LIT | PARTIAL | 27/27 DOI khớp Crossref và OpenAlex, tăng 15 nguồn. Còn 13 nguồn chỉ kiểm tra được tóm tắt. Giữ priority_verified=false. |
| G-ENG | PASS | Môi trường Python 3.12.14 riêng, 5 test lịch sử và 9 test mở rộng. Tái lập hai lượt mô phỏng, 78 CSV, 3 kết luận và các dấu hiệu hội tụ. |
| G-PAPER | PASS kỹ thuật | Hai PDF dùng sn-jnl, 11 và 7 trang. 13 bảng số liệu, 90 biến LaTeX và bốn hình được kiểm tra lại. |

## Kết quả mới

Phụ lục S5 phân loại 24 phép gán. Một phép giữ dấu, một phép đảo dấu, 14 phép triệt tiêu hệ số tuyến tính của gia tốc góc, tám phép còn lại trộn hệ số ±1/2 với tích vận tốc góc. Khi chuyển động phẳng lý tưởng, độ tách năng lượng tỷ lệ với tổng bình phương gia tốc góc cộng lũy thừa bốn của tốc độ góc. Khi chỉ tịnh tiến, các phép gán hòa nhau. Lệch trục giữa các cảm biến có thể biến gia tốc chung thành chênh lệch giả giữa các góc.

| Lượt mô phỏng | Số lần nhận / 64.800 | Nhận sai | Tỷ lệ nhận | Sai trong số nhận | Sai trên mọi lượt | Nhận khi tịnh tiến |
|---|---:|---:|---:|---:|---:|---:|
| Giao thức ban đầu | 30.688 | 88 | 47,36% | 0,2868% | 0,13580% | 25 |
| Seed mới, giữ nguyên bộ chọn | 30.779 | 81 | 47,50% | 0,2632% | 0,12500% | 21 |
| Cùng seed mới, thêm điều kiện loại trừ tịnh tiến | 23.304 | 2 | 35,96% | 0,0086% | 0,00309% | 0 |

Ở lượt đầu, độ chính xác trên tập chấp nhận là 99,713%. Hai hàng cuối mới là so sánh theo cặp. Điều kiện bổ sung giả định góc lắp tối đa 2° và dùng nhiễu lúc nghỉ làm đại diện. Nó loại thêm nhiều trường hợp quay yếu. Hai lỗi còn lại đều ở mức 0,04 rad/s. Kết quả MIMU4444 chỉ sử dụng bộ chọn ban đầu. Không thay đổi ngưỡng sau khi xem kết quả phần cứng.

Kiểm tra đồng hồ phát hiện RH4 lệch +3,033 s và loại 89 điểm CH5 vượt miền tham chiếu. Ở 4 Hz, tỷ số bán kính đảo hạng trên mức nhiễu cộng lệch một mẫu là 1,009 tại CB1 và 1,963 tại F2. Hai bản ghi này nhạy nhất trong mỗi nhóm tham chiếu. Không thể khẳng định thứ hạng bền với sai lệch lúc vận động từ phổ nhiễu lúc nghỉ. Bảng đầy đủ nằm tại upgrade/budget.csv.

Sau khi đổi ánh xạ, cả tám bộ ước lượng đều giảm trung vị RMSE. Ridge tốt hơn ST-CKMS ở 5/6 bản ghi đã phơi nhiễm, với trung vị 0,1113 so với 0,1783 rad/s. Trung vị năng lượng tốc độ góc dưới hoặc bằng 4 Hz là 96,61% kể cả DC. Tỷ số sai khác trường đối xứng so với tensor tham chiếu là 2,004 và trung vị số điều kiện ban đầu khoảng 7,41 triệu. Bằng chứng ủng hộ kiểm tra ánh xạ trước khi làm mịn. Chưa cô lập được tác động nhân quả của điều kiện số.

## Bằng chứng và giới hạn

- Giữ nguyên first.empirical_B=false, replication.empirical_B=false và method_A=REJECTED. Cả 28 bản ghi MAGF-ID đã phơi nhiễm. CB0 chỉ dùng để chẩn đoán hồi cứu.
- 692 tệp lịch sử khớp SHA-256 trước và sau theo logs/history.json. Không mở Stage AA, không đẩy GitHub, không gộp nhánh, không nộp bài.
- Bằng chứng tái lập nằm tại upgrade/logs, paper/article.log, paper/supplement.log và evidence.sha256. Tệp upgrade/FILES.csv liệt kê thay đổi so với bản nền. Để tránh tự tham chiếu, danh sách thay đổi không tự ghi SHA-256 của nó hoặc của manifest.
- Gói riêng tư có mã, báo cáo, tín hiệu đã xử lý, hồ sơ kiểm tra và giấy phép. Không gói bản CSV chứa định vị, tệp HDF gốc hoặc kho lưu trữ riêng tư cũ. Xem README.md để chạy kiểm chứng offline.
- Để kết luận nguyên nhân vật lý cần đối chiếu độc lập vị trí thực và dây nối với cảm biến tham chiếu đã hiệu chuẩn. HARDWARE_REPLICATION_PROTOCOL.md có lệnh đo trên dữ liệu mới. Cần đối chiếu toàn văn các nguồn còn thiếu trước khi khẳng định quyền ưu tiên. Tiếp tục giữ trạng thái chưa nộp bài.
