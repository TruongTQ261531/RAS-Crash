# RAS-Crash • Kết quả khôi phục khoa học

**Kết luận thực nghiệm.** Sáu đoạn từ sáu bản ghi MAGF-ID giữ riêng đều cho thấy cùng một cơ chế mất đáp ứng gia tốc góc theo trục z. Khi gán bốn kênh ở tầng dưới theo cách đọc hình bố trí ban đầu, tầng này hầu như mất thành phần tuyến tính theo gia tốc góc. Đổi tuần hoàn đúng bốn vị trí theo quy tắc đã khóa khôi phục được đáp ứng. Kết quả ủng hộ một đóng góp thực nghiệm loại B ở phạm vi hai cấu hình C2/C3. Chưa xác lập quyền ưu tiên khoa học hay tính đúng trên phần cứng khác.

**Hệ quả thực hành.** Trước khi gộp hai tầng của mảng, cần lưu bảng ánh xạ kênh sang vị trí và kiểm tra đáp ứng có dấu riêng từng tầng khi có kích thích quay. Ma trận hình học đủ hạng và bộ tối ưu hội tụ vẫn có thể cho kết quả sai có cấu trúc. Một phép nhân đôi tín hiệu gộp cũng nhân đôi cả nhiễu phụ thuộc bình phương tốc độ quay. Khi hai cách gán có phần dư gần bằng nhau, cần đối chiếu bố trí thực thay vì tự động lấy phương án có phần dư nhỏ nhất.

## 1. Khôi phục và kiểm soát

- Commit lịch sử 360ecc5898d7dad0585bd438333a0fc4ad400814 được kiểm tra riêng. Checkout làm việc ở 83c21eaa6dbb3cb6949ae8b08f0039d97e02b720. Công việc mới tách riêng trong sivip_autonomous_recovery.
- Kiểm kê được 5/7 ZIP gồm KMRDS v3, Sync Recovery V2, E0, ST-CKMS Pilot và Recovery. Không tìm được Phase_C_compact.zip và Phase_C_MAGFID_P1.zip. Không dựng lại các bước cũ chỉ để bù hai gói này. Đối chiếu trước và sau khớp 692/692 tệp trong phạm vi kiểm kê. Không mở nội dung Stage AA.
- Giữ nguyên kết luận cũ của K-MRDS, Phase C P2 FAIL, E0 NO-GO, pilot NO_GO_EXPANSION và Recovery STOP. Không thay đổi ngưỡng lịch sử. Không đẩy GitHub, không merge, không nộp bài.
- Dùng MAGF-ID tại 4db09264c293d72406af65f0851509bd34dc2f2e. Tài liệu nguồn và giấy phép CC BY 4.0 theo DataCite được nêu trong DATA.md và logs/attribution.json. Tái dùng 18 CSV cũ. Tải mới thành công 180 CSV trọn tệp, 572.416.364 byte, và 48 phần tệp với tổng 11.040.000 byte. Tổng phần dữ liệu mới sử dụng là 583.456.364 byte. Một phản hồi cho CB2/DOT15 trượt kiểm tra, bị loại và được lấy lại theo Git blob. Tổng thành công trên không phải số đo lưu lượng mạng. Không tải thêm để chọn kết quả.
- Không đưa CSV gốc, tọa độ GNSS, gói riêng cũ hoặc checkpoint ngoài phạm vi vào ZIP. Tệp source_index.csv ghi rõ tên, phạm vi byte, SHA-256 đã dùng và Git blob nguồn. Với phần tệp, chỉ xác minh SHA-256 của đoạn đã nhận và thông tin Content-Range.

## 2. Từ tối ưu đến cơ chế vật lý

Mục tiêu Huber và hình học ban đầu được giữ để chẩn đoán. Ma trận chuẩn Gauss–Newton tại hai điểm dừng cũ có ước tính số điều kiện chuẩn 1 khoảng 3,94 × 10⁷ và 1,33 × 10⁷. Độ cong thay thế của IRLS ở miền tuyến tính của Huber và độ cong bậc hai của thành phần hướng tâm có thể làm bước cũ kém hiệu quả. Bộ giải mới dùng Hessian từng miền, trộn dần với ma trận chuẩn khi cần hướng giảm và tìm bước Armijo. Tiêu chí yêu cầu gradient chuẩn hóa cực đại dưới 10⁻⁵ và phân rã Cholesky thành công trên Hessian cục bộ.

Tiếp tục từ nghiệm lưu cũ hội tụ sau 12 bước trên Car C2 và 6 bước trên ROSBOT C3. Khi khởi tạo lại bằng IRLS-RTS, 44/44 lượt trên 22 bản ghi × 2 cách gán đạt điều kiện sau 19–77 bước, trần 120. Điều kiện này không chứng minh tối ưu toàn cục hoặc đúng dấu. Trên hình học cũ, hai RMSE mới là 0,284085 và 0,304436 rad/s. RMSE đầu tiên cao hơn 0,282145 đã lưu trước đây. Hạ objective không đồng nghĩa hạ sai số vật lý.

Không dùng góc quay tương đối thiếu căn cứ nhận dạng. Chỉ khử trung bình tĩnh và dùng hình học danh nghĩa. Hồi quy thăm dò với MRU-P trên dữ liệu phát triển gợi ý một hoán vị. Từ đó, vị trí kênh đã khóa cho mọi lần chấm mới. Tầng trên theo thứ tự tây bắc, đông bắc, tây nam, đông nam là 8, 7, 5, 12. Tầng dưới theo cách đọc hình 7 là 9, 11, 15, 10. Cách gán thay thế là 15, 9, 10, 11. Không khẳng định bản vẽ sai hoặc tác giả dữ liệu mắc lỗi.

Với X, Y là hai nửa kích thước mặt ngang, mô hình vật rắn dự đoán tín hiệu tầng dưới bị chuyển thành [(Y/X)(ωx² + ωz²) + (X/Y)(ωy² + ωz²)]/2. Tầng trên vẫn đo gia tốc góc αz. Tín hiệu gộp là trung bình hai tầng. Vì vậy, trong miền tuyến tính của tín hiệu gộp chỉ còn hệ số khoảng 1/2. Hệ số đo trên một khoảng hữu hạn vẫn phụ thuộc tương quan giữa tốc độ bình phương và đạo hàm. Không suy từ cơ chế này ra lỗi lắp đặt vật lý, độ mềm khung hoặc đạo hàm góc Euler.

## 3. Tất cả các quyết định

| Tập | Kết quả | Ý nghĩa |
|---|---|---|
| C0, R0, C1, R1 | Phát triển | Xây giả thuyết và khóa ánh xạ. Không tính vào xác nhận. |
| CH0–5 và RH0–5 | FAIL | RH4 trượt đồng bộ. 9/12 đạt đồng thời ngưỡng tương quan và sai số mô hình, cần 10. |
| CB0–2 và RB0–2 | FAIL | Đồng bộ, dự đoán và chỉ tiêu đo đạt. CB0 chọn chỉ số 1 với tỷ số 1,003, không đạt tiêu chí nhận dạng chỉ số 17. |
| F1–F6 | PASS riêng cho phép kiểm từng tầng | 6/6 đoạn chưa dùng, gồm ba Car và ba ROSBOT. Tất cả điều kiện đã khóa trong FACE_STUDY.md đều đạt. |

RH4 cho độ trễ +3,033 s khi mở rộng miền tìm từ ±2 lên ±4 s sau khi thấy lỗi. Chỉ dùng sửa chữa này để chẩn đoán và thiết lập miền cho đợt sáu bản ghi tiếp theo. CH5 có 89 mẫu cuối vượt thời gian tham chiếu, được giữ giá trị biên. Loại chúng trong kiểm tra phụ vẫn làm sai số tăng 4,48% so với 4,58% ban đầu. Hai kết luận FAIL vẫn giữ nguyên.

Trong sáu bản ghi có MRU-P ở lượt thứ hai, giảm RMSE gia tốc góc z gộp ở cả sáu, trung vị theo cặp **49,38%** và **0,04104 rad/s²**. Khoảng phân vị bootstrap mô tả 47,00–64,90%, 10.000 lần lấy lại bản ghi theo từng nền tảng. Khi bỏ lần lượt một bản ghi, trung vị nằm trong 37,58–61,18%. Mức giảm cho ước lượng không gian IRLS và mô hình tiếp tuyến phẳng lần lượt 44,16% và 43,58%. Dự đoán sai lệch theo phương trình vật lý có tương quan trung vị 0,971 và giảm sai số 38,94% so với dự đoán chỉ mất một nửa biên độ.

### Kiểm định tầng dưới trên sáu đoạn mới

| Bản ghi | Hệ số trên | Dưới ban đầu | Dưới sau đổi | RMSE trước → sau (rad/s²) |
|---|---:|---:|---:|---:|
| F1 | 0,940 | −0,021 | 1,076 | 0,219 → 0,020 |
| F2 | 1,073 | 0,078 | 0,979 | 0,048 → 0,017 |
| F3 | 0,875 | −0,012 | 1,015 | 0,220 → 0,029 |
| F4 | 1,011 | −0,013 | 1,000 | 0,693 → 0,027 |
| F5 | 1,154 | −0,054 | 1,073 | 0,582 → 0,052 |
| F6 | 1,065 | −0,013 | 1,064 | 0,403 → 0,027 |

Trung vị hệ số có dấu là **1,038 / −0,013 / 1,039**. Mức giảm RMSE tầng dưới theo cặp là **90,95%** nếu làm tròn từ 90,9450357%, tương ứng trung vị chênh lệch tuyệt đối **0,28752 rad/s²**. Mức giảm bất đồng RMS giữa hai tầng tính thuần từ gia tốc kế là **74,99%**. Các đoạn chấm dài 11,67–12,08 s, dữ liệu lọc 4 Hz và khử trung bình. Không ngoại suy 90,95% ra toàn hành trình hoặc vận tốc góc 3D.

Đạo hàm gyro DOT dùng để chấm, không đi vào ước lượng. Kênh này dùng chung thiết bị với gia tốc kế. Khi chỉ dùng gyro tầng trên để chấm tầng dưới, trung vị giảm 90,62%. Lệch ±1 mẫu vẫn giảm trên 85%. Kiểm tra hậu nghiệm trên sáu bản ghi dài đã dùng với MRU-P ngoài mảng cho hệ số 1,038 / −0,001 / 1,057. Đây là đối chiếu bổ sung, không cộng vào số quan sát mới. Trên RB1 mô hình hướng tâm tầng dưới chỉ giảm sai số 1,3% so với dự đoán bằng 0.

Giữ nguyên dự đoán, nhiễu tham chiếu bất lợi nhỏ nhất có thể làm hòa xếp hạng có RMS 0,0104 rad/s² trên CB1 và 0,0198 rad/s² trên F2. Đây là khoảng cách toán học tới điểm hòa. Không có cận sai số thiết bị đã được hiệu chuẩn cho đạo hàm này. Các bản ghi khác nhau vẫn có thể dùng chung thiết bị, địa điểm và họ chuyển động. Không tính từng mẫu thời gian là một phép lặp độc lập.

## 4. Đối chứng vận tốc góc và giá trị công bố

Trên sáu bản ghi CB/RB với cùng ánh xạ đã đổi, trung vị RMSE chuẩn vector 3D tính bằng rad/s là 0,1113 cho tích phân điều chuẩn miền tần số, 0,1783 cho ST-CKMS, 0,2118 cho EKF, 0,2187 cho RTS, 0,2276 cho IRLS-RTS, 0,3816 cho SMIMU, 0,4151 cho Skog và 2,1472 cho tích phân trực tiếp. Điều chuẩn miền tần số thắng ST-CKMS ở 5/6 bản ghi. Các bản thích nghi ML còn điểm chưa dừng và không đại diện cho tái hiện nguyên bản SOTA. Bác bỏ tuyên bố ưu thế thuật toán loại A.

Bài báo tập trung vào cơ chế đo và chẩn đoán trước khi gộp kênh. Ma trận 12 tài liệu ghi mức truy cập từng công trình. Một số chỉ có metadata hoặc tóm tắt. Hướng đóng góp hẹp đã có bằng chứng trên bản ghi giữ riêng. Tính mới tuyệt đối, nguyên nhân phần cứng và khả năng áp dụng ngoài hai cấu hình chưa được xác nhận.

## 5. Kiểm chứng và bàn giao

- Đối chiếu độc lập bằng công thức hiệu cạnh cho sai khác tối đa 3,54 × 10⁻¹³ ở phép kiểm từng tầng. QR và tích ma trận đầy đủ kiểm tra lại 22 bản ghi từ CSV. Đây là hai cách tính trong cùng dự án.
- Lượt chạy lại từ 198 CSV và 48 phần tệp xác nhận 78 CSV đầu ra, ba quyết định và số lần cập nhật của 44 lượt giải. Các kiểm tra hậu nghiệm tái sinh đúng hai bảng phụ và hai CSV. Năm kiểm thử số đều đạt.
- Bản thảo tiếng Anh dài 8 trang và phụ lục 4 trang. Đã biên dịch bằng lớp Springer Nature sn-jnl có trong kho. Trang hướng dẫn SIViP trả HTTP 503, chưa đối chiếu được yêu cầu mới nhất. Cần tác giả xác nhận khai báo và kiểm tra chuyên môn trước khi nộp.
- Hướng dẫn tái lập ở README.md. Các tệp chính gồm paper/article.pdf, paper/supplement.pdf, REVIEW.md, source_index.csv, tables/, replication_tables/, faces/ và logs/. Kiểm SHA-256 của gói giải nén trước khi tái biên dịch.

**Trạng thái tiếp tục.** Mọi bản ghi vừa chấm đều đã phơi nhiễm. Nếu kiểm tra khái quát hóa, cần một mảng hoặc đợt thu độc lập có sơ đồ kênh được đo trực tiếp và tham chiếu đã hiệu chuẩn. Giữ nguyên sáu đoạn F1–F6 làm bằng chứng lịch sử, không sử dụng lại như dữ liệu mới. Không có dữ liệu giữ riêng bổ sung đã được xác minh trong ngân sách còn lại.
