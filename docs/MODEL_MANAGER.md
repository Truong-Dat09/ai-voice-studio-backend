# Model Manager

Giai đoạn 3 quản lý vòng đời model độc lập với engine runtime.

## Khả năng

- Catalog manifest theo `model_id` và `version`.
- Tải HTTP/HTTPS có resume bằng Range request.
- Cài từ file local cho bản portable hoặc bộ cài offline.
- Kiểm tra SHA-256 trước khi cài.
- Cài atomic qua thư mục staging.
- Giải nén ZIP/TAR có kiểm tra path traversal.
- Kích hoạt một phiên bản cho mỗi model.
- Rollback sang phiên bản đã cài trước đó.
- Không cho gỡ phiên bản đang hoạt động.
- Quản lý dung lượng download và model đã cài.

## Cấu hình

```env
MODEL_ROOT=./storage/models
MODEL_DOWNLOAD_TIMEOUT_SECONDS=300
```

## API

- `GET /api/v1/model-manager/catalog`
- `POST /api/v1/model-manager/catalog`
- `GET /api/v1/model-manager/installations`
- `POST /api/v1/model-manager/models/{model_id}/versions/{version}/install`
- `POST /api/v1/model-manager/models/{model_id}/versions/{version}/activate`
- `POST /api/v1/model-manager/models/{model_id}/rollback`
- `DELETE /api/v1/model-manager/models/{model_id}/versions/{version}`
- `GET /api/v1/model-manager/storage`
- `DELETE /api/v1/model-manager/downloads`

Các thao tác thay đổi catalog, cài, kích hoạt, rollback, gỡ và dọn download yêu cầu admin.
