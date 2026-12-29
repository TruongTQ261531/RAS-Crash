# ST-CKMS • Kiểm toán lượt khắc phục hữu hạn

**STOP. Giữ NO_GO_EXPANSION của pilot gốc.** Chỉ hai bản ghi phát triển MAGF-ID. Không có xác nhận độc lập. Hai lượt NoEnd cho RMSE thấp hơn cả hai đối chứng RTS, nhưng chưa hội tụ và không đạt mức giảm 15% so với GF-RTS. Dừng dứt khoát, không mở rộng, không đề xuất xác nhận.

## Những thay đổi đã khóa

- Kiểm tra mã cũ xác nhận spatial.calibrate trả góc dù supported=false và pilot.estimate dùng trực tiếp. temporal.batch dòng 87 khởi tạo bằng tích phân. Giữ nguyên lịch sử. before.json và after.json khớp SHA-256 cho 32 tệp pilot, 5 tệp bàn giao và 18 CSV.
- Chỉ dùng DOT 9,10,11,15,5,7,8,12. Với cả hai mảng, Jacobian có hạng 21/21 nhưng chỉ số bất định cục bộ hướng yếu nhất 0,06496 và 0,09030 rad vượt mức 0,03. Đã loại góc ước lượng trên mọi phương pháp. Dùng hướng danh nghĩa và trừ trung bình từng kênh ở 2–10 s. Góc áp dụng bằng 0. Không xác nhận tự hiệu chuẩn mù.
- Chưa có đặc tả đủ để tái lập duy nhất khởi tạo tuyến tính dải băng gốc. Chọn một cách duy nhất theo quyền được duyệt. Nghiệm RTS sau IRLS là điểm đầu LM và được lưu nguyên vẹn làm đối chứng. RTS cập nhật Gaussian tuyến tính hóa với hiệp phương sai chung của gia tốc góc và tensor rồi truyền thông tin ngược thời gian. Điểm đầu này kết hợp hai nguồn thông tin thay vì chỉ cộng dồn sai số gia tốc góc. Không dùng MRU hay gyro DOT cho estimator. Không neo cuối. Không đổi loss, trọng số hoặc ngân sách.
- Đối chiếu trực tiếp với NPZ lưu cũ cho thấy lưới thời gian và toàn bộ mảng tham chiếu giống từng phần tử. Độ trễ MRU trừ DOT cố định +681/+381 ms. Dùng miền chấm cũ từ 26 s tới trước cuối lưới 2 s tại thời điểm MRU. Không dịch để tối thiểu hóa lỗi. Tất cả phương pháp dùng cùng dữ liệu, không chèn lỗi. Khóa SHA-256 cục bộ trước khi chạy, không có dấu thời gian độc lập.

## Kết quả danh nghĩa

RMSE 3D là căn của trung bình bình phương chuẩn Euclid, đơn vị rad/s. Lợi = RMSE đối chứng trừ RMSE ST, chia RMSE đối chứng để tính phần trăm. Yêu cầu từ 15% và 0,025 rad/s trên mỗi bản ghi ở cả sáu thiết lập tham chiếu, với cả hai đối chứng offline và LM hội tụ. Bản ghi là đơn vị nghiên cứu, các mẫu trong mỗi bản ghi có tương quan.

|Phương pháp|Car C2 bloom square 2|ROSBOT C3 sine fast 2|
|---|---:|---:|
|GF-Int|3,768327|2,061672|
|Skog-ML|0,434920|0,677293|
|SMIMU-Gated|0,299608|0,673288|
|NAA-EKF|0,332358|0,405966|
|GF-RTS|0,330602|0,338371|
|IRLS-RTS|0,303072|0,369972|
|ST-NoEnd|0,282145|0,305302|

|Bản ghi|Đối chứng|Giảm tuyệt đối|Giảm tương đối|Phạm vi giảm qua 6 thiết lập|Đạt hai ngưỡng|
|---|---|---:|---:|---:|---|
|C2|GF-RTS|0,048457|14,657%|14,613–14,702%|Không|
|C2|IRLS-RTS|0,020927|6,905%|6,881–6,929%|Không|
|C3|GF-RTS|0,033070|9,773%|9,746–9,804%|Không|
|C3|IRLS-RTS|0,064671|17,480%|17,450–17,506%|Có|

Sáu thiết lập gồm danh nghĩa, cửa sổ đồng bộ phụ, hai dịch ±5 ms, hai cách lấy nửa đầu hoặc cuối đoạn tĩnh để trừ bias MRU. Chỉ kiểm độ nhạy. Không có cận vật lý xác minh từ các dịch này.

Giữ RTS cố định, chuyển từ LS sang IRLS giúp C2 giảm 8,33% nhưng làm C3 tăng 9,34%. Giữ đầu vào IRLS cố định, thay RTS bằng LM giảm 6,91% ở C2 và 17,48% ở C3. Lợi lớn trên C3 so với IRLS-RTS có một phần bối cảnh là IRLS-RTS kém GF-RTS ở đây. Không cộng hai tỷ lệ. Đối chiếu phụ với đầu ra ST-noRotation cũ đã lưu (0,280541 và 0,307150) cho thấy đổi điểm đầu không cải thiện đồng đều. Không chạy lại nhánh cũ.

|Bản ghi / phương pháp|x|y|z|Gần tĩnh|Quay yếu|Quay mạnh|
|---|---:|---:|---:|---:|---:|---:|
|C2 GF-RTS|0,200794|0,146536|0,217959|0,156965|0,233386|0,526983|
|C2 IRLS-RTS|0,176351|0,201130|0,142477|0,166654|0,212729|0,478363|
|C2 ST|0,137863|0,188487|0,158342|0,134936|0,186387|0,459626|
|C3 GF-RTS|0,034065|0,034962|0,334832|0,140130|0,289166|0,446677|
|C3 IRLS-RTS|0,049161|0,067237|0,360475|0,159988|0,344278|0,478316|
|C3 ST|0,069481|0,074860|0,287710|0,090355|0,289379|0,401805|

Vùng theo chuẩn MRU <0,02, từ 0,02 đến dưới 0,2 và ≥0,2 rad/s. C2 có 3.092 / 7.368 / 3.953 mẫu, C3 có 1.709 / 995 / 2.268. Gần tĩnh chỉ mô tả tốc độ quay. ST thua GF-RTS ở trục y C2, x và y C3, cùng vùng quay yếu C3. Toàn bộ trục theo từng vùng của bảy phương pháp nằm trong results/metrics.csv.

## Kiểm toán số

|Thông số LM|C2|C3|
|---|---:|---:|
|Objective đầu → cuối|187388,138 → 165587,292|1339472,632 → 1178585,752|
|Chuẩn vô cùng gradient đầu → cuối|6373,65 → 266,88|78375,15 → 201,81|
|Chuẩn vô cùng bước cuối (rad/s)|0,017117|0,001650|
|Chuẩn L2 bước cuối|0,169905|0,055838|
|Damping đầu → bước cuối đã nhận|0,001 → 0,000707695|0,001 → 1e−12|
|Bước nhận / lần thử bị loại|60 / 28|60 / 0|
|Mức giảm tương đối cuối|9,56e−6|2,98e−7|
|CPU riêng LM (s)|4,024|0,963|

Cả hai mức giảm cuối còn trên tiêu chí <1e−8. Bộ giải dừng vì hết 60 vòng. Các điểm báo cáo là đầu ra cuối hữu hạn, chưa chứng minh nghiệm tối ưu. Không tăng vòng. trace2.csv và trace3.csv có mọi lần thử, gradient trước bước, damping sử dụng và objective đề xuất. diagnostics lưu gradient sau bước cuối, lịch chi phí và SHA-256 điểm đầu. Peak RSS tích lũy tại điểm đo 203,69 MiB.

Các đối chứng Skog-ML, SMIMU và NAA-EKF là bản thích nghi của pilot. Sau 15 vòng GN, số mẫu có chuẩn gradient trên 1e−6 của Skog và SMIMU ở C2 là 13.100 và 12.522 trên 17.777, ở C3 là 4.056 và 3.859 trên 6.447. Chỉ xem như đối chứng chẩn đoán. Quyết định dựa trên hai bộ làm mịn cùng quyền dùng mẫu tương lai.

## Kiểm chứng

6/6 kiểm thử fixture đạt. Đối chiếu 126 dòng với NPZ, kiểm điểm đầu, ngân sách, hội tụ và SHA-256. Dùng Python 3.12, numpy 2.3.5, scipy 1.17.0, pandas 2.3.3, pytest 9.2.0. Từ thư mục giải nén có thể dùng sha256sum -c evidence.sha256 và python -B verify_saved.py để kiểm ngoại tuyến. Không cần tải dữ liệu. Mã chạy gốc chỉ đọc CSV tại /workspace/scratch/straw. Gói riêng có tín hiệu tham chiếu và dự đoán, không kèm GPS thô.

Nguồn MAGF-ID, Yampolsky et al., Scientific Data 11, 1080 (2024), DOI 10.6084/m9.figshare.26927089.v1, CC BY 4.0 https://creativecommons.org/licenses/by/4.0/. Ghi rõ tệp và commit trong manifest.json. Tín hiệu đã đồng bộ, khử tĩnh và chuyển đơn vị. Không mở AA, không tải thêm dữ liệu, không push.
