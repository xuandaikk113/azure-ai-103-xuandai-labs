# XuanDai-Labs — Hands-on ôn thi Azure AI-103

Bộ **128 lab Python độc lập** (81 lab chính + 47 lab `advanced_labs/`; 9 nhóm chủ đề + nền tảng `00`) để học kiến thức thi
**AI-103 – Developing AI Apps and Agents on Azure** bằng cách viết code để hiểu rõ thư viện / sdk / framework.

## Đọc gì trước (quan trọng nhất)

**3 loại file cần đọc chính:**

| File                            | Dùng để                                                                             |
| ------------------------------- | -------------------------------------------------------------------------------------- |
| [`GLOSSARY.md`](GLOSSARY.md)   | Tra nghĩa thuật ngữ và từ viết tắt.                                             |
| [`MINDMAP.html`](MINDMAP.html) | Nhìn toàn cảnh: các dịch vụ liên quan nhau thế nào (mở bằng trình duyệt). |
| `NN_*/_REVIEW.md`             | Ôn từng chương: tóm tắt, dễ nhầm, bẫy đề thi, tình huống → chọn gì.    |

**Sắp thi?** Đọc [`EXAM_DAY.md`](EXAM_DAY.md) — kinh nghiệm thi thật: số câu, 3 phần đề, dạng câu, nút tra Learn.

**Chương cần focus:** `02` GenAI chat · `03` Agent · `04` Hội thoại & bộ nhớ · `06` RAG · `07` Vision/Language/Speech · `08` Information extraction.

## Bắt đầu

```bash
uv sync                                   # tạo .venv + cài thư viện từ pyproject.toml
cp .env.example .env                      # rồi điền giá trị thật
uv run 02_genai_chat_alternatives/01_chat_azure_openai_sdk_completions.py
python _smoke_check.py                     # nghiệm thu: biên dịch mọi lab + check .env (KHÔNG gọi Azure)
```

## Tài liệu

- **`AGENTS.md`** — luật dự án (comment tiếng Việt, standalone, uv, SDK 2026…).
- **`PLAN.md`** — bản đồ lab theo chương: mỗi file học gì + điểm cần nhớ.
- **`COVERAGE.md`** — bản đồ lab ↔ 5 nhóm kỹ năng thi (skills measured).
- **`GLOSSARY.md`** — tra thuật ngữ (bảng theo chủ đề) · **`MINDMAP.html`** — sơ đồ quan hệ hệ sinh thái.
- **`ENDPOINTS.md`** — bảng tra endpoint/URL/token-scope theo dịch vụ (portal, resource endpoint, scope keyless, SDK).
- **`ERROR_CODES.md`** — bảng mã lỗi (HTTP 4xx/5xx, `error.code`, trạng thái run agent) + giải thích dễ hiểu + cách xử lý.
- **`EXAM_DAY.md`** — kinh nghiệm thi thật: số câu, thời gian, 3 phần đề (không quay lại được), dạng câu dropdown CLI/method, chuẩn bị máy.
- **`MSLEARN_SEARCH.md`** — cách tra Microsoft Learn khi thi: luật phòng thi, từ khóa nên gõ, tên cũ → tên mới.
- **`review_questions/`** — câu hỏi luyện tập theo chương (`REVIEW_QUESTIONS.md`) + **`quiz.html`** (mở bằng trình duyệt, làm quiz).
- **`MINDMAP.html`** cần Internet (tải mermaid từ CDN).
- Hướng dẫn làm tay trên Portal nằm trong comment **cuối file `.py`**: tìm `HƯỚNG DẪN PORTAL`. Lab cần storage account / container / queue: tìm `HƯỚNG DẪN STORAGE`.
- Mỗi chương có **`_REVIEW.md`** — 1 chỗ ôn duy nhất: tóm tắt · cú pháp cần nhớ · dễ nhầm · từng chủ đề · bẫy đề thi · tình huống → chọn gì. Chương 06–08 có thêm bảng option SDK (lab tương ứng ở `advanced_labs/`).
- **`_template.py`** — khung chuẩn để copy khi tạo lab mới (đã ép stdout UTF-8 cho Windows).
- **`_smoke_check.py`** — kiểm tra nhanh toàn bộ 128 lab (biên dịch + so `.env`).
- **`.env.example`** — biến môi trường mẫu · **`assets/`** — dữ liệu mẫu (xem `assets/README.md`).

## Nhóm lab

| #  | Thư mục                                 | Chủ đề                                                                             |
| -- | ----------------------------------------- | ------------------------------------------------------------------------------------- |
| 00 | `00_azure_foundations`                  | Nền tảng Azure (HTML+diagram): fundamentals, RBAC, networking, CI/CD + provisioning |
| 01 | `01_foundry_setup_and_deployments`      | Auth, deploy model (OpenAI/non-OpenAI), project, content safety                       |
| 02 | `02_genai_chat_alternatives`            | Các cách gọi GenAI chat & multimodal                                               |
| 03 | `03_build_and_deploy_agents`            | Xây & deploy agent (Foundry Agent Service + Agent Framework)                         |
| 04 | `04_agent_conversation_management`      | Quản lý hội thoại & bộ nhớ agent                                                |
| 05 | `05_multi_agent_orchestration_patterns` | Điều phối multi-agent (các kiến trúc)                                           |
| 06 | `06_rag_and_foundry_iq_grounding`       | RAG, Azure AI Search, Foundry IQ                                                      |
| 07 | `07_vision_language_and_speech`         | Vision, Language, Translator, Speech                                                  |
| 08 | `08_information_extraction`             | Document Intelligence & Content Understanding                                         |
| 09 | `09_observability_and_tracing`          | Tracing (OpenTelemetry), monitoring & online evaluation                               |

## Lộ trình học gợi ý (learner path)

0. **Hạ tầng Azure** → mở `00_azure_foundations/azure_foundations.html` (tài nguyên, RBAC, networking, CI/CD) + provisioning `00/01` & RBAC bằng code `00/02-06` (scope, managed identity, custom role, audit).
1. **Nền tảng Foundry** → `01` (auth keyless → deploy model → project → content safety).
2. **Gọi GenAI** → `02` (chat completions → Responses API → streaming/JSON → multimodal → prompt engineering).
3. **Agent cơ bản** → `03/01-03` (prompt agent → function tool → code interpreter/file search).
4. **Hội thoại & bộ nhớ** → `04`.
5. **Agent nâng cao & tools** → `03/04-18` (MCP/A2A, Agent Framework, hosted, Bing/OpenAPI/Functions/Web IQ, publish lên Teams/A2A).
6. **Multi-agent** → `05` (sequential → concurrent → handoff → supervisor → reflection).
7. **RAG & grounding** → `06`.
8. **Vision / Language / Speech** → `07` (phân tích → tạo ảnh/video → speech).
9. **Information extraction** → `08`.
10. **Vận hành** → `09` (tracing, monitoring). Đối chiếu `COVERAGE.md` để không bỏ sót.

> Mỗi chương có thể ôn nhanh bằng **`_REVIEW.md`** (tóm tắt + chỗ dễ nhầm + exam tips).

> Trạng thái kỳ thi: AI-103 đang **beta** (tính đến 11/2026). Luôn đối chiếu
> [Study guide chính thức](https://learn.microsoft.com/credentials/certifications/resources/study-guides/ai-103)
> vì skills outline có thể còn đổi.
