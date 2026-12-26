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
