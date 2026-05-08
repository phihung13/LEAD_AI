# Sử dụng image Python phiên bản siêu nhẹ
FROM python:3.10-slim

# Ngăn Python ghi file bytecode (.pyc) và cấu hình stdout unbuffered (tốt cho log Docker)
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Đặt thư mục làm việc trong container
WORKDIR /app

# Copy file requirements trước để tận dụng Docker cache layer
COPY requirements.txt .

# Cài đặt thư viện (không lưu cache để giảm dung lượng image)
RUN pip install --no-cache-dir -r requirements.txt

# Copy toàn bộ source code vào container
COPY . .

# Mở cổng 8000
EXPOSE 8000

# Lệnh khởi chạy server bằng Uvicorn
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
