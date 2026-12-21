# T3b — Kiểm toán chuẩn bị hồ sơ PAA

**GO cho chuẩn bị cục bộ. T5 = HOLD. BUILD_SN_JNL_PENDING.** Nhánh `research/t1-paa-t4b` tại `b2dd01f`, PR #1. M1_IMU_HistGB vẫn là mặc định theo giao thức. Q5 = AWAITING_REAL_JPEGS. Không mở tập test, không chạy lại T1, v3.1 hay thí nghiệm nghiên cứu khác. Không chạy benchmark Q5 hoặc triển khai v3.2. Không commit, push, merge, tạo tag, đóng gói release hay nộp bài.

## 1. CI và phạm vi bằng chứng

Workflow CPU từ chối các đường dẫn dữ liệu riêng trước pytest. Hai bước mới đối chiếu báo cáo T1 và so sánh Table 6 theo byte trong bộ nhớ. Đã phân tích cú pháp YAML và kiểm tra các lệnh. Các kết quả dưới đây là kiểm tra cục bộ. GitHub Actions chưa chạy phiên bản sửa đổi này.

Đã xuất cây công khai `4b92e325ea32fc88af19669363067529fdf974ce` bằng `git archive` từ chỉ mục tạm gồm HEAD và chín tệp đã sửa. Ba tệp nhật ký và kiểm toán T3b được bổ sung sau khi kiểm tra. Bản sao sạch không có dữ liệu riêng, điểm gắn dữ liệu riêng, liên kết tượng trưng, pack, split NPZ hoặc checkpoint. Python 3.12.14 chạy trong môi trường tạm có phụ thuộc sao chép riêng. Đã loại liên kết cài đặt editable của workspace và kiểm tra đường dẫn import của cả hai gói thuộc `src` trong bản sao sạch. Không chạy pytest trên workspace gốc.

[Nhật ký năm lệnh, phép thử sai khác và chẩn đoán cài đặt](T3B_PUBLIC_CHECKS.txt). Nhật ký ghi mã thoát từng lệnh và kết quả từng test. Đã chuẩn hóa khoảng trắng cuối dòng trong các log văn bản.

| Lệnh trên bản sao sạch | Mã thoát cuối | Kết quả |
|---|---:|---|
| `python3 -B -m pytest -v -rs` | 0 | 97 đạt, 3 bỏ qua, 27 subtest đạt. 8/8 kiểm thử T1 hiện tại đạt. |
| `python3 scripts/verify_paa_bundle.py --aggregates-only` | 0 | 49 tệp bảo vệ, 15 tệp bundle, 340 ô bảng, 3 PDF vector và 3 PNG hợp lệ. |
| `python3 reports/paa_manuscript_t4b/reconcile.py` | 0 | Manifest T1 khớp 7 thành viên. 600 kiểm tra hiệu chuẩn, 0 vượt ngân sách, 420 số đếm FP khớp. 34 bản ghi đối chiếu, Nhánh A và số liệu cụm khớp. |
| `python3 reports/paa_manuscript_t4b/render_table6.py --check` | 0 | Khớp đủ 2.546 byte. Kích thước và thời điểm sửa đổi không đổi. |
| `python3 scripts/run_synthetic_smoke.py` | 0 | Manifest `synthetic_software_test_only`. SHA-256 đầu ra `2fffa33007fc0ac9c9b5fab46e63b087aebd87ab6a2ee288eff4366e42247e2c`. |

Ba kiểm tra tích hợp bỏ qua đúng lý do. Một kiểm tra cần split v2.2, hai kiểm tra cần pack SynSHRP2 và split v3.1. Các unit test về nhánh camera dùng fixture. Không đo độ trễ với ảnh thật. Bản xuất archive thiếu metadata Git nên các trường revision và worktree_dirty trong smoke manifest là null.

**Lần đầu và cách khắc phục.** Lượt đầu chỉ có mã nguồn trong đường dẫn import, thiếu metadata gói `ras-crash`. Pytest có một lỗi và smoke trả 1 do `PackageNotFoundError`. Ba bước đối chiếu còn lại đạt. Sau khi xác nhận lại 73/73 tệp, đã xuất bản sao sạch mới và cài gói từ bản sao bằng `python3 -m pip install --no-deps --no-build-isolation '.[qaf,test]'` với phụ thuộc có sẵn rồi chạy lại đủ năm lệnh. Không thay đổi test hay tiêu chí. Đây là kiểm tra với phụ thuộc cục bộ, chưa xác nhận quá trình giải phụ thuộc trên máy chủ CI.

**Thử trường hợp lệch.** Bản sao tạm thứ ba có thêm đúng một byte xuống dòng trong tệp bảng thử. Chế độ `--check` trả 1 và SHA-256 của bản thử không thay đổi. Không sửa bảng gốc.

## 2. Hồ sơ và trạng thái

README tách điều kiện kiểm tra công khai khỏi tài liệu tái lập có quyền truy cập. DOI SynSHRP2 v3 cung cấp dữ liệu nguồn. Pack, split và checkpoint đã khóa là sản phẩm riêng của dự án. Ba tài liệu trạng thái phân biệt VZCrash / IJVD với SynSHRP2 / QAF-SV / PAA. Mục V5 giữ vai trò lịch sử.

v3.1 đã khóa trên test. T1 hoàn thành trên tune theo Nhánh A. Table 6 đã được gỡ chặn bằng xác minh lại bộ unit test hiện tại. Không có log lịch sử chứng minh 8/8 của lần T1 gốc. Việc kiểm tra mã và báo cáo không biến T1 thành kiểm chứng độc lập.

## 3. Hiệu đính kỹ thuật

- **Cụm lớn, §6.3.** `reports/qaf_sv_v2/audit.json` tại ngưỡng 0,90, `reports/qaf_sv_v3_1/audit.json` và `reports/qaf_sv_t1_aug_diag/t1_audit.json` có cùng giá trị băm split đã lưu. Chỉ dùng số tổng hợp và quy tắc gán trọn cụm. Không đọc split. Ngoài cụm 574 sự kiện, phần vượt một sự kiện mỗi cụm là (6.528 − 574) − (5.837 − 1) = 118. Mỗi tune có 653 sự kiện. Số cụm theo fold là 640, 79, 77, 79, 79. Fold 0 chỉ dư 13, không thể chứa cụm lớn. Folds 1–4 dư ít nhất 574, buộc phải chứa cùng cụm lớn, chiếm 87,9% mỗi tập. Đây là hạn chế về độ ổn định và phụ thuộc giữa các fold, không chứng minh rò rỉ nội bộ.
- **Độ bất định.** Folds 1–4 có lần lượt 6, 5, 6, 6 cụm chứa Near-Crash. FPR nhạy với lấy mẫu các cụm này. Không quy hai CI recall chính cho số cụm âm. Hồ sơ gốc đã lấy lại 12 lượt thiếu lớp âm (0, 0, 9, 2, 1) trên cùng chuỗi seed từng fold. Toàn bộ CI T1 mang tính thăm dò.
- **Nhiệt độ, §4.3.** Đối chiếu `scripts/run_t1_aug_controls.py`, `src/qaf_sv/phase1_v3_1.py`, `v3_1.py` và `v22.py`. M1_aug dùng clean tune, M1 khóa dùng mixed tune. Với cùng M1 đứng riêng, biến đổi tăng nghiêm ngặt bảo toàn thứ hạng và quyết định khi áp dụng nhất quán, tính lại ngưỡng theo thống kê thứ tự và không sinh đồng hạng số học.
- **Phạm vi so sánh, §§2, 6.1.** Giữ phát hiện về recall của M6 khi IMU suy giảm và khôi phục quyết định M1 khi camera mất. Không suy ra vượt trội toàn diện hay lợi ích riêng của jitter hoặc camera. Thiếu đối chiếu mô hình hiện đại cùng giao thức. Hai đối chứng khớp augmentation chỉ phục vụ chẩn đoán.
- **Độ trễ, §5.6.** Giữ nguyên đoạn Table 5 sau khi đối chiếu `src/qaf_sv/micro.py`. v2.2 tính IMU, xử lý nhánh tương ứng kể cả fusion và quyết định cuối. JPEG tổng hợp trong RAM và backbone chưa huấn luyện không cung cấp độ trễ v3.1 với camera thật, thu ảnh hay đọc đĩa.
- **Abstract và khai báo.** Giữ nguyên Abstract 201 từ theo cách đếm tách khoảng trắng. Giữ nguyên thông tin tác giả chờ xác nhận, định nghĩa và cả bốn nơi sử dụng macro `\pending`, gồm cả xác nhận AI.

## 4. Biên dịch và kiểm tra tệp

Không tìm thấy lớp `sn-jnl.cls` đã ghim trong dự án hay cây TeX. **BUILD_SN_JNL_PENDING**. [PDF 15 trang](reading_proof.pdf) chỉ là bản đọc thử lớp `article`. [Log biên dịch và hai bản ghi chi tiết](T3B_READING_PROOF_BUILD.txt) gồm phiên bản pdfTeX, hai lượt `pdflatex -no-shell-escape -halt-on-error -interaction=nonstopmode reading_proof.tex` và pdfinfo. Mỗi lượt trả 0. Lượt cuối không còn tham chiếu chưa xác định hoặc tràn hộp. Cảnh báo epstopdf do tắt shell escape, hình nhúng là PDF. Đã xem bố cục trang 13–14 và kiểm tra nội dung từng trang bằng trích văn bản.

### Danh sách dự kiến cho commit

Chín tệp sửa và ba tệp mới. Chỉ kiểm tra chỉ mục tạm, không stage vào chỉ mục chính. Kiểm tra đường dẫn, định dạng tệp và các trường nhạy cảm trong chỉ mục công khai không phát hiện dữ liệu thô, checkpoint, ảnh riêng hoặc dự đoán từng sự kiện. Không sửa bất kỳ tệp nào trong danh sách bảo vệ. Tệp T4b cũ giữ nguyên SHA-256 `68427d1d79cf95a957c8bd4e07716b01d2e075f6c47865f67421b374720c4ae8`.

```text
 M .github/workflows/ci.yml
 M CONTINUATION_CHECKPOINT.md
 M MASTER_EXECUTION_STATUS.md
 M NEXT_ACTIONS.md
 M README.md
 M reports/paa_manuscript_t4b/manuscript_paa_t4b.tex
 M reports/paa_manuscript_t4b/reading_proof.pdf
 M reports/paa_manuscript_t4b/reconcile.py
 M reports/paa_manuscript_t4b/render_table6.py
?? reports/paa_manuscript_t4b/T3B_PREP_AUDIT.md
?? reports/paa_manuscript_t4b/T3B_PUBLIC_CHECKS.txt
?? reports/paa_manuscript_t4b/T3B_READING_PROOF_BUILD.txt
```

### SHA-256 đầu ra chính

- `manuscript_paa_t4b.tex` → `c24eabdb102ded7b2f0ce93b273f8b3be947da2fb96464716e27b6dd23c49e83`
- `reading_proof.pdf` → `7e363c8e28417452d7f840946ffe048c355c441194070bfbe30a7309f3af7fd6`
- `T3B_PUBLIC_CHECKS.txt` → `12dff241077b8746f7354a593dd44d2132d982059370f3f2093196cf71d3fbe7`
- `T3B_READING_PROOF_BUILD.txt` → `6888fd2712a4dd6e70465f34de6c12b1aa3f2d4f3d00cefbb266ac13eafc328b`

### SHA-256 trước và sau T3b

Đối chiếu lại trong bước kết thúc kể cả khi lệnh lỗi. Khớp cả đường dẫn và nội dung **73/73** gồm 65 tệp PAA và lịch sử, 8 tệp T1 kể cả manifest. Các giá trị dưới đây được chụp mới cho T3b.

| Đường dẫn | Trước | Sau | Khớp |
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
