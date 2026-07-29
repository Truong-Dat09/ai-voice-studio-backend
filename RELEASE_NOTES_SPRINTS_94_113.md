# Backend 20 — Sprints 94–113

## Hotfix bắt buộc

- Sửa `tools/check_engine_platform.ps1` bị lỗi quote khi nhúng Python bằng `python -c`.
- Tạo file thật `scripts/check_engine_platform.py`.
- PowerShell hiện chỉ gọi file Python độc lập, ổn định trên Windows 10/11.
- Thêm kiểm tra rõ ràng khi thiếu `.venv` hoặc thiếu script.

## Nền tảng vận hành tiếp theo

- CLI engine-platform dùng chung cho PowerShell và tự động hóa.
- Hỗ trợ xuất báo cáo dạng chữ và JSON.
- Báo cáo CPU, RAM, NVIDIA GPU, VRAM và engine readiness.
- Khuyến nghị engine/device qua cùng policy của backend.
- Thêm `tools/doctor.ps1` để kiểm tra Python, Settings và Engine Platform.
- Thêm kiểm thử renderer CLI và JSON output.
- Nâng phiên bản package lên 9.1.0.

Các sprint này tập trung sửa độ tin cậy của bộ công cụ cài đặt/kiểm tra trước khi tải model thật. Chưa tuyên bố đã tải hay tích hợp checkpoint Kokoro/Piper.
