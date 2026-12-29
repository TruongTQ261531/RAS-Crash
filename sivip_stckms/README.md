# ST-CKMS • private development handoff

Đọc BAO_CAO_ST_CKMS.md trước. Hai NPZ chứa dự đoán và tham chiếu tốc độ góc đã xử lý, không chứa tọa độ GPS. Nguồn MAGF-ID và CC BY 4.0 trong SOURCES.md. Không công khai gói này tự động.

Kiểm tra ngoại tuyến trong thư mục sivip_stckms, Python 3.12.14 và phiên bản trong preflight.log.

```bash
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
sha256sum -c evidence.sha256
python -B -m pytest -p no:cacheprovider test_stckms.py test_audit.py
python -B verify_saved.py
python -B summarize.py
```

verify_saved.py đọc NPZ và kiểm số, không gọi estimator. Trong metrics.csv chỉ số gain so với cột comparator. Không diễn giải ablation thay đổi hiệu chuẩn như đối chứng Same-Cal. Thời gian trong NPZ là giây theo gốc DOT10. Trục 0,1,2 là x,y,z. Đơn vị tốc độ góc rad/s.

Trình tự đã dùng trên executor, ghi để truy vết. fetch.py sử dụng /workspace/scratch/straw và cây metadata ghim, chỉ tải khi thiếu. Bản gốc 18 CSV lưu riêng ở đó. Trên executor khác cần chuẩn bị thư mục ghi được và quyền truy cập tương ứng. Để tái lập khi được cho phép, làm trong bản sao mới không chứa results/ và giữ nguyên bản bàn giao. Sau fetch.py kiểm tra manifest SHA-256, magfid_io.py tạo schema, kiểm khóa lock.sha256 rồi pilot.py chỉ chạy nếu results chưa tồn tại. Không sử dụng MRU để chọn cấu hình. lock.sha256 chỉ gồm tệp trước khi chấm, evidence.sha256 bao gồm cả báo cáo, kiểm tra sau chấm và đầu ra, trừ chính nó.
