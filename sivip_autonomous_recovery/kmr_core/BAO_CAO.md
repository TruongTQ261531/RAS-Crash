# KMR-Select và đối ngẫu giữa phần phản đối xứng và vết hướng tâm

**Quyết định nghiên cứu** — Có bằng chứng về một trường hợp mà kiểm tra affine mất khả năng phân biệt. Chưa đủ bằng chứng để tự động thay đổi nhãn cảm biến ngoài thực địa. Giữ nguyên mọi quyết định của các giai đoạn trước.

## 1. Định lý và kiểm thử

Bài báo và Phụ lục S1 xét đủ 24 hoán vị của bốn đỉnh. Với chuyển động chỉ quay quanh z trong thời gian liên tục, hai dấu của gia tốc góc đủ để tách nhãn. Với mẫu rời rạc còn cần quan sát ít nhất một vận tốc góc khác 0. Chẳng hạn, lấy mẫu ω = sin(t) tại t = nπ cho hai dấu của đạo hàm nhưng vẫn giữ nghiệm xoay 180°. Ngoài mô hình phẳng, tích ωxωy có thể che đổi dấu và phản xạ có thể qua phép thử. Phản ví dụ và kiểm thử được giữ lại.

KMR-Select dùng gia tốc, tọa độ danh nghĩa và ước lượng nhiễu lúc nghỉ. Chọn bằng khoảng cách tới tập ma trận hướng tâm và phần dư affine. Tối đa 24 phép gán, chi phí tuyến tính theo số mẫu. Mã -1 là từ chối. Gyro và tham chiếu ngoài chỉ dùng sau khi khóa quyết định. Kiểm tra công thức vết đạt sai lệch tối đa 3,11 × 10⁻¹⁵. Một phép tính khác dùng phân rã QR và chiếu trị riêng đã kiểm tra lại cả 36 bản ghi MAGF-ID.

## 2. Bằng chứng và giới hạn

| Phép thử | Số liệu | Diễn giải |
|---|---|---|
| CB0 | B1 chọn 1 với tỷ số 1,0031. B2, B3, M1 chọn 17 với 1,6082, 5,1215 và 1,5873 | M1 qua 1,50, dưới 2. B2 cũng khắc phục lỗi khi dùng toàn hành trình. |
| Hai nhóm cũ | M1 11/12 và 6/6. B3 11/12 và 4/6. B2 12/12 và 6/6 | M1 từ chối CH4 vì tỷ số 1,2192. Mục tiêu khớp đủ 18 không đạt. 17 là mốc đối chiếu lịch sử. |
| Xoay hai mặt cùng lúc | M1 72/72 MAGF-ID và 40/40 MIMU4444. B2 hòa ở mọi lần | Bốn trường hợp kể cả đồng nhất cho mỗi bản ghi. Nhãn cấy có kiểm soát, các lần xoay cùng bản ghi phụ thuộc nhau. |
| Chỉ đổi mặt dưới | M1 408/432 và B2 432/432 trên MAGF-ID. Cả hai 240/240 trên MIMU4444 | Không thể suy rộng ưu thế sang mọi kiểu lỗi. |
| Mô phỏng | M1 nhận 7.854/16.200, sai 5. FAR 0,0309%, rủi ro trong số đã nhận 0,0637%. B3 nhận 4.020, sai 27 | M1 nhận nhầm 2 lần tịnh tiến thuần và B3 nhận nhầm 4 lần. Cả hai trượt tiêu chí bắt buộc không có lỗi tịnh tiến. |

Đã khóa danh sách trước tải rồi kiểm 140 CSV mới, tổng 346.516.183 byte. MAGF-ID ở commit được chỉ định chỉ có bàn xoay MC1, tham chiếu MEMSense IMU3025. Không có bàn xoay C2/C3 hay encoder trong cây này. Kiểm tra kênh DOT thứ chín riêng, dùng tám góc để so sánh cùng hình học. Dữ liệu MIMU4444 là phần cứng khác đã phân tích trước đây. Chưa có thí nghiệm mới trên các bộ lắp độc lập với sơ đồ nối dây được đo đạc riêng.

## 3. Toàn bộ thời lượng

Trên miền thời gian giao nhau, không ngoại suy, đánh giá 22 bản ghi cũ đầy đủ và 14 bản ghi mới. Có đối chiếu gyro mặt trên cho cả 36, tham chiếu ngoài cho 34, trong đó 4 bản ghi robot C1 chỉ thăm dò. Sáu đoạn F1–F6 vẫn ở bộ hồ sơ trước và trang cuối phụ lục.

- MC1 chọn 17 ở 8/8 theo cả bốn cách. TT4 và TT5 trượt kiểm tra đồng bộ ngoài. Sáu bản còn lại đều giảm cả RMSE gia tốc góc và bất đồng hai mặt so với bản vẽ. Trung vị mức giảm từng bản ghi lần lượt là 93,69% và 96,59%. Kết quả đạt ngưỡng 6/8 của nhóm. Cải thiện này đo tác dụng đổi nhãn chung cho cả bốn cách.
- C1 chỉ đạt 1/6 theo quy tắc chính. Bốn bản ghi robot lệch đồng hồ khoảng 19 giây nên mất đoạn nghỉ chung theo quy tắc gốc. Căn chỉnh bổ sung bằng gia tốc cho kết quả thăm dò 5/6 nếu gộp. Không công nhận C1 là đối chứng âm đã biết đúng. Với 22 mặt trên C2/C3 giả định đúng, B3 giữ nguyên 13 và từ chối 9. M1 giữ nguyên 19 và từ chối 3 khi cố định mặt dưới ở 17. Khi neo ở bản vẽ, M1 đề nghị đổi 7 và từ chối 15. Không gán FAR thực địa từ nhãn chưa được đo.
- Đồ thị giữ toàn bộ dấu quan sát được. Sau đổi nhãn, tỷ lệ vết dương vẫn là 43,31% ở CB0 và 9,86% ở TT0. Không thể khẳng định mọi mẫu đo đều thỏa bất đẳng thức lý tưởng.

## 4. Bàn giao

Bản thảo và phụ lục ở paper/. Đọc README.md để kiểm bằng bash verify.sh. decision.json lưu các tiêu chí, full.csv lưu từng bản ghi và từng kênh đối chiếu. Hồ sơ trước khớp 475/475 mục SHA-256 và 692 tệp lịch sử. Chưa push, mở Stage AA hay nộp bài. Bước xác nhận vật lý độc lập được tách trong HARDWARE_REPLICATION_PROTOCOL.md.
