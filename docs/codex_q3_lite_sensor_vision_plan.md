# Kế hoạch Thực thi Rút gọn cho Codex — RAS-Crash 2.1 Lite (QAF-SV, Phương án B)

> **Mục tiêu**: Xây dựng hệ thống phân loại va chạm đa phương thức **Sensor–Vision gọn nhẹ (QAF-SV: Quality-Aware Fusion for Sensor–Vision)** đạt chuẩn tạp chí **Clarivate JCR Q3 (0 USD, AI-assisted có khai báo)**, chạy mượt trên **Google Colab T4 miễn phí (1 lần trích xuất đặc trưng)** + **Codex CPU (toàn bộ huấn luyện, kiểm định và xuất bảng biểu)**, **không lưu hay đọc ảnh raw qua Google Drive**.

## 1. Schema dữ liệu SynSHRP2 đã xác minh thực tế & Khóa chống rò rỉ nhãn

Đã kiểm tra trực tiếp trên 3 file tải từ VTTI Dataverse (`doi:10.15787/VTT1/FOZRSM`): `SynSHRP_2_Data_Dic_revised_5-15-26.pdf`, `Tabular_records.csv` và `Kinematic_Signals.zip`:

| File / Nguồn | Cấu trúc đã xác minh thực tế | Ghi chú bắt buộc khi code |
| :--- | :--- | :--- |
| `Tabular_records.csv` | **Comma-separated (`,`)**, **6.531 dòng × 10 cột**: `Event_ID`, `Event_start`, `Reaction_start`, `Impact`, `Event_end`, `Event_type`, `Crash_severity`, `Incident_type`, `Conflict_type`, `Narrative` | `Event_type`: **1.340 `Crash`**, **5.191 `Near-Crash`**. Tất cả `Event_start = 0` ms. |
| `Kinematic_Signals.zip` | **6.530 file JSON** tại `Kinematic_Signals/{Event_ID}.json` (thiếu đúng **1** sự kiện so với CSV → loại bỏ 1 ID thiếu khi giao tập) | Mỗi JSON là `list[dict]` tần số **10 Hz** (bước 100 ms), gồm 9 trường: `TimeStamp`, `Lon_Acc`, `Lat_Acc`, `Ver_Acc` (đơn vị $g$, `Ver_Acc` $\approx -1g$), `Speed` (km/h, có `null`), `Ped_BS` (0/1/`null`), `W_Lane`, `Dist_L`, `Dist_R` (cm). |
| `Generated_Keyframes.zip.001..007` | 7 mảnh nén tổng **~6,12 GB**, chứa tối đa 5 ảnh `.jpg` mỗi sự kiện: `Prior.jpg`, `Start.jpg`, `Reaction.jpg`, `Impact.jpg`, `End.jpg` | Tải tự động qua Dataverse API trên Colab T4, ghép bằng `cat Generated_Keyframes.zip.* > Generated_Keyframes.zip` hoặc `7z x Generated_Keyframes.zip.001`. |

### Khóa chống rò rỉ dữ liệu bắt buộc (Leakage Prevention Locks)
1. **Cấm dùng `Reaction.jpg` và cột `Reaction_start`**: Kiểm tra thực tế cho thấy `Reaction_start` chỉ có ở **41,0%** Crash (549/1.340) nhưng có tới **99,1%** Near-Crash (5.145/5.191). Nếu đưa `Reaction.jpg` vào, mô hình sẽ học vẹt từ việc ảnh bị thiếu.
2. **Chỉ dùng các keyframe xuất hiện đối xứng ở cả 2 lớp**: Mặc định chỉ dùng bộ 3 khung hình bất biến nhãn **`[Prior.jpg, Start.jpg, End.jpg]`**. Trong notebook Colab (Gate 0), bắt buộc in bảng tỷ lệ hiện diện của từng tên file `.jpg` theo lớp `Crash` vs. `Near-Crash`: **chỉ được phép dùng `Impact.jpg` nếu nó hiện diện $\ge 95\%$ ở cả hai lớp**; nếu `Impact.jpg` chỉ có ở `Crash` (như cảnh báo trong Data Dictionary PDF), **tuyệt đối loại bỏ `Impact.jpg`**.
3. **Cắt cửa sổ IMU độ dài cố định (không rò rỉ `Event_end`)**: Do `Event_end` của Crash dài hơn Near-Crash (trung vị 4,8s vs. 3,9s; tối đa 103,1s vs. 17,1s), tuyệt đối không nạp toàn bộ độ dài file JSON biến thiên. Cắt cố định theo mốc `TimeStamp`:
   - **Cửa sổ chính (Event-aligned fixed window)**: `[-2000 ms, +6000 ms]` quanh `Event_start = 0` (**80 bước ở 10 Hz**, nội suy/lấp biên nếu thiếu) — hoàn toàn độc lập với `Event_end` và `Impact`.
   - **Cấm dùng làm đầu vào**: `Crash_severity`, `Incident_type`, `Conflict_type`, `Narrative`, `Event_end`, `Reaction_start`.

## 2. Phạm vi cắt gọn so với bản Deep Research gốc

| Thành phần | Bản Deep Research gốc (Quá tải) | Phương án B — Q3 Lite (Áp dụng) |
| :--- | :--- | :--- |
| Bộ dữ liệu chính | 5 bộ (SynSHRP2 + PVS + comma2k19 + VZCrash + Nexar) | **1 bộ chính: SynSHRP2** (6.530 sự kiện khớp IMU + ảnh) |
| Bài toán phân loại | 3 lớp ghép từ 4 nguồn khác nhau | **Nhị phân khó: Crash (1.340) vs. Near-Crash (5.190)** |
| Nhánh Thị giác (Vision) | MobileNetV3 + YOLOv8n + ước lượng TTC | **MobileNetV3-Small đóng băng** trích xuất 1 lần trên Colab T4 |
| Cơ chế hợp nhất (Fusion) | Shafer-Discounted Evidential + Conflict Routing + Alternating Warm-up | **Quality-Aware Gating (QAF-SV)** theo 3 chỉ số chất lượng ảnh không cần nhãn |
| Tập mô hình so sánh | 8 baselines | **5 mô hình cốt lõi** (2 IMU-only, 1 Vision-only, 1 Naive Fusion, 1 QAF-SV) |
| Kịch bản kiểm thử suy giảm | 10 kịch bản phức tạp | **6 kịch bản thực tế** (Clean, Dark, Occlusion, Blur, Camera Dropout, IMU Degraded) |
| Kiểm chứng chống học vẹt | Video-Shuffle + pHash | **Giữ nguyên Video-Shuffle Null Control + pHash dedup** |

## 3. Công thức toán học & Kiến trúc QAF-SV

### 3.1. Tầng 1 — Nhánh Cảm biến IMU (`X_IMU` cố định $80 \times 8$)
Sử dụng 8 kênh cảm biến chuẩn hóa theo thống kê tập Train: `Lon_Acc`, `Lat_Acc`, `Ver_Acc`, `Speed`, `Ped_BS`, `W_Lane`, `Dist_L`, `Dist_R` (điền khuyết bằng forward-fill + 0 kèm cờ báo thiếu nếu cần, fit hoàn toàn trên Train).
- Mô hình Tầng 1 (`HistGB` trên đặc trưng thống kê/đỉnh/jerk/tần số và `1D-CNN Lite` $<100\text{K}$ tham số) xuất xác suất:
  $$p_I(i) \in (0, 1), \quad c_I(i) = |2 p_I(i) - 1| \in [0, 1]$$
- **Kích hoạt 2 tầng (Event-Triggered)**: Chỉ gọi nhánh thị giác khi $p_I(i) \ge \tau_{\text{trig}}$ ($\tau_{\text{trig}}$ chọn trên Validation đạt Recall $\ge 99\%$ cho lớp Crash).

### 3.2. Tầng 2 — Nhánh Thị giác đóng băng (`MobileNetV3-Small`)
Với $K$ khung hình hợp lệ đã vượt Gate 0 (mặc định $K = 3$: `Prior.jpg`, `Start.jpg`, `End.jpg`):
- Trích vector đặc trưng đóng băng $e_{i,k} \in \mathbb{R}^{576}$ bằng `torchvision.models.mobilenet_v3_small(weights="DEFAULT")`.
- Tổng hợp theo thời gian:
  $$z_i^V = \big[\,\text{mean}_k(e_{i,k}),\; \max_k(e_{i,k}),\; e_{i,K} - e_{i,1}\,\big] \in \mathbb{R}^{1728}$$
- Bộ phân loại gọn nhẹ (StandardScaler + Logistic Regression / MLP 1 lớp ẩn có Dropout & L2) xuất xác suất thị giác $p_V(i) \in (0, 1)$.

### 3.3. Chẩn đoán chất lượng ảnh không cần nhãn ($q_V$)
Với mỗi khung hình xám $G_{i,k} \in [0, 255]$, tính 3 chỉ số OpenCV và chuẩn hóa về $[0, 1]$ theo phân vị $(P_5, P_{95})$ của tập **Train Clean**:
1. **Độ sắc nét**: $s_{\text{blur}} = \log(1 + \text{Var}(\nabla^2 G_{i,k}))$
2. **Độ sáng hợp lệ**: $s_{\text{luma}} = 1 - \frac{|\bar{G}_{i,k} - 127.5|}{127.5}$
3. **Độ tương phản**: $s_{\text{cont}} = \text{Std}(G_{i,k})$

$$q_V(i) = \frac{1}{K} \sum_{k=1}^{K} \text{clip}\!\left(\frac{\tilde{s}_{\text{blur}}(i,k) + \tilde{s}_{\text{luma}}(i,k) + \tilde{s}_{\text{cont}}(i,k)}{3},\; 0,\; 1\right)$$
Với kịch bản `cam_dropout`, đặt cưỡng bức $q_V(i) = 0$.

### 3.4. Hợp nhất thích ứng chất lượng (Quality-Aware Gating)
$$\alpha_V(i) = \alpha_{\max} \cdot q_V(i) \cdot \sigma\!\big(\beta_0 + \beta_1 \, q_V(i) + \beta_2 \, (1 - c_I(i))\big)$$
$$p_{\text{fused}}(i) = \big(1 - \alpha_V(i)\big)\, p_I(i) + \alpha_V(i)\, p_V(i)$$
trong đó $\alpha_{\max} \in (0, 0.7]$ và $(\beta_0, \beta_1, \beta_2)$ được tối ưu bằng log-loss trên **Validation có pha trộn mẫu suy giảm camera**. Khi $q_V(i) \to 0$, $\alpha_V(i) \to 0 \implies p_{\text{fused}}(i) = p_I(i)$ (tự động lùi an toàn về IMU).

### 3.5. Hiệu chuẩn ngưỡng kiểm soát báo động giả (Split-Conformal FPR Control)
Trên tập Calibration/Validation độc lập (nhãn âm $y=0$, `Near-Crash`), khóa ngưỡng cho $\alpha \in \{1\%, 2\%, 5\%\}$:
$$\hat{\tau}_\alpha = \text{Quantile}\!\left(\{p_{\text{fused}}(j) : j \in \mathcal{D}_{\text{cal}},\, y_j = 0\},\; \frac{\lceil (n_0 + 1)(1 - \alpha) \rceil}{n_0}\right)$$
Báo cáo: **PR-AUC (AP)**, **ROC-AUC**, **Recall@FPR $\in \{1\%, 2\%, 5\%\}$**, **FPR thực tế trên Test**, và **95% Paired Bootstrap CI** (1.000 resamples).

## 4. Bộ thực nghiệm, 6 kịch bản suy giảm & Kiểm chứng đối chứng

- **5 mô hình so sánh**: `M1: IMU-Only (HistGB)`, `M2: IMU-Only (1D-CNN Lite)`, `M3: Vision-Only (MobileNetV3 + MLP)`, `M4: Naive Late Fusion` ($p = (1-w)p_I + w p_V$), `M5: QAF-SV (Đề xuất)`.
- **6 kịch bản suy giảm trên tập Test (seed `42`)**:
  1. `clean`: IMU gốc + ảnh gốc.
  2. `dark`: nhân độ sáng $0.18$, gamma $= 2.5$.
  3. `occlusion`: che vùng chữ nhật đen ngẫu nhiên chiếm $50\%$ diện tích ảnh.
  4. `blur`: làm mờ Gaussian ($\sigma = 6.0$, kernel $25 \times 25$).
  5. `cam_dropout`: mất hoàn toàn ảnh ($G = 0$, $q_V = 0$).
  6. `imu_degraded`: nhiễu trắng Gaussian ($\text{SNR} = 10\text{ dB}$) + cắt ngọn gia tốc tại $\pm 2g$.
- **Video-Shuffle Null Control (3 seeds)**: Giữ nguyên IMU sự kiện $i$, tráo ảnh từ sự kiện $j \ne i$ (cả tráo toàn cục và tráo trong cùng lớp nhãn). Yêu cầu `QAF-SV (Matched)` thắng `QAF-SV (Shuffled)` với 95% Paired Bootstrap CI dương.

## 5. Phân chia 2 pha chạy & 4 cổng nghiệm thu (Gates)

- **Pha 1 — Google Colab T4 (chạy 1 lần, ~15–20 phút, KHÔNG dùng Google Drive chứa ảnh raw)**:
  - Notebook `notebooks/01_colab_extract_features.ipynb` tự gọi VTTI Dataverse API tải 10 file xuống `/content/synshrp2_raw/`, ghép 7 mảnh zip, giải nén.
  - **Gate 0**: In báo cáo tỷ lệ xuất hiện của `Prior/Start/Reaction/Impact/End.jpg` theo lớp `Crash` vs. `Near-Crash`, khóa danh sách ảnh đối xứng (bỏ `Reaction.jpg` và bỏ `Impact.jpg` nếu không đối xứng).
  - Trích đặc trưng `MobileNetV3-Small` (FP16) + 3 chỉ số $q_V$ cho `clean`, `dark`, `occlusion`, `blur`; đóng gói thành **`synshrp2_features_pack.zip`** (~40–60 MB) gồm `synshrp2_vision_feats.npz`, `synshrp2_imu_series.parquet`, `synshrp2_metadata.csv`, `schema_report.json`, `manifest_sha256.txt` rồi xóa `/content/synshrp2_raw/`.
  - **Gate 1**: Gói nén $< 100\text{ MB}$, không `NaN`/`Inf`, khớp 100% `Event_ID`.
- **Pha 2 — Codex CPU (toàn bộ huấn luyện, đánh giá & xuất kết quả)**:
  - Code nằm trong nhánh `research/qaf-sv-lite`: `src/qaf_sv/{data,imu_models,vision_models,fusion,eval,plots}.py` và `tests/test_qaf_sv.py`.
  - **Gate 2**: Toàn bộ unit tests pass; `QAF-SV` vượt đơn phương thức trên `clean`; không tụt dưới `IMU-Only` quá $0.5\%$ AP trên 4 kịch bản suy giảm camera; vượt `Video-Shuffle Null Control` với 95% CI dương.
  - **Gate 3**: Xuất bảng CSV, 4 biểu đồ 300 DPI, đo latency CPU (ms/event), khóa `evidence.sha256`.

## 6. Quy tắc cứng bắt buộc cho Codex

1. **Không tạo dữ liệu giả / synthetic fallback**: Thiếu file feature trong `data_features/` phải báo lỗi và dừng ngay.
2. **Zero Leakage**: Mọi scaler, phân vị $(P_5, P_{95})$ của $q_V$, tham số cổng và ngưỡng $\hat{\tau}_\alpha$ chỉ fit trên Train/Val.
3. **Bảo vệ bản quyền dữ liệu**: Đưa `data_raw/` và `data_features/` vào `.gitignore`, không push dữ liệu SynSHRP2 lên GitHub public.

## 7. Prompt giao việc trực tiếp cho Codex (Copy & Dán)

### Prompt 1 — Tạo code khung + Notebook Colab trích xuất đặc trưng (Chạy ngay bây giờ)
```text
Hãy đọc file docs/CODEX_Q3_LITE_SENSOR_VISION_PLAN.md và thực hiện Giai đoạn 1 (viết code khung + notebook Colab, CHƯA chạy huấn luyện vì chưa có gói feature):
1. Tạo nhánh mới `research/qaf-sv-lite` và thêm `data_raw/`, `data_features/` vào `.gitignore`.
2. Tạo `notebooks/01_colab_extract_features.ipynb` chạy trên Google Colab T4:
   - Tự động gọi VTTI Dataverse API (`https://dataverse.vtti.vt.edu/api/datasets/:persistentId/?persistentId=doi:10.15787/VTT1/FOZRSM`) để tải cả 10 file vào `/content/synshrp2_raw/` (không dùng Google Drive).
   - Ghép 7 mảnh `Generated_Keyframes.zip.001..007` và giải nén cùng `Kinematic_Signals.zip`.
   - Chạy Gate 0: kiểm tra tỷ lệ hiện diện từng tên ảnh `.jpg` theo lớp `Crash` vs `Near-Crash`, bắt buộc loại bỏ `Reaction.jpg`, và chỉ giữ `Impact.jpg` nếu hiện diện >=95% ở cả 2 lớp; lưu `schema_report.json`.
   - Cắt cửa sổ IMU cố định `[-2000ms, +6000ms]` quanh `Event_start=0` (80 bước ở 10 Hz, 8 kênh) thành `synshrp2_imu_series.parquet`.
   - Trích xuất embedding `MobileNetV3-Small` (FP16) + 3 chỉ số chất lượng ảnh (Laplacian blur, luminance validity, RMS contrast) cho 4 biến thể (`clean`, `dark`, `occlusion`, `blur`, seed 42) và lưu `synshrp2_vision_feats.npz` + `synshrp2_metadata.csv` + `manifest_sha256.txt`, nén tất cả thành `synshrp2_features_pack.zip`.
3. Tạo trọn bộ mã nguồn `src/qaf_sv/` (`data.py`, `imu_models.py`, `vision_models.py`, `fusion.py`, `eval.py`, `plots.py`) bám đúng công thức mục 3 và 4 trong kế hoạch.
4. Tạo `tests/test_qaf_sv.py` kiểm tra: (a) cấm rò rỉ dữ liệu Train/Val/Test, (b) tính chất an toàn `q_V = 0 => p_fused == p_I`, (c) dừng lỗi rõ ràng nếu thiếu `data_features/` (không fallback dữ liệu giả). Chạy `pytest` / `unittest` xác nhận toàn bộ test đều pass.
```

### Prompt 2 — Chạy toàn bộ thực nghiệm CPU (Dùng SAU KHI đã có `synshrp2_features_pack.zip` từ Colab)
```text
Tôi đã đặt gói đặc trưng trích xuất từ Colab vào `data_features/` (đã nằm trong `.gitignore`). Hãy thực hiện Pha 2 theo `docs/CODEX_Q3_LITE_SENSOR_VISION_PLAN.md`:
1. Kiểm tra Gate 1 (khớp `manifest_sha256.txt`, không NaN/Inf, khớp 100% Event_ID giữa IMU và Vision, in lại kết quả kiểm tra đối xứng keyframe từ `schema_report.json`).
2. Chạy toàn bộ 5 mô hình (M1–M5) trên 3 random seeds (42, 43, 44) với chia tầng 70/15/15 theo Event_ID, tính Split-Conformal FPR threshold tại alpha = 1%, 2%, 5%.
3. Chạy đầy đủ 6 kịch bản suy giảm (clean, dark, occlusion, blur, cam_dropout, imu_degraded) + Video-Shuffle Null Control (3 seeds, cả global và within-class) + 95% Paired Bootstrap CI (1.000 resamples) + đo latency suy luận CPU (ms/event).
4. Xuất toàn bộ bảng kết quả CSV vào `reports/qaf_sv_lite/`, vẽ 4 biểu đồ 300 DPI, tạo `reports/qaf_sv_lite/evidence.sha256` và báo cáo trung thực xem kết quả có vượt qua từng tiêu chí của Gate 2 hay không (tuyệt đối không sửa tay số liệu).
```