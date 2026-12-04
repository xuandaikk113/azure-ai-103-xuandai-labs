"""
====================================================================
LAB 06/08 · Gọi THẲNG Work IQ qua A2A (không cần Foundry agent)
--------------------------------------------------------------------
Mục tiêu     : Lấy token người dùng, gửi 1 câu hỏi, rồi hỏi tiếp trong cùng hội thoại.
Dịch vụ      : Work IQ API (giao thức A2A 1.0)
Biến .env    : WORK_IQ_TENANT_ID, WORK_IQ_CLIENT_ID
SDK tiền nhiệm: không có. Lab dùng httpx để thấy rõ request A2A thật.
Chạy         : uv run 06_rag_and_foundry_iq_grounding/08_work_iq_a2a_direct_call.py
Cần trước    : App registration kiểu public client, redirect URI http://localhost,
               quyền delegated WorkIQAgent.Ask đã admin consent; tenant có Copilot Credits.
Lưu ý        : Token của `az login` không dùng được: token phải cấp cho app BẠN đăng ký.
               Câu trả lời có thể chứa dữ liệu công việc thật. Đừng commit kết quả.
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát khi lỗi
import uuid                     # tạo id cho request và message

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# InteractiveBrowserCredential: mở trình duyệt cho người dùng đăng nhập (delegated).
from azure.identity import InteractiveBrowserCredential

# ── gọi HTTP ────────────────────────────────────────────────────
# httpx: thư viện gửi request HTTP.
import httpx

WORK_IQ_A2A_URL = "https://workiq.svc.cloud.microsoft/a2a/"
WORK_IQ_SCOPE = "api://workiq.svc.cloud.microsoft/WorkIQAgent.Ask"


def require_env(*names: str) -> dict:
    """Đọc các biến BẮT BUỘC; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def build_request(question: str, context_id: str | None = None) -> dict:
    """Tạo body JSON-RPC cho method SendMessage của A2A 1.0."""
    message = {
        "role": "ROLE_USER",
        "messageId": str(uuid.uuid4()),
        "parts": [{"text": question}],
        # Câu hỏi có "hôm nay" cần múi giờ. Đơn vị là PHÚT: UTC+7 = 420.
        "metadata": {"Location": {"timeZoneOffset": 420, "timeZone": "Asia/Ho_Chi_Minh"}},
    }
    if context_id:
        message["contextId"] = context_id      # nối tiếp hội thoại cũ
    return {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "SendMessage", "params": {"message": message}}


def parse_response(payload: dict) -> tuple[str, str]:
    """Trả về (câu trả lời, contextId). Lỗi JSON-RPC vẫn có thể đi kèm HTTP 200 nên phải tự kiểm tra."""
    if "error" in payload:
        raise RuntimeError(f"Work IQ báo lỗi: {payload['error']}")
    task = payload["result"]["task"]
    if task["status"]["state"] != "TASK_STATE_COMPLETED":
        raise RuntimeError(f"Task chưa xong: {task['status']}")
    texts = [part["text"] for artifact in task.get("artifacts", []) for part in artifact["parts"] if "text" in part]
    return "\n".join(texts), task["contextId"]


def send_question(http_client: httpx.Client, token: str, question: str, context_id: str | None = None) -> tuple[str, str]:
    response = http_client.post(
        WORK_IQ_A2A_URL,
        json=build_request(question, context_id),
        # BẪY: thiếu A2A-Version thì server hiểu là v0.3 -> lỗi -32601 "Method not found".
        headers={"Authorization": f"Bearer {token}", "A2A-Version": "1.0"},
    )
    response.raise_for_status()
    return parse_response(response.json())


def self_test() -> None:
    """Kiểm tra phần tạo/đọc JSON, không gọi mạng: uv run <file> --self-test"""
    assert "contextId" not in build_request("a")["params"]["message"]
    assert build_request("a", "ctx-1")["params"]["message"]["contextId"] == "ctx-1"
    task = {"contextId": "ctx-1", "status": {"state": "TASK_STATE_COMPLETED"}, "artifacts": [{"parts": [{"text": "ok"}]}]}
    assert parse_response({"result": {"task": task}}) == ("ok", "ctx-1")
    for bad in ({"error": {"code": -32601}}, {"result": {"task": {**task, "status": {"state": "TASK_STATE_FAILED"}}}}):
        try:
            parse_response(bad)
        except RuntimeError:
            continue
        raise AssertionError("Phải báo lỗi")
    print("self-test OK")


def main() -> None:
    if "--self-test" in sys.argv:
        return self_test()
    config = require_env("WORK_IQ_TENANT_ID", "WORK_IQ_CLIENT_ID")
    credential = InteractiveBrowserCredential(
        tenant_id=config["WORK_IQ_TENANT_ID"], client_id=config["WORK_IQ_CLIENT_ID"],
    )
    token = credential.get_token(WORK_IQ_SCOPE).token

    with httpx.Client(timeout=120) as http_client:
        answer, context_id = send_question(http_client, token, "Hôm nay tôi có cuộc họp nào?")
        print("Trả lời 1:", answer)
        # Gửi lại contextId -> Work IQ nhớ câu trước.
        answer, _ = send_question(http_client, token, "Cuộc nào quan trọng nhất?", context_id)
        print("Trả lời 2:", answer)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── THI NHỚ (theo Microsoft Learn 11/2026) ──────────────────────
# - A2A = hỏi Work IQ như hỏi một agent khác. MCP (lab 06/07) = dùng Work IQ như bộ tool.
# - contextId giữ hội thoại; messageId phải mới ở mỗi tin nhắn.
# - App desktop -> public client. App web phía server -> confidential client + OBO (gọi thay người dùng).
