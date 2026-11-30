"""
====================================================================
LAB 04/02 · Hội thoại server-managed: Conversations API (Foundry)
--------------------------------------------------------------------
Dịch vụ      : Microsoft Foundry (Conversations + Responses)
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: Threads/Runs của Assistants API cũ -> nay là Conversations API.
Chạy         : uv run 04_agent_conversation_management/02_conv_server_managed_threads_and_runs.py
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK ─────────────────────────────────────────────────────────
from azure.ai.projects import AIProjectClient   # get_openai_client() -> dùng Conversations/Responses


def require_env(*names: str) -> dict:
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def main() -> None:
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")
    model = cfg["FOUNDRY_MODEL"]

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project,
        project.get_openai_client() as openai_client,
    ):
        # 1) Tạo conversation RỖNG (server GIỮ lịch sử — khác lab 04/01 stateless)
        conversation = openai_client.conversations.create()
        print("conversation id:", conversation.id)

        # 2) Hội thoại 2 lượt để CHỨNG MINH server tự nhớ ngữ cảnh.
        #    Mỗi lượt: thêm message của user vào conversation rồi gọi responses.create.
        #    KHÔNG gửi lại lịch sử — server tự nhớ qua conversation.id. Lượt 2 ("ở đó") chỉ
        #    trả lời đúng NẾU server còn nhớ "Pháp" ở lượt 1 -> bằng chứng state phía server.
        try:
            for question in ["Thủ đô nước Pháp là gì?", "Dân số ở đó khoảng bao nhiêu?"]:
                # Thêm message user vào conversation (items API thay cho add-message-to-thread cũ)
                openai_client.conversations.items.create(
                    conversation_id=conversation.id,
                    items=[{"type": "message", "role": "user", "content": question}],
                )
                # Gọi model trên conversation — không truyền input/lịch sử, server tự lấy từ conversation
                assistant_response = openai_client.responses.create(
                    model=model, conversation=conversation.id,
                )
                print(f"User: {question}\nBot : {assistant_response.output_text}\n")
        finally:
            # 3) Dọn dẹp — xoá conversation test dù có lỗi hay không
            openai_client.conversations.delete(conversation_id=conversation.id)
            print("Đã xoá conversation.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")
