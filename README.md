# Mini Arduino Agent

Nền tảng AI hỗ trợ lập trình Arduino/ESP32. Người dùng mô tả yêu cầu bằng ngôn ngữ tự nhiên, hệ thống tự sinh code, compile và trả kết quả (firmware `.bin`/`.hex`) về.

> **Background:** Dự án cá nhân, là bản proof-of-concept sớm (v0) của ý tưởng mà tôi sau đó phát triển thành sản phẩm chính thức tại **Công ty TNHH Công nghệ Combros**. Được xây dựng hoàn toàn độc lập, tách biệt với codebase của công ty. UI, icon, logo và background đã được thiết kế khác biệt so với sản phẩm của công ty.
>
> 🎬 **Demo sản phẩm gốc tại Combros:** [youtube.com/watch?v=Wlnb8Q3EO6g](https://www.youtube.com/watch?v=Wlnb8Q3EO6g)

---

## Kiến trúc tổng quan

```
Browser (Vue 3)
    │  HTTP / SSE streaming
    ▼
Frontend (nginx :80)
    │  proxy /api → backend:8000
    ▼
Server (FastAPI :8000)          ← xác thực, lưu DB, proxy agent
    │  HTTP POST /invoke | /stream
    ▼
Agent (FastAPI :8001)           ← LangGraph pipeline, sinh code
    │  HTTP POST /compile
    ▼
Builder (FastAPI :8003)         ← arduino-cli, build firmware
    │  nội bộ
    ▼
PostgreSQL :5432
```

---

## Dịch vụ

| Service | Port | Mô tả |
|---------|------|-------|
| `frontend` | 8089 | Vue 3 SPA, nginx reverse proxy |
| `backend` | 8088 | Server API + Agent API (chung container) |
| `builder` | nội bộ | Arduino compile service |
| `postgres` | nội bộ | Database |

> Server (:8000) và Agent (:8001) chạy trong cùng 1 container (`backend`), quản lý bởi `start.sh`.

---

## Cài đặt & chạy

### Yêu cầu
- Docker Desktop
- File offline ESP32 đã có sẵn trong `mini_arduinogen_backend/` (không cần tải thêm)

### Các bước

```bash
# 1. Clone repo
git clone https://github.com/mnhut0550/mini_arduino_agent.git
cd mini_arduino_agent

# 2. Tạo file .env
cp .env.example .env
# Điền các biến: POSTGRES_*, OPENAI_API_KEY, SECRET_KEY, ...

# 3. Build & chạy
docker compose up --build -d

# 4. Mở trình duyệt
http://localhost:8089
```

### Biến môi trường quan trọng

| Biến | Mô tả |
|------|-------|
| `OPENAI_API_KEY` | API key OpenAI |
| `SECRET_KEY` | JWT secret |
| `POSTGRES_USER/PASSWORD/DB` | Thông tin database |
| `FRONTEND_PORT` | Port frontend (mặc định 8089) |
| `SERVER_PORT` | Port backend API (mặc định 8088) |
| `INTERNAL_API_KEY` | Key xác thực giao tiếp nội bộ Agent↔Server |

---

## Frontend (Vue 3)

**Công nghệ:** Vue 3, Pinia, Vue Router, Tailwind CSS, Vite

**Chức năng chính:**
- Đăng ký / đăng nhập / xác thực OTP qua email
- Chat với AI theo session, lịch sử chat
- Streaming response realtime (SSE qua fetch)
- Step notifications hiển thị trạng thái agent đang làm gì
- Revision panel: xem lịch sử các phiên bản code, so sánh diff, download firmware
- Compile trực tiếp từ chat (nhắn "biên dịch v2" hoặc nhấn nút compile trên code bubble)
- Download firmware `.bin`/`.hex` từ Revision panel
- Dark mode, sidebar thu gọn

**Composables chính:**

| File | Vai trò |
|------|---------|
| `useChatSession.js` | Quản lý messages, gửi/nhận streaming SSE |
| `useChatList.js` | Danh sách chat sessions |
| `useMessageNotifications.js` | Step notifications (Đang xử lý, Đang viết code...) |
| `useRevisions.js` | Lịch sử revision, diff, download firmware |

---

## Backend — Server (:8000)

**Công nghệ:** FastAPI, SQLAlchemy, PostgreSQL, httpx

**Vai trò:** Cổng chính — xác thực JWT, quản lý user/session/message, proxy request đến Agent.

**API chính:**

| Endpoint | Mô tả |
|----------|-------|
| `POST /auth/login` | Đăng nhập, trả JWT |
| `POST /auth/register` | Đăng ký |
| `POST /sessions` | Tạo session mới |
| `POST /sessions/{id}/messages` | Gửi message (streaming SSE) |
| `GET /sessions/{id}/messages` | Lịch sử messages |
| `GET /revisions` | Danh sách revision của session |
| `GET /revisions/{id}/download` | Download firmware artifact |

---

## Backend — Agent (:8001)

**Công nghệ:** FastAPI, LangGraph, LangChain, OpenAI GPT-4o

**Vai trò:** Xử lý logic AI — phân tích yêu cầu, sinh code, điều phối compile, sửa lỗi.

### Pipeline (LangGraph)

```
[reasoning] → router
    ├── create_code → [task_clarification] → [generate_code] → [validate_code] → [analyze_code] → [create_revision] → [response]
    ├── compile     → [compile] → [response]
    └── fix_error   → [get_build_log] → [analyze_error] → [fix_code] → [analyze_code] → ...
```

### Danh sách Agent

| Agent | File | Chức năng |
|-------|------|-----------|
| **ReasoningAgent** | `reasoning_agent.py` | Phân tích intent người dùng (tạo code / compile / chat / fix), phân loại để router đi đúng nhánh |
| **TaskClarificationAgent** | `task_clarification_agent.py` | Quyết định có cần hỏi thêm thông tin không. Nếu yêu cầu đủ rõ thì tiếp tục, nếu thiếu thì hỏi lại user |
| **CodeGeneratorAgent** | `code_agents.py` | Sinh code Arduino/ESP32 non-blocking chuẩn production từ mô tả yêu cầu |
| **ErrorAnalyzerAgent** | `error_agents.py` | Phân tích log lỗi compile, xác định loại lỗi (syntax/library/logic), tìm dòng gây lỗi |
| **ResponseComposerAgent** | `response_agent.py` | Soạn câu trả lời cuối cùng gửi về người dùng (thân thiện, có context) |
| **TitleAgent** | `title_agent.py` | Tự động đặt tiêu đề cho session dựa vào nội dung tin nhắn đầu tiên |

---

## Backend — Builder (:8003)

**Công nghệ:** FastAPI, arduino-cli

**Vai trò:** Nhận code từ Agent, compile bằng `arduino-cli`, trả kết quả build (log, artifacts).

**Flow compile:**
1. Nhận `POST /compile` với `code_source`, `session_id`, `revision_id`, `board`
2. Static check code trước (kiểm tra `setup()`, `loop()`, unmatched braces, missing includes)
3. Detect board/libraries từ `#include` (fallback về ESP32)
4. Cài core/lib nếu chưa có
5. Chạy `arduino-cli compile`
6. Nếu lỗi → gọi Agent `/fix-code` tự sửa (tối đa `MAX_FIX_ATTEMPTS` lần)
7. Trả về build log + artifacts (`.bin`, `.hex`, `.elf`)

**Build artifacts** lưu tại `/builds/{session_id}/{revision_id}/output/`

---

## Tài khoản test

Khi khởi động lần đầu, hệ thống tự tạo sẵn 1 tài khoản:

| Field | Giá trị |
|-------|---------|
| Username | `admin` |
| Password | `admin123` |
| Email | `admin@localhost` |

---

## Lưu ý

- Server chỉ chạy **1 worker** (`SERVER_WORKERS=1`) vì SSE streaming dùng in-memory queue, không share được giữa nhiều process.
- Agent có thể chạy nhiều worker (`AGENT_WORKERS=4`).
- Builder luôn build lại từ đầu (`no_cache: true`) khi `docker compose up --build`.
- Để thêm board mới (ESP8266, STM32, v.v.), cập nhật `library_map.py` và `detect_board_and_libraries()` trong `board_setup.py`.
