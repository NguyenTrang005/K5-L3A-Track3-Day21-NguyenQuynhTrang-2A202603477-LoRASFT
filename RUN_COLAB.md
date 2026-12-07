# Chạy bài Lab 21 trên Colab T4

Đã chạy CP1 với tokenizer Qwen3 thật và kiểm tra split dữ liệu tại máy. Train, so sánh và export chưa chạy; REPORT ghi rõ các mục chưa đo.

1. Mở [Google Colab](https://colab.research.google.com/), chọn **Upload notebook**, tải `notebooks/Lab21_colab.ipynb` lên.
2. Chọn **Runtime → Change runtime type → T4 GPU**.
3. Chạy ô đầu, khi được hỏi file thì chọn `out/lab21-colab-source.zip`. Gói ZIP có code hiện tại trên máy, không cần push repo trước.
4. Chạy ô tiếp theo và kết nối Drive. Artifacts được lưu trong `MyDrive/Lab21-LoRASFT/<thời điểm chạy>`; đường dẫn cụ thể hiện ở output. Giữ `LIMIT=None`, `K=3`, `LABEL="live"` cho bài này. Nếu cần giảm thời gian, đặt `LIMIT=20` trước CP3 và giữ nguyên cho CP4.
5. Chạy lần lượt CP1, CP2, CP3, CP4. Nếu một ô lỗi, đọc log ở `results/logs/` và sửa lỗi trước khi tiếp tục. CP2 chạy smoke trước rồi mới train đầy đủ; hai adapter lưu riêng.
6. Trong Drive, chia sẻ thư mục chứa adapter và GGUF cho người chấm. Ở ô cuối notebook, đặt `ARTIFACT_URL` thành link chia sẻ thật rồi chạy ô. Notebook tạo lại REPORT từ kết quả, chạy `verify.py` và tải `lab21-submission.zip` về.
7. Giải nén ZIP bài nộp vào repo này. Đọc lại REPORT, nhận xét mask và TEAM; xác nhận họ tên/MSSV suy từ tên repo, cập nhật đóng góp theo việc thực hiện và trạng thái LMS. Không ghi hoàn thành những bước chưa chạy.
8. Chạy `python verify.py` trong môi trường Python của repo. Commit/push code, `results/`, `submission/`, `TEAM.md`; không commit adapter/GGUF. Tự nộp link repo lên LMS.

Nếu Colab ngắt phiên, artifacts đã hoàn thành còn trên Drive. Sau khi khởi tạo lại runtime, chép adapter đã train và các JSON kết quả từ cùng một thư mục chạy về đường dẫn tương ứng trong `/content/lab21`, rồi tiếp tục bước còn thiếu. Không trộn kết quả từ những cấu hình hoặc slice khác nhau.

Nếu sửa code local, tạo lại ZIP trước khi upload:

```powershell
.\.venv\Scripts\python.exe tools/package_colab.py
```

REPORT được tạo bằng `tools/prepare_submission.py` từ JSON thực tế; script không sinh điểm giả khi thiếu run. Notebook cần chính bạn kết nối Drive và chạy trên tài khoản Colab của bạn. Bản kiểm tra local chưa thể thay thế kết quả train/eval/export trên T4.
