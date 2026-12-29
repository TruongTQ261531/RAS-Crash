# T4b — Kiểm toán bản thảo PAA và Table 6

**Table 6 = UNBLOCKED** · **Nhánh A** · **T5 = HOLD** · Mô hình mặc định `M1_IMU_HistGB`.

| Điều kiện mở bảng | Kết quả | Hồ sơ |
|---|---|---|
| Xác minh lại bộ test hiện tại | PASS · 8/8 đạt, 0 skip, 0 fail, mã thoát 0 | [Log pytest nguyên văn](t1_unit_test_verification.log) |
| SHA-256 trước và sau cùng xác minh PAA | PASS · 8/8 tệp T1 và 65/65 tệp bảo vệ, không thêm, mất hoặc đổi tệp | [Trước](sha256_before.json) · [Sau](sha256_after.json) · bảng từng tệp cuối báo cáo |
| Đối chiếu chính giữa CSV và audit T1 | PASS · đúng hai cặp chính, giao thức, điểm, CI và quyết định Nhánh A | [Nhật ký xác minh](verification.log) |

## Thứ tự và phạm vi xác minh

1. Đã chụp mới các đường dẫn và SHA-256 trước khi chạy pytest. Danh sách gồm cả hai manifest PAA và T1. Hai ảnh chụp lần này độc lập với bản ghi lịch sử trong JSON của T1.
2. Đã đọc `tests/test_t1_aug_controls.py`, các import và điểm gọi liên quan. Tệp dùng hàm pytest, fixture `tmp_path`, `monkeypatch`, dữ liệu tổng hợp và đối tượng giả. Các khóa bị cấm được kiểm tra trên Mock trước khi tới nguồn. Kiểm thử manifest sử dụng tệp tạm và chặn giải tuần tự. Các phép fit dùng mô hình giả. Module T1 được import để kiểm tra hàm, điểm vào `run()` được bảo vệ bởi điều kiện `__main__`.
3. Đã thực thi duy nhất bộ unit test dưới đây từ gốc repo trong môi trường dự án, tắt nạp plugin ngoài và đặt thư mục tạm bên trong thư mục bản thảo.

```sh
python3 -B -m pytest -p no:cacheprovider tests/test_t1_aug_controls.py -v
```

**Đây là xác minh lại bộ test hiện tại.** Hồ sơ gốc không lưu kết quả kiểm thử của lần chạy T1 ban đầu. Log mới chỉ chứng minh kết quả trong lần xác minh này. SHA-256 của tệp kiểm thử là `a688e8decfaf8e7e55a3b07efed3d69b22847572834d5fdc161c609495aa6eb2`.

4. Sau khi pytest đạt, đã xác minh bundle ở chế độ chỉ đọc số tổng hợp, đối chiếu CSV/JSON rồi chụp lại SHA-256 trong khối `finally`. Chỉ sau khi cả ba điều kiện đạt mới sinh Table 6. Đã kiểm tra lại toàn bộ 73 tệp khi hoàn tất PDF.

## Nguồn và phạm vi

- Hướng dẫn tiếng Việt T4b, SHA-256 `13b5419b3d6612efdeab8fd28a69233b56aa8da67017286b8c64fe022867037d`.
- Bản thảo tiếng Anh T4a, SHA-256 `59f7d68f2bb2734d6174c1ba6c717b8b26efd7086a100833548b1547f6d18955`.
- **PASS** cho `python3 scripts/verify_paa_bundle.py --aggregates-only`. Đã xác minh 49 tệp bảo vệ, 15 tệp trong bundle PAA, 340 ô bảng, 3 PDF vector và 3 PNG. So sánh số chưa làm tròn dùng `atol=1e-12, rtol=0`.
- **65/65 tệp không đổi**. Đối chiếu đường dẫn và SHA-256 hiện tại của 49 tệp báo cáo, 15 thành viên bundle và chính manifest PAA với cả hai bản chụp `before` và `after` trong hồ sơ T1. Mọi đầu ra T4b nằm ngoài các cây thư mục được bảo vệ.
- Trong T4b có **0 lệnh chạy lại thí nghiệm, 0 lần truy cập tập test**. Chỉ sử dụng số tổng hợp đã lưu cho kết quả đánh giá đã khóa. Không đọc chỉ mục phân chia, dữ liệu sự kiện, checkpoint hay dự đoán riêng. Không chạy T2 hoặc Q5, không triển khai v3.2, không đóng gói T3b và không push. M1_IMU_HistGB giữ mặc định. T5 và PDF v1 tiếp tục HOLD.

## Đối chiếu hồ sơ T1

Tất cả đường dẫn dưới đây thuộc `reports/qaf_sv_t1_aug_diag/`. Trạng thái PASS của từng phép đối chiếu chỉ áp dụng trong phạm vi ghi ở cột cuối.

| Tệp | Kết quả | Bằng chứng |
|---|---|---|
| `evidence.sha256` | PASS | 7/7 thành viên đúng SHA-256, danh sách khớp thư mục khi loại manifest. |
| `t1_audit.json` | PASS (số liệu) | SHA-256 hợp lệ, mã nguồn T1 khớp `script_sha256`. Kết quả kiểm thử hiện tại được lưu riêng. Các trường `cal_checks=600`, `over_budget=0`, `test_indices_accessed=false`, `unchanged=true` và danh sách khóa train/tune/cal cùng groups nhất quán. |
| `t1_calibration_check.csv` | PASS | 600/600 dòng đúng ngân sách, 0 vượt ngân sách FP. Cả 420 dòng gốc khớp số âm tính, ngân sách và số FP của `qaf_sv_v3_1/calibration.csv`. |
| `t1_means_tune.csv` | PASS | 648 dòng, 9 cấu hình, đúng phân vùng, cặp kịch bản và giao thức. Các giá trị dùng trong so sánh cặp và hoán vị khớp theo khóa. |
| `t1_paired_ci_tune.csv` | PASS | 864 dòng. Đối chiếu hai vế, hiệu recall, AP, FPR và thứ tự cận. Khớp cả 6 bản ghi degraded và 12 tradeoffs trong JSON, kể cả khoảng tin cậy và điều kiện quyết định. |
| `t1_video_shuffle_tune.csv` | PASS | 768 dòng. Kiểm tra điểm gốc, chênh lệch, trung bình ba seed và 16 bản ghi shuffle trong JSON. |
| `t1_sensitivity_5050_tune.csv` | PASS | 72 dòng của riêng M1_IMU_HistGB_aug_5050. Đối chiếu riêng với các dòng so sánh có dùng cấu hình này. |
| `T1_DIAGNOSTIC_SUMMARY.md` | PASS | SHA-256 hợp lệ. Kết luận Nhánh A và ghi chú về cách chọn mô hình phù hợp với JSON. |

JSON chứa 34 bản ghi kết quả chọn lọc. Với phần còn lại, kiểm tra tính nhất quán giữa các CSV, không tái tạo khoảng tin cậy từ dữ liệu sự kiện. Theo hồ sơ đã lưu, 403 ngưỡng khớp chính xác và 17 ngưỡng M4 lệch tối đa 1.11 × 10⁻¹⁶. Có 8 thay đổi ở biên nếu dùng trực tiếp số thực lưu cũ. T1 đã tính lại ngưỡng trên cal và dùng phép so sánh nghiêm ngặt, giữ đủ 420 số đếm FP. Hồ sơ cũng ghi 12 lượt bootstrap thiếu lớp (0, 0, 9, 2, 1 theo fold) được thay bằng lượt tiếp theo trong cùng chuỗi ngẫu nhiên. T4b không thực hiện lại các phép tính đó.

## Table 6 và diễn giải

Bảng nằm ở trang 12 của [bản đọc thử](reading_proof.pdf). [Mã tạo bảng](render_table6.py) lấy số từ các CSV đã đối chiếu, chỉ dùng các hàng `partition=tune`, `mode=post_event_verification`, `alpha=0.02` và `scenario_protocol=True`. Phần chính dùng `imu_degraded` với `cal_shifted`. FPR danh nghĩa 2% khác với FPR thực đo bên dưới. Hiệu và cận CI dùng trực tiếp các trường delta chưa làm tròn, nhân 100 rồi hiển thị ba chữ số thập phân.

| Mô hình | Recall (%) | FPR thực đo (%) | ΔRecall của M6 so với hàng, điểm phần trăm [CI 95%] |
|---|---:|---:|---:|
| M6_QREF_jitter | 70.149 | 0.848 | N/A |
| M1_IMU_HistGB_aug | 71.493 | 1.002 | −1.343 [−3.777, +0.619] |
| B1_EarlyConcat_aug | 68.657 | 0.963 | +1.493 [−1.036, +3.960] |

Hai CI chứa 0. Chưa chứng minh lợi thế recall của M6 trước từng đối chứng khi khớp lịch tăng cường dữ liệu. Kết quả không xác nhận tương đương hoặc tác động nhân quả. Tập `tune` cũng phục vụ lựa chọn M6*, nên so sánh này chỉ mang tính thăm dò và không thể đối chiếu trực tiếp với Tables 1–2 của v3.1.

Đã đưa riêng M1 50/50 vào phần A, clean và blur với `cal_clean` vào phần B, hoán vị trong lớp dưới suy giảm IMU với `cal_shifted` vào phần C. Cả hai tệp phụ đều có và đã đối chiếu. Các phân tích này không quyết định Nhánh A.

## Kiểm tra bản thảo

- **Abstract cuối cùng 201 từ, PASS** trong khoảng 150–250. Đếm nội dung macro `draftabstract` bằng `str.split()`. Mỗi cụm nối bằng gạch ngang hoặc số có dấu tính một từ. Số 204 trong lần kiểm tra đầu thuộc bản trước khi điền Table 6.
- Đã cập nhật Abstract, §5.7, Table 6 và §7. Đã đối chiếu số trong PDF với CSV và kiểm tra trực quan trang Abstract, §5.7 và Table 6. Nguồn bảng khớp kết quả sinh lại từ dữ liệu đã lưu. Các Tables 1–5 và Figures 1–3 vẫn tham chiếu trực tiếp hồ sơ PAA gốc.
- PDF 14 trang là bản đọc thử bằng lớp `article`, biên dịch thành công hai lượt pdfLaTeX, không có tham chiếu chưa xác định hoặc tràn hộp. Chưa xác minh bản dàn trang nộp bằng `sn-jnl`. Tệp chính giữ cấu hình Springer.
- Có thể đối chiếu số tổng hợp bằng `python3 reports/paa_manuscript_t4b/reconcile.py` và kiểm tra nguồn bảng qua `render_table6.py`. Các công cụ này không chạy mô hình.

## Tác giả cần hoàn tất trước T5

Cần bổ sung thông tin tác giả và cơ quan, Funding, Competing interests, Author contributions (CRediT) và các công cụ tạo sinh đã dùng trong các lượt soạn thảo trước. Xác nhận kiểm duyệt độc lập văn bản, số liệu, mã, tài liệu tham khảo, điều khoản dữ liệu, khai báo AI và bản dàn trang chính thức trước khi nộp.

## SHA-256 theo từng tệp

| Tệp | Trước | Sau | Khớp |
|---|---|---|---|
| `reports/paa_paper_bundle/PAA_DATA_AVAILABILITY_AND_REPRODUCIBILITY.md` | `b7eb935a99a4ffc142eb449d7e9eab85c7dc2786b03149773624d0ce8f39709d` | `b7eb935a99a4ffc142eb449d7e9eab85c7dc2786b03149773624d0ce8f39709d` | PASS |
| `reports/paa_paper_bundle/V3_1_COMPLETE_DIAGNOSIS.md` | `716b6527dbdfd0b8bb03d52ba9b528719f0060f27a07842d64732484813202e6` | `716b6527dbdfd0b8bb03d52ba9b528719f0060f27a07842d64732484813202e6` | PASS |
| `reports/paa_paper_bundle/evidence.sha256` | `83187367727f55622ebd472ad79e962b84ea1a642bc38f5309d474249db5bd76` | `83187367727f55622ebd472ad79e962b84ea1a642bc38f5309d474249db5bd76` | PASS |
| `reports/paa_paper_bundle/figures/fig1_imu_degraded_delta_forest.pdf` | `50e745f3cb165d322e7c193a58f3edfeddb1e6981e1c337d0edf632849cdd60e` | `50e745f3cb165d322e7c193a58f3edfeddb1e6981e1c337d0edf632849cdd60e` | PASS |
| `reports/paa_paper_bundle/figures/fig1_imu_degraded_delta_forest.png` | `1c47a195a05a27191fd4ee645f07dc03783c04d953bb01f1637c7ba7897e524e` | `1c47a195a05a27191fd4ee645f07dc03783c04d953bb01f1637c7ba7897e524e` | PASS |
| `reports/paa_paper_bundle/figures/fig2_corruption_robustness_profile.pdf` | `8e9e0a691f1382db73fa2dae40b8fa161ddf24dfe14eacba16ba4e5b69ee6858` | `8e9e0a691f1382db73fa2dae40b8fa161ddf24dfe14eacba16ba4e5b69ee6858` | PASS |
| `reports/paa_paper_bundle/figures/fig2_corruption_robustness_profile.png` | `e131d1a5df724761f89f589242e22e798e618d83bafc8a5ea91d069463d94bcc` | `e131d1a5df724761f89f589242e22e798e618d83bafc8a5ea91d069463d94bcc` | PASS |
| `reports/paa_paper_bundle/figures/fig3_qi_confounding_diagnostic.pdf` | `6a637537b2ac36a9bbf0fcb252996b716d7391376c302695cb269e3bffe2a22d` | `6a637537b2ac36a9bbf0fcb252996b716d7391376c302695cb269e3bffe2a22d` | PASS |
| `reports/paa_paper_bundle/figures/fig3_qi_confounding_diagnostic.png` | `5afc5823ae15a8045da1e2c312ef10394eb887892d5ac6a58110265d7a890e54` | `5afc5823ae15a8045da1e2c312ef10394eb887892d5ac6a58110265d7a890e54` | PASS |
| `reports/paa_paper_bundle/gate_b_verification.csv` | `8dc2c3fc244683ee04c6839030fd9d0fee5e4295868cea067b0480bbcd7e4bc7` | `8dc2c3fc244683ee04c6839030fd9d0fee5e4295868cea067b0480bbcd7e4bc7` | PASS |
| `reports/paa_paper_bundle/tables/tab1_imu_degraded_ablation.tex` | `e66e0ca1fa0aa3b2f27bfda9682da72d98ebc6a0bcf729ca96b2282c1aa29d18` | `e66e0ca1fa0aa3b2f27bfda9682da72d98ebc6a0bcf729ca96b2282c1aa29d18` | PASS |
| `reports/paa_paper_bundle/tables/tab2_visual_corruptions_and_clean.tex` | `b048ad874539eb9f13953e32b91ca41906d3c5464cde4e5d4f42a4a3880863dc` | `b048ad874539eb9f13953e32b91ca41906d3c5464cde4e5d4f42a4a3880863dc` | PASS |
| `reports/paa_paper_bundle/tables/tab3_qi_component_diagnostics.tex` | `a8e0a7600d96a85566e1cc865a95f48a01b9aad762c066433b6dd83afa73929c` | `a8e0a7600d96a85566e1cc865a95f48a01b9aad762c066433b6dd83afa73929c` | PASS |
| `reports/paa_paper_bundle/tables/tab4_video_shuffle_descriptive.tex` | `5fa721f87654781e7f9081b00103f4f8c787a735ab37e482269fdf2a08bba43b` | `5fa721f87654781e7f9081b00103f4f8c787a735ab37e482269fdf2a08bba43b` | PASS |
| `reports/paa_paper_bundle/tables/tab5_cpu_latency_v22.tex` | `671a19a30ca74da1f4e90f7b1b144a1c6f8517e51e5314b7172d041aa6433479` | `671a19a30ca74da1f4e90f7b1b144a1c6f8517e51e5314b7172d041aa6433479` | PASS |
| `reports/paa_paper_bundle/verified.json` | `1a0bf0016931012530009b3e1c03e7e8b7e1b91ad7129e7e9d3b11320576825d` | `1a0bf0016931012530009b3e1c03e7e8b7e1b91ad7129e7e9d3b11320576825d` | PASS |
| `reports/qaf_sv_lite/AP.png` | `824ff595376ba9684ce4abe2caeb3b1fcbada2d1a624f2a03a0b8f96875abed2` | `824ff595376ba9684ce4abe2caeb3b1fcbada2d1a624f2a03a0b8f96875abed2` | PASS |
| `reports/qaf_sv_lite/README.md` | `2e63da6ab61ebd5b3eb1a97a040e94293d60f7defe2b2a7636d8055399ec4795` | `2e63da6ab61ebd5b3eb1a97a040e94293d60f7defe2b2a7636d8055399ec4795` | PASS |
| `reports/qaf_sv_lite/ROC.png` | `fb516cadb6821c8038aa3c03ee48644e2ad0e873dc1b16a387291b5bff6993e4` | `fb516cadb6821c8038aa3c03ee48644e2ad0e873dc1b16a387291b5bff6993e4` | PASS |
| `reports/qaf_sv_lite/audit.json` | `c2fba22223f4d1fa62a873cdbd36b03dba3fa644bc279e5d0b96d7419379e56a` | `c2fba22223f4d1fa62a873cdbd36b03dba3fa644bc279e5d0b96d7419379e56a` | PASS |
| `reports/qaf_sv_lite/calibration.csv` | `d82585888a27e0172e0726038bbf7d28ffb4b54dc461b406549c7709fd022dcc` | `d82585888a27e0172e0726038bbf7d28ffb4b54dc461b406549c7709fd022dcc` | PASS |
| `reports/qaf_sv_lite/evidence.sha256` | `2eebb264c0909df4cf1a7a6459cd63f2b4a3dd537086cf2eb3785718a6fc1496` | `2eebb264c0909df4cf1a7a6459cd63f2b4a3dd537086cf2eb3785718a6fc1496` | PASS |
| `reports/qaf_sv_lite/fit.csv` | `b16d5c55e0b6b80e08525a597ef286c734ae34228459254e52a1bfc4c160ad88` | `b16d5c55e0b6b80e08525a597ef286c734ae34228459254e52a1bfc4c160ad88` | PASS |
| `reports/qaf_sv_lite/fpr_2pct.png` | `69206e959d8ab61f3086e9e1621e6a694324c38e9c4947bc02b0952b9585a027` | `69206e959d8ab61f3086e9e1621e6a694324c38e9c4947bc02b0952b9585a027` | PASS |
| `reports/qaf_sv_lite/intervals.csv` | `0788c0a35d88c80d4f5de42bde20a540c3c9927656942eceff8d4a1d738a64c8` | `0788c0a35d88c80d4f5de42bde20a540c3c9927656942eceff8d4a1d738a64c8` | PASS |
| `reports/qaf_sv_lite/latency.csv` | `b9a796f151e398bbacad8be526664e760f8c6e1f721cbdcce51794b2b0ea0a43` | `b9a796f151e398bbacad8be526664e760f8c6e1f721cbdcce51794b2b0ea0a43` | PASS |
| `reports/qaf_sv_lite/means.csv` | `1b25a7518065c193a2bc62c0caaa818ca716130406df33de48dd1524693108fd` | `1b25a7518065c193a2bc62c0caaa818ca716130406df33de48dd1524693108fd` | PASS |
| `reports/qaf_sv_lite/metrics.csv` | `49a129dfd57b62ce0f90c7fc3e703cb3dcbc5f8adb728798a1a2af3e72a82cc1` | `49a129dfd57b62ce0f90c7fc3e703cb3dcbc5f8adb728798a1a2af3e72a82cc1` | PASS |
| `reports/qaf_sv_lite/paired.csv` | `9e5d17a0aff4899f3c6e476dbf7384cc252de23e8df962337932e299146e558a` | `9e5d17a0aff4899f3c6e476dbf7384cc252de23e8df962337932e299146e558a` | PASS |
| `reports/qaf_sv_lite/recall_2pct.png` | `ada933eb21365cd7b92c38366f573f554c4705d7841a52ae34eae13c0da10e98` | `ada933eb21365cd7b92c38366f573f554c4705d7841a52ae34eae13c0da10e98` | PASS |
| `reports/qaf_sv_lite/routing.csv` | `a358747ad58319abee4bf029ed457b7caf0b88841ecc4c166fa0d6f4f401e757` | `a358747ad58319abee4bf029ed457b7caf0b88841ecc4c166fa0d6f4f401e757` | PASS |
| `reports/qaf_sv_lite/shuffle.csv` | `b1f51dc785ad4acef8fb21903359e5133a90ebf601b9569e080706983f1136a6` | `b1f51dc785ad4acef8fb21903359e5133a90ebf601b9569e080706983f1136a6` | PASS |
| `reports/qaf_sv_t1_aug_diag/T1_DIAGNOSTIC_SUMMARY.md` | `a912a0c465512f0fd1a1f16f58e282e21dd3fd9c3fa352ac620d119d94003ce7` | `a912a0c465512f0fd1a1f16f58e282e21dd3fd9c3fa352ac620d119d94003ce7` | PASS |
| `reports/qaf_sv_t1_aug_diag/evidence.sha256` | `c7b83cbf53eacd9a0f2ccf995e442dbb78778c3eea02646fc13a88f7fb7caf20` | `c7b83cbf53eacd9a0f2ccf995e442dbb78778c3eea02646fc13a88f7fb7caf20` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_audit.json` | `f39fb6163373a1ac8ce8f1369e3c87217866d058ff5c32f5da67732665d95edb` | `f39fb6163373a1ac8ce8f1369e3c87217866d058ff5c32f5da67732665d95edb` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_calibration_check.csv` | `d43321bc8494a3b7f7fb2131907034812315301b28c70bee233ea3c3dba95ddc` | `d43321bc8494a3b7f7fb2131907034812315301b28c70bee233ea3c3dba95ddc` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_means_tune.csv` | `954f9e2d7ac1b8ca9460b77cef80e917480d350bd1760f31af0a6bfce8fe05b9` | `954f9e2d7ac1b8ca9460b77cef80e917480d350bd1760f31af0a6bfce8fe05b9` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_paired_ci_tune.csv` | `a3ab44cfc35f9b1765f57f58b67c7f8dd011e4412775980fc3fd7666c70483a2` | `a3ab44cfc35f9b1765f57f58b67c7f8dd011e4412775980fc3fd7666c70483a2` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_sensitivity_5050_tune.csv` | `97df2cd62cf7064eb84ef988ea35ba577e753d874cdd049d00e9a8bac93b02fe` | `97df2cd62cf7064eb84ef988ea35ba577e753d874cdd049d00e9a8bac93b02fe` | PASS |
| `reports/qaf_sv_t1_aug_diag/t1_video_shuffle_tune.csv` | `48fba59f5f7cf0a10387f201ad3a71222f71abcafb8130ce8a9a97b8adc928c0` | `48fba59f5f7cf0a10387f201ad3a71222f71abcafb8130ce8a9a97b8adc928c0` | PASS |
| `reports/qaf_sv_v2/README.md` | `f5f855d44797c3c6c81117530668800e5c5138eecc54eccbf31b69daa1bdaf9e` | `f5f855d44797c3c6c81117530668800e5c5138eecc54eccbf31b69daa1bdaf9e` | PASS |
| `reports/qaf_sv_v2/audit.json` | `f1ec9cc6192bce574f3620f143829a3123506b7d0207ed1afc405f4768681098` | `f1ec9cc6192bce574f3620f143829a3123506b7d0207ed1afc405f4768681098` | PASS |
| `reports/qaf_sv_v2/benchmark.csv` | `fe3f7513968af986b215e3954a21a5e28fa63c26b1bb29207b4313b6ce55789d` | `fe3f7513968af986b215e3954a21a5e28fa63c26b1bb29207b4313b6ce55789d` | PASS |
| `reports/qaf_sv_v2/benchmark_runs.csv` | `48073bf9ce857f3bfd26b6480b18fb2e6a3e5ef95e93f5eae36014cbe939b3af` | `48073bf9ce857f3bfd26b6480b18fb2e6a3e5ef95e93f5eae36014cbe939b3af` | PASS |
| `reports/qaf_sv_v2/cal_dropout_check.csv` | `e7e1bc611a197c8f95e2932c45a69be56b943f61b3bfef9cff744fd017fa0877` | `e7e1bc611a197c8f95e2932c45a69be56b943f61b3bfef9cff744fd017fa0877` | PASS |
| `reports/qaf_sv_v2/calibration.csv` | `4016353b038780903e9849e35641a7527dcf1a0638b122e046dbfa99c5e69948` | `4016353b038780903e9849e35641a7527dcf1a0638b122e046dbfa99c5e69948` | PASS |
| `reports/qaf_sv_v2/evidence.sha256` | `6ee4d1731693ae631288a03942f51c83b51f7ea98778bae826a401a1989eb1dc` | `6ee4d1731693ae631288a03942f51c83b51f7ea98778bae826a401a1989eb1dc` | PASS |
| `reports/qaf_sv_v2/manuscript_patch_notes.md` | `0ba7e3d8cae959c9f099bcdfbd5b150109d7049d79eb84e62347a5072430e865` | `0ba7e3d8cae959c9f099bcdfbd5b150109d7049d79eb84e62347a5072430e865` | PASS |
| `reports/qaf_sv_v2/means.csv` | `3b2ab68b976f806b74a31a68ecac1693a2898e753fd7d86bed7330d180462720` | `3b2ab68b976f806b74a31a68ecac1693a2898e753fd7d86bed7330d180462720` | PASS |
| `reports/qaf_sv_v2/metrics.csv` | `2112e8a6a9d1977431418e5e080c63ac9c65d1d88e39d2164aa883bcba66c564` | `2112e8a6a9d1977431418e5e080c63ac9c65d1d88e39d2164aa883bcba66c564` | PASS |
| `reports/qaf_sv_v2/paired.csv` | `e99e927493aea37b03f00d4238639ec5d8f510bb83fa86162c4b948d803c376a` | `e99e927493aea37b03f00d4238639ec5d8f510bb83fa86162c4b948d803c376a` | PASS |
| `reports/qaf_sv_v2/parameters.csv` | `898281825ece96f442d59ecef105a9841bbf20c6f7bec3bb4af3bdd593bc4531` | `898281825ece96f442d59ecef105a9841bbf20c6f7bec3bb4af3bdd593bc4531` | PASS |
| `reports/qaf_sv_v2/protocol.md` | `966ec4b21065f5eb967f1dfb826c2fc0ea4172413217f45459d031dcb33b0f56` | `966ec4b21065f5eb967f1dfb826c2fc0ea4172413217f45459d031dcb33b0f56` | PASS |
| `reports/qaf_sv_v2/routing.csv` | `c86e2816b25fe36f13ed16487e9b456148095c930fae73ae95e94ef25a93d1c7` | `c86e2816b25fe36f13ed16487e9b456148095c930fae73ae95e94ef25a93d1c7` | PASS |
| `reports/qaf_sv_v2/run_order.txt` | `15aa79069f522dbbd66b91a1ed7e95bc089623bb47588a7bd84e88954a7a8230` | `15aa79069f522dbbd66b91a1ed7e95bc089623bb47588a7bd84e88954a7a8230` | PASS |
| `reports/qaf_sv_v2/shuffle.csv` | `330464d4f6f42a5f5cdbbfaa41f9512bf5f298659bbd02bd4388d788057447ac` | `330464d4f6f42a5f5cdbbfaa41f9512bf5f298659bbd02bd4388d788057447ac` | PASS |
| `reports/qaf_sv_v3/audit.json` | `5e8099815abb5e167e7223450516fd330c01ecd3dcb7394aba0930e409e148d6` | `5e8099815abb5e167e7223450516fd330c01ecd3dcb7394aba0930e409e148d6` | PASS |
| `reports/qaf_sv_v3/diagnostics/evidence.sha256` | `fc15f3ec7de0b1abf29731bf03ed543acbb4ec4224928e061214f222a970b568` | `fc15f3ec7de0b1abf29731bf03ed543acbb4ec4224928e061214f222a970b568` | PASS |
| `reports/qaf_sv_v3/diagnostics/qi_component_diagnostics.json` | `a6a0c63b28e8a0de59552e6b239afe7d8fbe7079562bc83afde83882e422f8ea` | `a6a0c63b28e8a0de59552e6b239afe7d8fbe7079562bc83afde83882e422f8ea` | PASS |
| `reports/qaf_sv_v3/diagnostics/qi_component_summary.csv` | `700c519994dfd3f52803203ec48a60e075377b44fc6c877f69e5dbe60cdbcf52` | `700c519994dfd3f52803203ec48a60e075377b44fc6c877f69e5dbe60cdbcf52` | PASS |
| `reports/qaf_sv_v3/diagnostics/qi_diagnostics_README.md` | `195940e212c449a147785559f9d072f0cec4d5b4be871d7ec1769028906f90e7` | `195940e212c449a147785559f9d072f0cec4d5b4be871d7ec1769028906f90e7` | PASS |
| `reports/qaf_sv_v3_1/PHASE1_SUMMARY.md` | `339a65750b7ad7536859ae914f41180587ed86176695adfe6e98f168b1deff6c` | `339a65750b7ad7536859ae914f41180587ed86176695adfe6e98f168b1deff6c` | PASS |
| `reports/qaf_sv_v3_1/README.md` | `b56964eaf2c923c6e3cd2e51035e0519efc97bd4a1253969a3c730bb8c84de44` | `b56964eaf2c923c6e3cd2e51035e0519efc97bd4a1253969a3c730bb8c84de44` | PASS |
| `reports/qaf_sv_v3_1/audit.json` | `5b627529349eebae21c69e40a1c092ca1fcbfdb32dfee8ee4c1f02e7f579fbc6` | `5b627529349eebae21c69e40a1c092ca1fcbfdb32dfee8ee4c1f02e7f579fbc6` | PASS |
| `reports/qaf_sv_v3_1/calibration.csv` | `8d06dac91577cac4069d7b1df6e9e44cb56a161c2b4906c8b9e09cd06f733e1e` | `8d06dac91577cac4069d7b1df6e9e44cb56a161c2b4906c8b9e09cd06f733e1e` | PASS |
| `reports/qaf_sv_v3_1/evidence.sha256` | `8b30829a60545807ebf0460366d7d92e41463fb7e7d006c40900ce46326628a5` | `8b30829a60545807ebf0460366d7d92e41463fb7e7d006c40900ce46326628a5` | PASS |
| `reports/qaf_sv_v3_1/means.csv` | `c7116fc84ae05701accb2150f7b164b3547dc41de72566f04950a9766581780a` | `c7116fc84ae05701accb2150f7b164b3547dc41de72566f04950a9766581780a` | PASS |
| `reports/qaf_sv_v3_1/paired_ci.csv` | `bab0f2aa47610698660981bd48f7b44b2ed591df4b3a714de8e20d0b46bd70d6` | `bab0f2aa47610698660981bd48f7b44b2ed591df4b3a714de8e20d0b46bd70d6` | PASS |
| `reports/qaf_sv_v3_1/phase2_audit.json` | `5f0d45685bd82d703599be5274ff86790db8970118660c3c3a0d9c03310fdaa5` | `5f0d45685bd82d703599be5274ff86790db8970118660c3c3a0d9c03310fdaa5` | PASS |
| `reports/qaf_sv_v3_1/routing_test.csv` | `a78e6da13e20467e1aba7c44759c8c88eb5d124abca1753be6fa2be4756a66e3` | `a78e6da13e20467e1aba7c44759c8c88eb5d124abca1753be6fa2be4756a66e3` | PASS |
| `reports/qaf_sv_v3_1/run_order.txt` | `cd6c007094df7ed2b40ac430711649ff06d2a64361e2afbd0f2004dbe052de33` | `cd6c007094df7ed2b40ac430711649ff06d2a64361e2afbd0f2004dbe052de33` | PASS |
| `reports/qaf_sv_v3_1/tune_diagnostics.csv` | `6d7d1e3d519917d9fdddb6b47b3a8b1829e16d3cc3da7632bb99b13aa6afd038` | `6d7d1e3d519917d9fdddb6b47b3a8b1829e16d3cc3da7632bb99b13aa6afd038` | PASS |
| `reports/qaf_sv_v3_1/video_shuffle.csv` | `247635434cb661e05d23a123cab46e4eef92ad4e401769f93adb20f51571da4d` | `247635434cb661e05d23a123cab46e4eef92ad4e401769f93adb20f51571da4d` | PASS |
