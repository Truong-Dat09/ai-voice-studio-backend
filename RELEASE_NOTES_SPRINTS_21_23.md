# AI Voice Studio Backend 4.1.0

## Sprint 21 — Projects
- CRUD dự án cho từng người dùng.
- Gắn và tháo Job khỏi dự án mà không thay đổi schema bảng Job hiện hữu.
- Lưu trữ dự án và lọc dự án đã archive.

## Sprint 22 — API Keys
- Tạo, liệt kê và thu hồi API key.
- Chỉ hiển thị secret key đúng một lần khi tạo.
- Lưu SHA-256 thay cho secret thô.
- Hỗ trợ đăng nhập bằng header `X-API-Key`.
- Scope cho Jobs và Projects; quản lý API key yêu cầu Bearer JWT.

## Sprint 23 — Batch Jobs
- Tạo tối đa 50 Job trong một request.
- Kiểm tra toàn bộ payload trước khi commit.
- Áp dụng quota theo tổng số Job và tổng ký tự.
- Chỉ enqueue sau khi transaction database thành công.
