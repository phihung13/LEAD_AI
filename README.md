<div align="center">
  <h1>🚀 AI Lead Nurturing System</h1>
  <p><i>An intelligent backend system leveraging AI to capture, analyze, route, and nurture real estate leads effectively.</i></p>
  
  ![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
  ![FastAPI](https://img.shields.io/badge/FastAPI-Framework-009688.svg?logo=fastapi)
  ![SQLite](https://img.shields.io/badge/Database-SQLite-003B57.svg?logo=sqlite)
  ![AI](https://img.shields.io/badge/AI-Powered-FF9900.svg)
</div>

<br />

## 📌 Khái quát dự án (Overview)

**AI Lead Nurturing System** là giải pháp backend tự động hóa luồng tiếp nhận khách hàng (leads) trong lĩnh vực Bất động sản. Hệ thống đóng vai trò như một "bộ não ảo" để phân tích nhu cầu, chấm điểm mức độ tiềm năng và tự động tương tác với khách hàng thông qua AI Sales Assistant một cách mượt mà và thông minh.

Dự án minh hoạ hoàn chỉnh luồng xử lý dữ liệu và tích hợp AI, từ lúc khách hàng cung cấp thông tin cho đến khi chốt sale.

### ✨ Tính năng nổi bật

* 🗂️ **Quản trị Lead Hiện đại (CRUD)**: Thu thập, tổ chức và quản lý danh sách khách hàng tập trung.
* 🧠 **Tự động phân loại (AI Lead Classification)**: Phân tích sâu ngữ nghĩa từ nhu cầu khách hàng để dán nhãn (`Hot🔥`, `Warm🌟`, `Cold❄️`).
* 🔀 **Định tuyến thông minh (Smart Routing)**: Chuyển tiếp thông tin khách hàng tới đúng điểm chạm: báo trực tiếp cho sales, đưa vào kịch bản follow-up, hoặc nuôi dưỡng tự động.
* 🤖 **Trợ lý Ảo Bất động sản (Contextual AI Chat)**: Tương tác lập tức với khách hàng. AI ghi nhớ lịch sử hội thoại và điều hướng tư vấn chiến lược dựa trên nhu cầu chuyên biệt.

---

## 🏗️ Kiến trúc & Công nghệ (Tech Stack)

Hệ thống tuân thủ thiết kế tối giản (minimalist) nhưng mạnh mẽ và dễ mở rộng:

* **Core API Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Hiệu năng cực cao, hỗ trợ sinh API docs tự động).
* **Database**: [SQLite](https://www.sqlite.org/index.html) (Gọn nhẹ, tiện lợi trong việc setup nhanh).
* **Validation**: [Pydantic](https://docs.pydantic.dev/) (Quản lý dữ liệu nghiêm ngặt).
* **AI/LLM Integration**: Kiến trúc module hóa, cho phép thay đổi và kết nối với nhiều nguồn Generative AI khác nhau.

---

## 🚀 Hướng dẫ cài đặt (Getting Started)

### 1. Chuẩn bị môi trường
Bắt đầu bằng cách kéo dự án về và triển khai môi trường Python ảo:
```bash
python -m venv venv
```

Kích hoạt môi trường:
* **Windows:** `venv\Scripts\activate`
* **Mac/Linux:** `source venv/bin/activate`

### 2. Cài đặt thư viện
```bash
pip install fastapi uvicorn pydantic openai
```

### 3. Khởi chạy Server
```bash
uvicorn main:app --reload
```
🎉 Khi thành công, API sẽ hoạt động tại: `http://127.0.0.1:8000`
📚 Bảng điều khiển API & Test (Swagger UI): `http://127.0.0.1:8000/docs`

---

## 📡 Danh mục API (API Reference)

Hệ thống cung cấp một tập hợp các RESTful endpoint rõ ràng:

### Quản lý Thông tin Khách hàng (Lead Management)
* `GET /leads` - Lấy danh sách toàn bộ lead.
* `POST /leads` - Khởi tạo lead mới từ đa nguồn.
* `GET /leads/{id}` - Truy xuất thông tin cá nhân hóa.
* `PUT /leads/{id}` - Cập nhật trạng thái hoặc dữ liệu lead.
* `DELETE /leads/{id}` - Gỡ lead khỏi hệ thống.

### Phân tích AI & Thực thi (AI Operations)
* `POST /leads/{id}/analyze` - Kích hoạt "AI não bộ" để đánh giá và dán nhãn độ "nóng" của khách hàng.
* `POST /leads/{id}/process` - Chạy logic nghiệp vụ, đẩy khách hàng vào luồng Sale/Nurture phù hợp.
* `POST /chat` - Kênh tương tác thời gian thực với AI Agent (hỗ trợ duy trì State và History).

---

## 🎯 Luồng làm việc (Typical Workflow)

Giải pháp này hoàn chỉnh mọi điểm chạm của một phễu bán hàng hiện đại:

1. **Capture**: Khách hàng để lại thông tin cơ bản.
2. **Analyze**: AI đọc hiểu nhu cầu (Ví dụ: *"Đang cần gấp chung cư 2PN"* -> `HOT`).
3. **Route**: Hệ thống định tuyến tới Sales.
4. **Interact**: Khách hàng chat trực tiếp, AI đóng vai trò tư vấn viên chuyên nghiệp thay vì chatbot kịch bản cứng nhắc.

---
<div align="center">
  <p><i>Building the future of Real Estate Automation</i> 🏢</p>
</div>