# LAB 21 · Báo cáo

Thành viên: Nguyễn Quỳnh Trang · MSSV: 2A202603477 · Lớp: L3A · xem `TEAM.md`.
Đường: LogiX · Model: Qwen/Qwen3-0.6B · Máy: Tesla T4: compute 7.x < 8.0 → fp16 (bf16 would be emulated).
Repo: K5-L3A-Track3-Day21-NguyenQuynhTrang-2A202603477-LoRASFT.
Link adapter / GGUF: https://drive.google.com/drive/folders/1vv_teXiZcNHJIgC7_y3S93Pudrg7ly9N?usp=sharing.
Công cụ AI đã dùng: OpenAI Codex (hỗ trợ code, kiểm tra pipeline và tổng hợp báo cáo từ artifact).

## 1 · Mask audit
Audit task A-0002, decision 3: 37/1194 token mang loss. Prefix inference khớp training: True. Chỉ quyết định assistant cuối và token kết thúc được giám sát; system, user, lịch sử và tool result là context. Tool result do môi trường trả về; giám sát cả nội dung này có thể khuyến khích model tự bịa observation.

## 2 · Dữ liệu và train
Nguồn là dữ liệu synthetic LogiX của starter, không bổ sung dữ liệu ngoài. Pipeline lọc verdict PASS: 1058 → 782 → khử trùng còn 727 trajectory cho cả hai contract.
Contract tool tạo 1040 decision row từ 360 task; overlap task train–dev = 0. Split theo task_id trước khi dùng row, không chia ngẫu nhiên các quyết định cùng task. Bằng chứng: `results/data_profile.json`.
Token hóa kiểm tra trước train: 1040 row, độ dài lớn nhất 1428 token (max_length=1536), tỉ lệ token mang loss 3.08%. Đây là kiểm tra dữ liệu, chưa phải kết quả training; xem `results/dataset_check.json`.

Config thực chạy: r=16, α=32, target=all-linear, lr=0.0002, epochs=1.0, seed=21, effective batch=8, max length=1536. Train 1040 row trong 10.48 phút; 10,092,544 tham số được cập nhật. Loss chỉ phản ánh việc dự đoán token trên dữ liệu train; kết luận chất lượng phải dựa trên dev.

## 3 · Base vs adapted và regression
Cùng 60 dev task IDs, k=3, temperature=0.7. Adapter origin=student; label=live; evaluation=live.

| Run | Prompt | pass^k | Tokens / solved |
|---|---|---|---|
| Base tốt nhất | few | 0.2667 (≈ 0.27) | 13700 |
| Adapted | zero | 0.9833 (≈ 0.98) | 3415 |
| SQL regression | few → few | 0.1500 → 0.2167 | — |

Trên slice đã đo, adapted có pass^k cao hơn base tốt nhất; SQL regression Δ=+0.0667. pass^k yêu cầu cả k lượt PASS; tokens/solved tính mọi token, kể cả lượt thất bại. None nghĩa là không có lượt PASS, không phải chi phí bằng không. Các kết quả này chưa chứng minh ý nghĩa thống kê hoặc khả năng tổng quát ngoài dev.

## 4 · Export
CP4 đang chạy trên Colab, chưa hoàn tất tại thời điểm nộp bản này. Chưa có `results/export.json`, nên chưa kết luận ảnh hưởng của export/quantization hoặc xác nhận GGUF đã vượt qua round-trip. Link Drive ở trên là nơi lưu artifacts; chỉ các file thực sự có trong thư mục mới được coi là đã tạo.

## 5 · Giới hạn và trạng thái
Chỉ đo dữ liệu synthetic và một cấu hình; dev dùng để chọn prompt base nên không thay thế test độc lập. pass^k từ sampling phụ thuộc k, seed và số task. Không suy ra kết quả CP3 từ loss hoặc từ test harness. Các mục ghi “chưa” là chưa có artifact thực nghiệm; không được coi là hoàn thành. Link tải weights phải được cập nhật trước khi nộp; mỗi cá nhân tự nộp repo lên LMS.
