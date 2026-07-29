# Phase 3 - Model Manager

Phase 1 Backend Core và Phase 2 Engine Framework được khóa làm nền ổn định.

Phase 3 bổ sung catalog model, tải có resume, SHA-256, cài atomic, ZIP/TAR an toàn,
version activation, rollback, uninstall protection, storage metrics, REST API, CLI và test.

Model Manager không tự gắn URL model bên thứ ba. URL/checksum phải được phát hành trong
manifest đã kiểm chứng để tránh tải nhầm model hoặc vi phạm giấy phép.
