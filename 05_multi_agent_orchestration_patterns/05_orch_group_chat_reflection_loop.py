"""
====================================================================
LAB 05/05 · Group chat / Reflection loop: Generator <-> Critic
--------------------------------------------------------------------
Dịch vụ      : Microsoft Agent Framework (GroupChatBuilder) + Foundry
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: AutoGen + Semantic Kernel -> Agent Framework.
Chạy         : uv run 05_multi_agent_orchestration_patterns/05_orch_group_chat_reflection_loop.py
Trọng tâm    : GroupChatBuilder điều phối LƯỢT NÓI chung giữa nhiều agent
               (transcript chung), có max_rounds làm chặn an toàn và dừng sớm
               ngay khi phát hiện MARKER chặt ('PASS') — tránh so khớp lỏng
               'ĐẠT' (dễ khớp nhầm khi model nói 'CHƯA ĐẠT').
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import os
import sys
import asyncio

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
from azure.identity import DefaultAzureCredential

# ── SDK Agent Framework ─────────────────────────────────────────
# Message: 1 lượt nói trong transcript group chat; có .author_name (tên participant) và .text (nội dung đã gộp).
from agent_framework import Agent, Message
from agent_framework.foundry import FoundryChatClient
# GroupChatBuilder: điều phối group chat DỰNG SẴN (gói agent-framework-orchestrations).
from agent_framework.orchestrations import GroupChatBuilder

# Marker chuẩn để critic báo ĐẠT — bắt buộc nằm ở đầu câu trả lời nếu slogan đạt yêu cầu
PASS_MARKER = "PASS"


def require_env(*names: str) -> dict:
    """Nạp .env và kiểm tra các biến cấu hình bắt buộc; dừng sớm nếu thiếu biến nào."""
    load_dotenv()  # Đọc file .env nếu có ở thư mục hiện tại/cha
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)  # Lấy giá trị biến môi trường theo tên
        if value:
            values[name] = value  # Lưu vào dict kết quả nếu đã có giá trị
        else:
            missing.append(name)  # Ghi nhận tên biến còn thiếu
    if missing:
        # Thoát chương trình và báo rõ biến nào cần thêm vào .env
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def make_agent(chat_client: FoundryChatClient, name: str, instructions: str) -> Agent:
    """Tạo agent dùng CHUNG chat_client để tránh khởi tạo lặp lại credential/client."""
    return Agent(client=chat_client, name=name, instructions=instructions)


def is_approved(feedback: str) -> bool:
    """Trả về True nếu phản hồi bắt đầu bằng PASS_MARKER chặt (sau khi chuẩn hóa khoảng trắng/chữ hoa).

    Không dùng toán tử 'in' với từ 'ĐẠT' vì chuỗi như 'CHƯA ĐẠT' cũng chứa 'ĐẠT'
    dẫn đến dừng vòng lặp sai thời điểm.
    """
    if not feedback:
        return False
    return feedback.strip().upper().startswith(PASS_MARKER)


def should_terminate_on_pass(conversation: list[Message]) -> bool:
    """Điều kiện dừng sớm (TerminationCondition): dừng ngay khi 'critic' duyệt bằng PASS_MARKER.

    with_termination_condition LUÔN nhận 1 list[Message] (toàn bộ transcript chung).
    Mỗi Message có .author_name = tên participant (vd 'critic') và .text = nội dung đã gộp,
    nên chỉ cần đọc message cuối — không phải dò nhiều kiểu dữ liệu.
    (Ví dụ trong docstring của GroupChatBuilder cũng lọc bằng msg.author_name.)
    """
    if not conversation:
        return False
    last_message = conversation[-1]  # Lượt nói mới nhất trong transcript
    author_name = (last_message.author_name or "").lower()
    # Nếu biết người nói mà KHÔNG phải critic -> chưa phải lượt duyệt, chưa dừng
    if author_name and "critic" not in author_name:
        return False
    return is_approved(last_message.text)


async def main() -> None:
    # 1. Đọc và xác thực biến môi trường cần thiết cho Foundry
    cfg = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")

    # 2. Mở context manager cho DefaultAzureCredential để quản lý vòng đời token sạch sẽ
    with DefaultAzureCredential() as credential:
        # 3. Khởi tạo 1 FoundryChatClient dùng chung cho mọi agent trong workflow
        chat_client = FoundryChatClient(
            project_endpoint=cfg["FOUNDRY_PROJECT_ENDPOINT"],
            model=cfg["FOUNDRY_MODEL"],
            credential=credential,
        )

        # 4. Tạo hai agent: generator viết/sửa slogan, critic chấm và đưa phản hồi theo format chặt
        generator = make_agent(
            chat_client,
            name="generator",
            instructions=(
                "Bạn là copywriter. Viết hoặc chỉnh sửa slogan ngắn gọn, giàu cảm xúc "
                "dựa trên góp ý mới nhất của critic. Chỉ đưa ra phương án slogan rõ ràng."
            ),
        )
        critic = make_agent(
            chat_client,
            name="critic",
            instructions=(
                "Bạn là giám khảo đánh giá slogan. Kiểm tra độ ngắn gọn, gợi hình và đúng chủ đề. "
                f"Nếu slogan đã đạt: chỉ trả lời đúng '{PASS_MARKER}' ở đầu. "
                "Nếu chưa đạt: trả lời đúng định dạng 'REVISE: <1 điểm cần sửa cụ thể nhất>'."
            ),
        )

        # 5. Bài toán đầu vào cho nhóm thảo luận
        task = "Slogan cho quán cà phê sách yên tĩnh."

        # 6. Xây dựng GroupChat workflow:
        # - participants: các agent chia sẻ chung transcript và luân phiên phát biểu
        # - with_termination_condition: dừng sớm ngay khi critic duyệt ('PASS')
        # - with_max_rounds: giới hạn trên (6 lượt) để đảm bảo luôn dừng dù chưa đạt PASS
        workflow = (
            GroupChatBuilder(participants=[generator, critic])
            .with_termination_condition(should_terminate_on_pass)
            .with_max_rounds(6)
            .build()
        )

        # 7. Thực thi workflow bất đồng bộ và in toàn bộ output/transcript thu được
        result = await workflow.run(task)
        print("== Transcript group chat ==")
        for output in result.get_outputs():
            print(output)


if __name__ == "__main__":
    # Điểm vào chuẩn của file script độc lập; bắt lỗi cấp cao nhất và thoát gọn
    try:
        asyncio.run(main())
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 05_multi_agent_orchestration_patterns/05_orch_group_chat_reflection_loop.py
# == Transcript group chat ==
# The group chat has reached its termination condition.
#
# ── Đọc output ──
# - Đây là output sau khi THÊM selection_func (hoặc orchestrator_agent) vào GroupChatBuilder. Với agent-framework-orchestrations 1.4, code trên dừng ở build():
#   "[LỖI] ValueError: No orchestrator has been configured. Pass orchestrator_agent, orchestrator, or selection_func to the constructor."
# - Dù tên mục là "Transcript", mặc định chỉ in 1 câu báo lý do dừng. Muốn thấy từng lượt nói: thêm output_from="all".
# - Câu này nghĩa là critic đã trả PASS. Nếu hết 6 lượt mà chưa PASS: "The group chat has reached the maximum number of rounds."
