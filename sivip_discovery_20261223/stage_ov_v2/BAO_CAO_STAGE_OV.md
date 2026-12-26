# K-MRDS v2.0 — Báo cáo thực nghiệm và bàn giao

**SUBMISSION_HOLD · AUTHOR_REVIEW_REQUIRED**

Không đạt mục tiêu Accept hay Strong Accept. Mỗi giả thuyết H-V2 đều trượt ít nhất một điều kiện đã khóa. Không nâng cấp phương pháp thành lựa chọn mặc định. Có thể phát triển thành nghiên cứu thực nghiệm về khoảng cách giữa phát hiện lỗi và quyết định sửa tín hiệu.

## A. Công việc

Kiểm tra commit 30d96c1d4ea2bd1654751334837bc52d2072c5a2, bộ Stage N, đối soát kết quả G–M, xây dựng mô hình toán, cài đặt và kiểm thử, huấn luyện trên mô phỏng, khóa nội bộ, đánh giá trên hai bản ghi mới, kiểm toán số, viết và biên dịch bản thảo, thử gói đã giải nén. Không push, merge vào main, gửi tạp chí hay công khai dữ liệu.

## B. Tệp

Toàn bộ sản phẩm mới thuộc sivip_discovery_20261223/stage_ov_v2. O–V lần lượt là kiểm toán, lý thuyết, thuật toán, đối chứng, phát triển, đánh giá mới, xác minh và bản thảo. FILES.sha256 liệt kê từng tệp. Không sửa 706 đường dẫn đã theo dõi. Xem O/before.sha256 và O/after.sha256. Bản ghi gốc nằm ngoài Git.

## C. Tổng hợp P0–P2

Nhóm ưu tiên dưới đây là cách phân loại công việc để bàn giao. Kết quả khoa học và trạng thái thi hành được báo riêng.

| Work item | Previous status | New status | Evidence | Remaining issue |
|---|---|---|---|---|
| P0 bảo toàn và kiểm toán | v1.3, promotion thất bại | PASS số học, giữ FAIL | O/identity.json và O/signed_rank.csv | Thiếu log dừng cũ |
| P0 nhận dạng | Hai thế giới | PASS có điều kiện | P/THEOREMS_AND_PROOFS.tex | Giả định neo có thể sai |
| P0 lựa chọn | Không có chọn thích nghi | Cài đặt xong, FAIL ưu thế | Q/router.py và T/primary.csv | TB2 tốt hơn |
| P0 đối chứng | 14 phương pháp lịch sử | PASS triển khai | R/BASELINE_REGISTRY.csv | HOLD tối ưu hóa |
| P1 kiểm tra độ bền | Ít dạng lỗi | PARTIAL | S/ROBUSTNESS_RESULTS.csv | Mô phỏng |
| P1 kiểm chứng mới | Urban03 bị chặn | Đã chạy, FAIL 6 giả thuyết | T/gates.csv | Cùng xe |
| P1 tham chiếu | KVH dịch trung vị | BLOCKED | S/REFERENCE_CORRECTION_REPORT.md | Không có lát Urban02 |
| P1 ưu tiên khoa học | Chưa xác minh toàn văn | BLOCKED | O/SOURCE_VERIFICATION_LOG.json | Cần quyền truy cập nguồn |
| P2 kiểm toán và artifact | Dẫn xuất lịch sử | PASS phạm vi mới | CLEANROOM_RECEIPT.json và U/RAW_REPLAY.json | Chưa tái lập bên ngoài |
| P2 bài báo | v1.3 | PDF hoàn tất, HOLD | V/main.pdf | Tác giả và yêu cầu SIViP |

## D. Tính mới

Tám công trình gần nhất được lập bảng O/RELATED_WORK_VERIFIED.csv. Có thêm 36 đầu mối chưa xác minh trong O/SEARCH_LEADS.csv. 43 truy vấn DOI, OpenAlex, Crossref, toàn văn, nguồn dữ liệu và chính sách gặp 403. Mô hình chuyển trạng thái, chọn chuyên gia, ước lượng bền vững và kiểm duyệt đều có tiền lệ. Không đủ căn cứ tuyên bố đầu tiên hoặc ưu thế tổng quát.

## E. Toán học

Từ chặn độ dốc, sai lệch giờ và các mẫu lân cận, xây dựng miền giá trị khả thi cho từng cảm biến. So sánh chênh lệch tổn thất bình phương tại hai đầu miền để quyết định sửa có lợi trong mọi trường hợp thuộc miền hay không. Đã chứng minh điều kiện loại trừ một báo cáo, sai số khi miền bị lệch và giới hạn hai thế giới. Kiểm tra lại chuẩn hóa Student, giới hạn Huber, bước nội suy và phản ví dụ. Không có bảo đảm hội tụ toàn cục. Xem P và bản phụ lục.

## F. Thuật toán

Bộ phát hiện tìm khoảng bất thường từ dữ liệu quan sát. Mô hình ridge dự đoán tổn thất tuyệt đối cho 11 lựa chọn. Selective dùng phiếu quy lỗi, độ tin cậy tương đối và điều kiện miền khả thi, giữ nội suy sơ cấp nếu từ chối. Có cả quy tắc vật lý, chuyển cứng, trộn mềm, mô hình hai trạng thái, GCL và hỗn hợp kiểm duyệt RCL. Ngưỡng 0,35 là điểm quyết định. Chưa hiệu chuẩn xác suất. Xem Q/METHOD_SPECIFICATION.md.

## G. Dữ liệu

192 tín hiệu mô phỏng huấn luyện, 216 tín hiệu mới để sàng lọc gồm 27 tình huống. Hai bản ghi Boreas-RT Skyway và Regional không có trong nhật ký sử dụng trước. Đã khóa mã, tham số và giao thức trước khi tải 12 tệp, tổng 56.500.170 byte. Trần còn lại tối đa 13.065.439 byte trước các khoản chưa đo. Không tải lại. Hai lượt trên cùng xe, tuyến đã biết, 21 đoạn được xét, 20 đoạn đủ điều kiện. Mỗi đoạn 3 giây, hai trục, chín tình huống. Đích là tín hiệu sơ cấp trước khi chèn lỗi. Chỉ các khoảng mất dữ liệu lịch sử là quan sát tự nhiên. Các lỗi nặng đều nhân tạo.

## H. Kết quả thực nghiệm

T/ALL_METHOD_RESULTS.csv có 11.520 dòng, T/EVENT_LEVEL_RESULTS.csv có 360 dòng, T/SELECTIVE_RISK_RESULTS.csv có 2.880 dòng. S/ROBUSTNESS_RESULTS.csv có 9.072 dòng. T/STATISTICAL_ANALYSIS.csv chứa đầy đủ so sánh ghép cặp. Rủi ro chính lấy trung bình RMSE từng khoảng lỗi cho sáu tình huống có trọng số bằng nhau. Bảng sau theo thứ tự Regional rồi Skyway.

| Phương pháp | Yaw R rad/s | Yaw S rad/s | Ngang R m/s² | Ngang S m/s² |
|---|---:|---:|---:|---:|
| AB | 0,02802 | 0,01496 | 0,3938 | 0,6912 |
| B2 | 0,02424 | 0,02302 | 0,3682 | 0,4428 |
| TB2 | 0,01974 | 0,00799 | 0,3688 | 0,5534 |
| Markov | 0,01966 | 0,00799 | 0,3674 | 0,5519 |
| Selective | 0,02384 | 0,00995 | 0,3816 | 0,5770 |

## I. Đối chiếu v1.3

v1.3 là bản thảo mô tả AB. Trong 440 ca lịch sử có 340 dự đoán AB trùng v1 theo kịch bản. Trùng toàn bộ 312 ngoài F4 và F7, bao gồm 32 ca yaw F5 và 32 ca yaw F8. 17/18 trung bình nhóm–trục cho 92 khoảng mất dữ liệu tự nhiên nghiêng về Gaussian. H1–H4 vẫn PARTIAL, promotion FAIL. H2 hồi quy 11,13% vượt mức 5%. Chỉ so trực tiếp AB và v2 trên cùng dữ liệu mới. Không coi hai giao thức là tương đương.

## J. Đối chứng

Selective tốt hơn AB trong bốn tổ hợp nhưng đều thua TB2. B2 độc lập tốt hơn Selective ở cả hai phép thử gia tốc. Hiệu quả tùy tỷ lệ bước và giữ mẫu, xem O/prevalence.csv và T/prevalence.csv. Chỉ số thu hồi lợi ích so với phương pháp cố định tốt nhất là 36,1% cho yaw Skyway và 1,7% cho yaw Regional, âm ở cả hai trục ngang. Oracle chỉ dùng sau đánh giá. Chi phí CPU trung vị khoảng 0,73 ms cho phát hiện, 0,50 ms cho B2 và 38 ms cho AB. Không suy diễn độ trễ trực tuyến.

## K. Giả thuyết

Số điều kiện đạt trên tổng số lần lượt là 3/8, 30/48, 6/8, 4/12, 6/12 và 1/12. Cả sáu kết luận chung đều FAIL. Đã tái tính 210 so sánh cũ với Wilcoxon và Holm. Hai lượt xe không đủ cho kiểm định quần thể mới. Phân tích bỏ từng cửa sổ chỉ mang tính nhạy cảm. Không có bằng chứng tương đương thống kê.

## L. Độ bền số

140 phép giải kiểm tra 5, 10, 15, 30 và 50 vòng lặp với hai khởi tạo. Trong 91 ca AB mới chạm 15 vòng chỉ một ca đạt dung sai ở vòng cuối, 43 ca vẫn chưa đạt sau 50. 53 ca RCL chưa đạt dung sai được giữ nguyên. Quy tắc làm tròn khoảng cách thời gian tới micro giây ổn định hơn tại biên 15 ms nhưng không làm thay đổi dự đoán trên 360 ca mới. Chưa phân giải được nguyên nhân dừng cho 174 ca lịch sử.

## M. Thất bại

F1 chồng lấn khoảng lỗi cao nhưng chỉ quy đúng cảm biến ở khoảng 32–60% số mẫu bị tác động. Trên 764 mẫu gia tốc ngang mà phép kiểm tra ủng hộ thay thế, 461 đích nằm ngoài khoảng giả định và 369 thay đổi có hại. Trên yaw tương ứng có 1.363 mẫu và không có thay đổi có hại trong nhóm đó. Không suy rộng cho mọi can thiệp. Lỗi khỏe gia tốc Skyway và mất mẫu yaw Skyway vượt mức cho phép.

## N. Giới hạn

Đích trước chèn lỗi ưu ái giữ nguyên sơ cấp. Cả hai lượt xe mới đều không có tham chiếu vật lý độc lập. Chỉ ba cửa sổ yaw có mặt nạ cắt ngưỡng đơn thuần khác rỗng. Hai cấu hình NavINST lịch sử cùng Urban02. Chưa thể xác minh Livox theo bản ghi hoặc vận chuyển gia tốc tham chiếu KVH sang Xsens. Chưa kiểm tra lỗi phần cứng nghiêm trọng tự nhiên.

## O. Phản biện

Bảng 28 tiêu chí ở phần cuối. Đánh giá nội bộ −2 cho đề xuất thuật toán. Nên giữ bài để tác giả cân nhắc cách trình bày kết quả âm và giá trị của điều kiện nhận dạng. Chưa đủ cơ sở ưu tiên biên tập cao.

## P. Bản thảo và gói kiểm chứng

V/main.pdf 9 trang, V/supplementary_material.pdf 4 trang kèm mã nguồn, bản đồ tuyên bố và tài liệu nộp bài dự thảo. V/reviewer_artifact.zip đã kiểm CRC, SHA-256, chạy tách biệt và biên dịch lại. 17 kiểm thử lịch sử và 7 kiểm thử mới đạt. Tái lập T từ raw cache trong môi trường Python độc lập khớp tuyệt đối ngoài thời gian và bộ nhớ. Không có tái lập raw Stage M tại đây.

## Q. Tác giả xác nhận

Cần xác minh tác giả, đơn vị, ORCID, liên hệ, đóng góp, tài trợ, quyền sử dụng, xung đột, đạo đức, đồng thuận, công bố dữ liệu và hỗ trợ AI. Không tự khai đã được con người xác minh. Kiểm tra giới hạn trang, phản biện ẩn danh, lập chỉ mục theo năm và ngành, lựa chọn xuất bản và phí. Xem V/author_actions_required.md.

## R. Tái lập

Tại thư mục giải nén mới dùng Python và các gói trong requirements.txt. Các lệnh chi tiết có trong README_REVIEWER.md.

    python review.py
    (cd V && bash build.sh)
    python -m T.field ../run/raw ../run/field
    python -m T.analyse
    python -m U.derive
    python -m U.verify

Hai lệnh đầu dùng gói đã giải nén. Các lệnh sau cần bộ nhớ đệm đúng mã băm T/inputs.json và thư mục chạy mới. Không tải thêm hay khóa lại giao thức.

## S. Phần còn thiếu

Urban03 chưa xác thực. Không có dữ liệu hiệu chỉnh NavINST cần thiết trong hạn mức. Còn thiếu toàn văn và quy định trực tiếp, đánh giá trên xe mới, xác minh ngoài nhóm tác giả và hiệu chuẩn xác suất. Chưa đạt điều kiện nộp bài.

Kích hoạt IMPLEMENTATION_COMPLETE, NUMERICAL_VERIFICATION_PASS trong phạm vi kiểm tra số, MANUSCRIPT_BUILD_PASS, REPRODUCIBILITY_PASS trong phạm vi đã ghi, AUTHOR_REVIEW_REQUIRED và SUBMISSION_HOLD. Không kích hoạt DEVELOPMENT_VALIDATION_PASS, PROSPECTIVE_VALIDATION_PASS, SCIENTIFIC_EVIDENCE_PASS hay SUBMISSION_READY.

# Đánh giá nội bộ theo từng tiêu chí

Điểm có dấu * lấy từ nhận xét v1.3 do người dùng cung cấp hoặc tiêu chí tương ứng trực tiếp. Các điểm còn lại do tôi tự đánh giá, kể cả toàn bộ cột v2.0. Đối chiếu chung với O/RESEARCH_BASELINE_AUDIT.md và bản PDF Stage N. Thang điểm từ −3 đến +3. Không cộng trung bình.

| Criterion | v1.3 score | v2.0 score | Evidence of improvement |
|---|---:|---:|---|
| SIViP scope alignment | +3* | +3 | V/main.tex, khôi phục tín hiệu ngoại tuyến |
| Research motivation | +1 | +2 | O/prevalence.csv, điểm đổi ưu thế giữa bước và giữ mẫu |
| Research gap | −1* | 0 | O/RESEARCH_GAP_AND_CONTRIBUTIONS.md, tách phát hiện và can thiệp |
| Originality | −2* | −1 | O/NOVELTY_FALSIFICATION_REPORT.md, chưa xác nhận ưu tiên |
| Theoretical contribution | 0 | +1 | P/THEOREMS_AND_PROOFS.tex, miền khả thi kiểm chứng được |
| Mathematical correctness | +2* | +2 | P/THEORY_NUMERICAL_VERIFICATION.csv, điều kiện cục bộ |
| Algorithmic contribution | −1 | −1 | T/primary.csv, thua TB2 ở bốn tổ hợp |
| Identifiability analysis | 0 | +2 | U/conditional.csv, đối chiếu vi phạm miền |
| Automatic fault recognition | −1 | 0 | T/detection.csv, còn bỏ sót quy lỗi |
| Adaptive estimator selection | −2 | −1 | T/regret.csv, tỷ lệ thu hồi âm cho gia tốc |
| Uncertainty estimation | −2 | −1 | U/confidence_bins.csv, chưa hiệu chuẩn xác suất |
| Ablation quality | 0 | +1 | R/COMPONENT_ATTRIBUTION.csv, có tương tác, chưa toàn phần |
| Baseline competitiveness | 0 | +2 | R/BASELINE_REGISTRY.csv, detector chung, hỗn hợp kiểm duyệt |
| Dataset quality | 0 | +1 | S/DATASET_AND_EXPOSURE_REGISTRY.csv, thêm hai lượt |
| Ground-truth validity | −1 | −1 | S/REFERENCE_CORRECTION_REPORT.md, mục tiêu trước chèn lỗi |
| Statistical rigor | +1 | +1 | T/STATISTICAL_ANALYSIS.csv, đối chiếu ghép cặp, hai cụm |
| External validity | −1* | −1 | T/windows.csv, v2 chỉ thử trên một xe đã biết |
| Practical significance | −1* | −1 | T/primary.csv, đối chứng đơn giản tốt hơn |
| Numerical robustness | −1 | −1 | U/AB_CAP_DIAGNOSTIC.csv, vẫn gặp giới hạn vòng lặp |
| Computational efficiency | 0 | −1 | T/EVENT_LEVEL_RESULTS.csv, nhiều lần giải tốn CPU |
| Reproducibility | +2* | +2 | U/RAW_REPLAY.json, lặp độc lập trong cùng môi trường máy |
| Scientific transparency | +3* | +3 | T/HYPOTHESIS_VERDICT_MATRIX.csv, giữ mọi thất bại |
| Literature completeness | −2* | −2 | O/SOURCE_VERIFICATION_LOG.json, truy cập bị chặn |
| Academic writing | 0 | +1 | V/main.tex, giảm mã nội bộ |
| Figure and table quality | 0 | +2 | V/waveforms.pdf và V/phase.pdf, thêm sóng và miền lỗi |
| Technical formatting | 0 | +1 | V/main.pdf, 9 trang, hướng dẫn hiện hành chưa xác minh |
| Submission readiness | −2 | −2 | V/author_actions_required.md, chờ con người |
| Editorial priority | −2* | −2 | U/EDITORIAL_PRIORITY_ASSESSMENT.md, chưa chứng minh lợi ích thêm |

Khuyến nghị tổng thể với tư cách bài đề xuất thuật toán vẫn là Reject (−2). Giá trị nổi bật nhất là phép kiểm tra trực tiếp khi nào điều kiện lý thuyết cho phép sửa mẫu nhưng miền giả định không chứa tín hiệu đích. Xem U/ADVERSARIAL_REVIEW.md và U/EDITORIAL_PRIORITY_ASSESSMENT.md để biết mô phỏng quyết định biên tập.
