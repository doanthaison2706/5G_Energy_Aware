# 5G Energy

Mô phỏng năng lượng và KPI của mạng 5G Indoor Hotspot để đánh giá cách điều khiển cell.
Gói `energy5g-sim` dùng Python và NumPy. Bước 0 cung cấp loader cấu hình và các nguồn RNG.

Xem [kiến trúc monorepo](docs/architecture/ARCHITECTURE.md) để biết ranh giới các gói.

```sh
uv sync
uv run pytest
uv run lint-imports
uv run ruff check .
uv run mypy
```
