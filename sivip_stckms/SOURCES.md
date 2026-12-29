# Preflight • hồ sơ phạm vi
Bản ưu tiên SHA256 0240df019bd76367d7a38296824106c828c65617abc8386e97d8b094485e1e66. Google Docs 1aNgeq4y0rc_a0jmxpEFqMUu5v4nfhJ_WQ1UEz_8cF_A bản text a3c48e9d1f199a16db276f8dadd6c5e25b4be9a3a4ef5253e442a61ef465f6bb. Không áp dụng 12 lượt, bàn xoay hoặc sàn giả định. Dữ liệu phát triển duy nhất C2 car và C3 robot.

Yampolsky et al., Scientific Data 11, 1080 (2024), https://pmc.ncbi.nlm.nih.gov/articles/PMC11450167/ Tables 1–4, Figs 4,5,7. DOI 10.6084/m9.figshare.26927089.v1 https://api.datacite.org/dois/10.6084/m9.figshare.26927089.v1 rightsList CC BY 4.0 https://creativecommons.org/licenses/by/4.0/ (API Figshare license null). Dữ liệu từ ansfl/MAGF-ID theo commit trong manifest. Trừ một lần khỏi toàn nhịp L,W,H theo văn bản. Chọn x=L, y=W theo chú thích màu hình 4–5, dấu theo hình 7. Tỷ lệ ngang minh họa sơ đồ không xác nhận độc lập quy ước chiều dài. Không tối ưu hướng theo MRU.

|Nguồn|Đã xem|Phạm vi giao và phân biệt|
|---|---|---|
|Schopp et al. 10.1109/TIM.2016.2549758|Crossref và Semantic Scholar, đóng, IEEE 202 rỗng|Tự hiệu chuẩn mảng đã có. Không xác minh đủ ràng buộc và loại kích thích của bài, không nhận đóng góp mới ở hiệu chuẩn.|
|Maynard & Vikas https://arxiv.org/pdf/2108.09834|PDF|NAA-EKF xét nhiễu quá trình và quan sát phụ thuộc hình học. So với EKF/RTS dùng hiệp phương sai chung suy từ ma trận đo. Không nhận tái lập code.|
|Skog et al. https://arxiv.org/pdf/1509.06494|PDF|Concentrated ML khử biến tuyến tính, Gauss–Newton và dấu khi thiếu gyro. Dùng phần gia tốc kế, chọn nhánh theo tích phân.|
|Libero & Klein https://arxiv.org/pdf/2510.08161|PDF|SMIMU trên MAGF-ID, hiệu nửa cặp đối xứng, LS và kiểm định từng thành phần (54–60 và Alg 1). Chỉ so phần tốc độ, không lấy gyro/attitude.|
|Lu 10.1088/1361-6501/ae131d|Tóm tắt Crossref|Tối ưu cấu hình, ràng buộc trực giao gia tốc tiếp tuyến/hướng tâm. Mảng cố định ở đây, không so mức cải thiện định vị.|
|Chang 10.1088/1361-6501/adc9cf|Tóm tắt Crossref|Mô hình 12 trạng thái định vị, vận tốc, hướng và tốc độ góc. So với làm mịn chỉ tốc độ góc, chưa loại trừ tương đương.|

Chưa xác lập novelty. Mô hình a_i=f+[alpha]×r_i+(wwᵀ−||w||²I)r_i. Tensor đối xứng không phân biệt ±w. Đạo hàm và neo tĩnh chỉ hỗ trợ chọn dấu khi có thông tin. Mô hình affine nới lỏng có hạng 12, phần dư trực giao cũng có thể là uốn hoặc lỗi hình học. Định chuẩn bằng hiệu tĩnh và phép quay tương đối, không giải bias tuyệt đối. Hạng hình học không suy ra hạng hiệu chuẩn. Chỉ cho phép kiểm tra khả năng nhận dạng thực khi có mẫu.
