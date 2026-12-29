# ST-CKMS • Kiểm chứng khả thi trên MAGF-ID

**NO_GO_EXPANSION. Dừng ở hai bản ghi phát triển.** Cả hai lượt chính hết 60 vòng LM trước khi đạt tiêu chuẩn hội tụ. Các số dưới đây là phép đo trên đầu ra hữu hạn cuối của cấu hình đã khóa. Chưa có cơ sở kết luận về nghiệm tối ưu, lợi thế chung của phương pháp hay tính mới.

## 1. Câu hỏi và cách đọc kết quả

Có nên mở rộng ST-CKMS NoEnd để khôi phục tốc độ góc 3D từ gia tốc kế? Đối chứng chính là GF-RTS phi nhân quả. Cả hai dùng chung tám DOT, tọa độ, hiệu chuẩn tương đối, miền thời gian, toàn bộ dữ liệu tương lai và neo đầu. Chỉ Full của cả hai được neo cuối. Đơn vị phân tích là bản ghi. Một ô tô C2 và một robot C3 không tách được ảnh hưởng nền tảng khỏi cấu hình. Không lập CI hoặc coi mẫu liên tiếp là lần lặp độc lập.

RMSE vector = căn trung bình bình phương chuẩn Euclid của sai số 3D. Lợi tuyệt đối = RMSE đối chứng trừ RMSE ứng viên. Lợi tương đối chia tiếp cho RMSE đối chứng. Yêu cầu trên từng bản ghi và các kiểm tra độ nhạy là ≥15% và ≥0,025 rad/s, hiệu chuẩn có hỗ trợ và hội tụ. Mốc tuyệt đối lấy từ Docs làm tiêu chí thực dụng do người thực thi chọn trước chấm. Chưa có sàn sai số đo đã xác minh.

|Bản ghi|Phương pháp|x|y|z|3D (rad/s)|Lợi tuyệt đối|Lợi tương đối|
|---|---|---:|---:|---:|---:|---:|---:|
|Car C2|GF-RTS|0,286218|0,284280|0,275276|0,488378|—|—|
|Car C2|ST-NoEnd|0,232237|0,391459|0,272659|0,530582|−0,042204|−8,64%|
|ROSBOT C3|GF-RTS|0,153834|0,126160|0,323117|0,379455|—|—|
|ROSBOT C3|ST-NoEnd|0,139858|0,118469|0,297903|0,349774|+0,029681|+7,82%|

Trên ô tô, suy giảm tập trung ở trục y và đoạn quay mạnh. Ở robot mức giảm tuyệt đối vượt ngưỡng, lợi tương đối vẫn thiếu. Chênh lệch này ổn định trong các phép kiểm tham chiếu giới hạn bên dưới.

|Bản ghi|Vùng theo chuẩn MRU-P|Mẫu|ST-NoEnd|GF-RTS|Lợi tương đối|
|---|---|---:|---:|---:|---:|
|C2|Gần tĩnh|3092|0,200530|0,318260|+36,99%|
|C2|Quay yếu|7368|0,360269|0,458215|+21,38%|
|C2|Quay mạnh|3953|0,867791|0,631718|−37,37%|
|C3|Gần tĩnh|1709|0,103480|0,154578|+33,06%|
|C3|Quay yếu|995|0,324368|0,365188|+11,18%|
|C3|Quay mạnh|2268|0,462574|0,489019|+5,41%|

Ngưỡng phân vùng 0,02 và 0,2 rad/s. Gần tĩnh chỉ biểu thị quay nhỏ. Các bảng làm tròn, CSV lưu đủ độ chính xác. Không có lỗi chèn trong phép đo.

## 2. Kiểm toán dữ liệu và đồng bộ

Nguồn Yampolsky et al. (2024), ansfl/MAGF-ID commit 4db09264c293d72406af65f0851509bd34dc2f2e, DOI 10.6084/m9.figshare.26927089.v1 CC BY 4.0. Nguồn và giới hạn kiểm toán sáu công trình trong SOURCES.md. Hai bản ghi bloom square 2 (23.645.614 byte) và sine fast 2 (10.609.536 byte), 18/18 CSV khớp tên, kích thước, Git blob. SHA-256 tính tại nhận để kiểm tra lại. Không lấy toàn bộ Figshare hoặc bàn xoay. Không phát hành GPS thô trong gói này.

DOT chỉ đọc SampleTimeFine và Acc XYZ (m/s²) cho estimator. Loại hàng gia tốc khởi tạo bằng 0. Dùng timestamp chung theo gốc DOT10, giao chính xác tám lưới cách 8333 µs. Sau giao còn 20.637 và 9.309 mẫu, không phát hiện bước thiếu nội bộ trên từng lưới. Không suy ra đồng hồ vật lý hoàn hảo từ CSV đều bước. MRU-P 100 Hz, gia tốc đổi g sang m/s², gyro đổi độ/s sang rad/s. Chỉ đầu ra đánh giá dùng MRU. Độ trễ MRU trừ DOT từ tương đồng dạng sóng gia tốc ba trục 13–19 s lần lượt +681 và +381 ms, cosine 0,837 và 0,943. Cửa sổ phụ 14–17 s cho +682 và +381 ms. Không dùng vị trí GPS hay gyro DOT. Khóa estimator từ 24 s, chấm tại timestamp MRU từ 26 s tới trước cuối lưới DOT 2 s. Không điều chỉnh căn cứ RMSE.

Dịch theo cửa sổ phụ, ±5 ms (nửa chu kỳ MRU) và thay ước lượng bias tĩnh bằng từng nửa cửa sổ 2–10 s cho lợi từ −8,662% tới −8,622% ở C2 và +7,818% tới +7,833% ở C3. Đây chỉ là độ nhạy theo độ phân giải và độ ổn định quan sát được. Không có cận vật lý cho trôi đồng hồ, lệch trục MRU hoặc bias động. Không coi 0,005 rad/s là cận. MRU-P là thiết bị tham chiếu riêng.

## 3. Hình học và nhận dạng

Lấy Table 2, Fig. 7 và chú thích Fig. 4–5 của PMC11450167. Nhịp x/y/z sau trừ hiệu chỉnh gốc một lần là 0,232/0,332/0,160 m và 0,218/0,314/0,322 m. Tọa độ chính xác theo ID lưu trong preflight.log. Hạng không gian 12/24, số điều kiện ma trận [1,r] tính bằng mét 12,50 và 9,17. Phần dư không gian RMS mỗi thành phần từ 24 s là 0,14947 và 0,20093 m/s². RMS chuẩn phần dư từng DOT trải từ 0,1473–0,3520 và 0,2915–0,4719 m/s². Phần dư gồm cả rung, sai hình học và lệch gắn, chưa thể quy riêng cho độ uốn.

Khử chênh tĩnh từng kênh, ước lượng quay tương đối trong quy ước tổng vector quay bằng 0 với sáu cập nhật có chính quy hóa. Đoạn tĩnh đơn lẻ không tách được bias khỏi nghiêng. Jacobian chiếu đoạn lắc có hạng số 21/21, nhưng chỉ số độ lệch chuẩn cục bộ hướng yếu nhất là 0,0650 và 0,0903 rad, vượt ngưỡng 0,03. Đây là ước lượng tuyến tính dựa trên phần dư chia trị kỳ dị, bỏ qua tương quan thời gian và nhiễu ở Jacobian. Góc hiệu chỉnh lớn nhất 35,89° và 34,68° là dấu hiệu đáng ngờ đối với giả định gắn gần đồng trục. Không diễn giải chúng thành góc lắp đặt đã đo. Chưa xác nhận được tự hiệu chuẩn 3D.

So RMS sáu thành phần tensor hướng tâm suy từ MRU ở miền chấm với tensor LS tĩnh và tensor LS toàn miền estimator (s⁻²). C2 lần lượt 0,0702 / 0,3028 / 0,6136. C3 lần lượt 0,0916 / 0,0268 / 0,7664. Đây là chỉ báo thang tín hiệu trên các cửa sổ khác nhau. Tensor LS có thể chứa rung và sai số hiệu chuẩn. Thành phần bậc hai giống nhau ở ±ω. Cần thông tin động học và neo để hỗ trợ chọn dấu.

## 4. Đối chứng và ablation

|Phương pháp, RMSE 3D rad/s|C2|C3|
|---|---:|---:|
|GF-Int|42,285110|2,329262|
|Skog-ML thích nghi|0,515276|0,671664|
|SMIMU-gated thích nghi|0,461723|0,668522|
|NAA-EKF kiểu tương ứng|0,625927|0,427560|
|GF-RTS Full|0,488548|0,379081|
|ST Full|0,546740|0,343980|
|ST bỏ quay tương đối, giữ khử tĩnh|0,280541|0,307150|
|ST bỏ IRLS|0,509640|0,300344|
|IRLS + RTS thay tối ưu batch|0,515445|0,413263|
|IRLS + tích phân bỏ tensor|42,127825|2,697611|

Full thay đổi −11,91% và +9,26% so với GF-RTS Full. Bỏ hiệu chỉnh quay hoặc bỏ IRLS cho sai số thấp hơn ST-NoEnd trên cả hai bản ghi. Nhánh bỏ quay thay đổi đầu vào đã hiệu chuẩn so với GF-RTS, không thể dùng mức lợi trong CSV làm bằng chứng Same-Cal. Không chọn lại primary. Chỉ nhánh chính và Full so với RTS tương ứng có giá trị quyết định. Các baseline thuận chỉ mang tính chẩn đoán.

Skog dùng ML tập trung sau chiếu loại biến tuyến tính. SMIMU dùng bốn hiệu nửa cặp đối xứng và kiểm định hai phía 90%. Cả hai chọn dấu dựa trên tích phân. Sau 15 bước, số mẫu có chuẩn gradient trên 10⁻⁶ lần lượt 14.742/17.777 và 14.348/17.777 ở C2, 4.579/6.447 và 4.318/6.447 ở C3. Không coi đây là nghiệm ML tối ưu. NAA-EKF là phiên bản mô hình vận tốc góc với cập nhật chung, GF-RTS làm mịn ngược. Không tuyên bố sao chép đầy đủ công trình gốc. Tương quan tuyệt đối lớn nhất giữa nhiễu alpha và tensor tĩnh là 0,952 và 0,643. Cả RTS và batch dùng hiệp phương sai chung 9×9 có co 10% về đường chéo, ước lượng riêng theo bộ tách không gian. Chưa mô hình hóa đầy đủ tương quan theo thời gian.

## 5. Tính toán và quyết định

Bốn nhánh LM trên mỗi cấu hình đều giảm hàm mục tiêu nhưng hết 60 vòng trước ngưỡng 10⁻⁸. Không tăng vòng sau khi chấm. Kiểm tra ma trận dải với Jacobian sai phân hữu hạn và bước giải đặc đạt trên fixture. Chưa chứng minh lỗi triển khai cụ thể để sửa hoặc chạy lại. Việc chưa hội tụ giới hạn diễn giải, tách riêng khỏi kết quả chỉ tiêu.

CPU một luồng BLAS/OMP. Thời gian CPU riêng solver NoEnd C2/C3 là 3,281/1,270 s, IRLS 0,100/0,066 s, hiệu chuẩn 0,069/0,078 s, EKF+RTS 2,290/0,969 s. Wall time toàn bộ các phương pháp trong estimate lần lượt 21,557/7,975 s, không gồm I/O và chấm. Peak RSS tích lũy tại các điểm đo 205,01 MiB, không quy riêng cho từng thuật toán. Xem diagnostics*.json để kiểm tra từng bước.

Đã chạy 9 kiểm thử trước chấm và 2 kiểm tra bổ sung sau chấm. Kiểm lại 216 dòng kết quả từ mảng lưu và SHA-256 khóa. Khóa cục bộ không có dấu thời gian độc lập. Không điều chỉnh thuật toán theo kết quả, không mở AA, không kích hoạt Phase D, không push. Dừng mở rộng theo tiêu chí đã khóa.
