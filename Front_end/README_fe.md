# CRM Frontend

Frontend nhiều file cho hệ thống CRM lead bất động sản.

## Gồm có
- index.html
- app.js
- api.js
- tokens.css
- base.css
- components.css
- layout.css

## Chạy nhanh
1. Giải nén file zip
2. Mở thư mục bằng VS Code
3. Chạy Live Server hoặc:
   python -m http.server 5500
4. Mở trình duyệt vào:
   http://127.0.0.1:5500/
5. Nhập URL backend FastAPI, ví dụ:
   http://127.0.0.1:8000

## Backend cần CORS
```python
from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
```
