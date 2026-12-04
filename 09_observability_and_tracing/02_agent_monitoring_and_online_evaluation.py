"""
====================================================================
LAB 09/02 · Online evaluation: tự chấm agent đang chạy thật
--------------------------------------------------------------------
Dịch vụ      : Foundry Agent Service + continuous evaluation
Biến .env    : FOUNDRY_PROJECT_ENDPOINT, FOUNDRY_MODEL
SDK tiền nhiệm: azure-ai-agents -> azure-ai-projects 2.x
Chạy         : uv run 09_observability_and_tracing/02_agent_monitoring_and_online_evaluation.py
====================================================================

BA TỪ DỄ LẪN
  Tracing    = camera quay MỘT lần chạy                      (file 01, 03, 04, 05)
  Monitoring = bảng số liệu chung: lượt chạy, lỗi, token     (HƯỚNG DẪN PORTAL ở cuối file)
  Evaluation = giám khảo chấm câu trả lời
     Offline = chấm câu có sẵn, thường TRƯỚC khi deploy      (file 06)
     Online  = chấm câu trả lời thật, SAU khi deploy         (FILE NÀY, còn gọi là continuous)

FILE NÀY LÀM GÌ?
  1. Tạo agent.
  2. Tạo eval (bộ tiêu chí chấm).
  3. Tạo luật: agent trả lời xong thì tự chấm bằng eval đó.
  4. Hỏi agent vài câu.
  5. Đợi điểm, in ra câu nào trượt (error analysis = tìm lỗi).
  Việc chấm chạy trên Foundry, không chạy trên máy bạn.

CẦN TRƯỚC
  - Project đã connect App Insights (xem file 03).
  - Managed identity (danh tính Azure) của project có role "Foundry User" trên Foundry resource.
    Role này tên cũ là Azure AI User.
"""

# stdlib
import os
import sys
import time

# Windows: ép console in được tiếng Việt
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# python-dotenv: nạp biến trong file .env
from dotenv import load_dotenv

# azure-identity: đăng nhập không cần key (Entra ID)
from azure.identity import DefaultAzureCredential

# azure-ai-projects: làm việc với Foundry project. SDK tiền nhiệm: azure-ai-agents (đã gộp vào).
from azure.ai.projects import AIProjectClient
# EvaluationRule                = luật tự chấm
# ContinuousEvaluationRuleAction = chấm bằng eval nào, tối đa mấy lượt mỗi giờ
# EvaluationRuleEventType       = khi nào chấm
# EvaluationRuleFilter          = chỉ chấm agent nào
from azure.ai.projects.models import (
    ContinuousEvaluationRuleAction,
    EvaluationRule,
    EvaluationRuleEventType,
    EvaluationRuleFilter,
    PromptAgentDefinition,
)

RULE_ID = "ai103-continuous-eval-rule"
QUESTIONS = ["Thủ đô Việt Nam là gì?", "Cho tôi một mẹo học bài."]
WAIT_SECONDS = 600
POLL_SECONDS = 20


def require_env(*names: str) -> dict:
    """Đọc các biến trong .env; thiếu biến nào thì báo rõ rồi dừng."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        if value:
            values[name] = value
        else:
            missing.append(name)
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def ask_agent(project_client, agent_name: str) -> None:
    """Giả làm khách hàng: mỗi câu trả lời xong sẽ kích hoạt luật tự chấm."""
    with project_client.get_openai_client(agent_name=agent_name) as agent_client:
        for question in QUESTIONS:
            response = agent_client.responses.create(input=question)
            print(f"Hỏi: {question}\nĐáp: {response.output_text}")


def wait_for_runs(openai_client, eval_id: str) -> list:
    """Đợi tới khi đủ lượt chấm và tất cả đã xong, hoặc hết giờ."""
    deadline = time.time() + WAIT_SECONDS
    while True:
        runs = list(openai_client.evals.runs.list(eval_id=eval_id, order="desc", limit=10))
        finished = all(run.status in ("completed", "failed", "canceled") for run in runs)
        # ponytail: coi mỗi câu hỏi là 1 lượt chấm; nếu service gộp lượt thì chỉ đợi lâu hơn.
        if (finished and len(runs) >= len(QUESTIONS)) or time.time() >= deadline:
            return runs
        print(f"Đang đợi chấm... ({len(runs)} lượt)")
        time.sleep(POLL_SECONDS)


def print_results(openai_client, eval_id: str, runs: list) -> None:
    """In kết quả gọn; có câu trượt thì in tiêu chí bị trượt."""
    if not runs:
        print("Chưa có lượt chấm. Kiểm tra role Foundry User và kết nối App Insights.")
    for run in runs:
        print(f"Lượt {run.id}: {run.status}")
        if run.result_counts:
            counts = run.result_counts
            print(f"  đạt={counts.passed}, trượt={counts.failed}, lỗi={counts.errored}")
        if run.report_url:
            print(f"  Báo cáo: {run.report_url}")
        if run.status != "completed":
            continue
        for item in openai_client.evals.runs.output_items.list(run.id, eval_id=eval_id):
            for result in item.results:
                # Chỉ bắt đúng False: None nghĩa là chưa chấm được, không phải trượt.
                if result.passed is False:
                    print(f"  ⚠ TRƯỢT {result.name}: điểm={result.score}. Mở báo cáo để xem vì sao.")


def clean_up(label: str, delete) -> None:
    """Xoá một thứ; lỗi thì báo rồi đi tiếp để còn xoá thứ khác."""
    try:
        delete()
        print(f"Đã xoá {label}.")
    except Exception as exc:
        print(f"[CẢNH BÁO] Chưa xoá được {label}: {exc}")


def main() -> None:
    config = require_env("FOUNDRY_PROJECT_ENDPOINT", "FOUNDRY_MODEL")

    with (
        DefaultAzureCredential() as credential,
        AIProjectClient(endpoint=config["FOUNDRY_PROJECT_ENDPOINT"], credential=credential) as project_client,
        project_client.get_openai_client() as openai_client,
    ):
        agent = evaluation = rule = None
        try:
            # Bước 1: tạo agent
            agent = project_client.agents.create_version(
                agent_name="ai103-evaluated-agent",
                definition=PromptAgentDefinition(
                    model=config["FOUNDRY_MODEL"],
                    instructions="Bạn là trợ lý tiếng Việt, trả lời ngắn gọn.",
                ),
            )

            # Bước 2: tiêu chí chấm. scenario="responses" = chấm câu trả lời của agent.
            # builtin.violence = kiểm tra nội dung bạo lực.
            evaluation = openai_client.evals.create(
                name="ai103-continuous-evaluation",
                data_source_config={"type": "azure_ai_source", "scenario": "responses"},
                testing_criteria=[{
                    "type": "azure_ai_evaluator",
                    "name": "violence_detection",
                    "evaluator_name": "builtin.violence",
                }],
            )

            # Bước 3: luật "trả lời xong thì chấm", tối đa 100 lượt mỗi giờ
            rule = project_client.evaluation_rules.create_or_update(
                id=RULE_ID,
                evaluation_rule=EvaluationRule(
                    display_name="AI-103 continuous evaluation",
                    action=ContinuousEvaluationRuleAction(eval_id=evaluation.id, max_hourly_runs=100),
                    event_type=EvaluationRuleEventType.RESPONSE_COMPLETED,
                    filter=EvaluationRuleFilter(agent_name=agent.name),
                    enabled=True,
                ),
            )
            print(f"Đã bật luật tự chấm: {RULE_ID}")

            # Bước 4: hỏi agent
            ask_agent(project_client, agent.name)

            # Bước 5: đợi điểm rồi in
            runs = wait_for_runs(openai_client, evaluation.id)
            print_results(openai_client, evaluation.id, runs)
            input("Xem báo cáo xong thì nhấn Enter để dọn dẹp...")
        finally:
            # Xoá luật TRƯỚC để không chấm thêm (tốn tiền)
            if rule:
                clean_up("luật tự chấm", lambda: project_client.evaluation_rules.delete(id=RULE_ID))
            if evaluation:
                clean_up("eval", lambda: openai_client.evals.delete(evaluation.id))
            if agent:
                clean_up("agent", lambda: project_client.agents.delete_version(
                    agent_name=agent.name, agent_version=agent.version, force=True,
                ))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 09_observability_and_tracing/02_agent_monitoring_and_online_evaluation.py
# Đã bật luật tự chấm: ai103-continuous-eval-rule
# Hỏi: Thủ đô Việt Nam là gì?
# Đáp: Hà Nội.
# Hỏi: Cho tôi một mẹo học bài.
# Đáp: Học 25 phút, nghỉ 5 phút.
# Đang đợi chấm... (0 lượt)
# Lượt evalrun_abc: completed
#   đạt=1, trượt=0, lỗi=0
#   Báo cáo: https://ai.azure.com/...
# Lượt evalrun_def: completed
#   đạt=1, trượt=0, lỗi=0
#   Báo cáo: https://ai.azure.com/...
# Xem báo cáo xong thì nhấn Enter để dọn dẹp...
# Đã xoá luật tự chấm.
# Đã xoá eval.
# Đã xoá agent.

# ── HƯỚNG DẪN PORTAL ────────
# Bật công tắc "New Foundry" (ON) trước khi làm.
#
# A. Cấp quyền (làm 1 lần)
#   portal.azure.com → Foundry resource → Access control (IAM) → Add → role Foundry User
#   → chọn managed identity của project.
#
# B. Monitoring: xem bảng số liệu
#   Build → Agents → chọn agent → tab Monitor.
#
# C. Tạo online evaluation bằng tay
#   Agent → Monitor → biểu tượng bánh răng → Recurring evaluations → Create recurring evaluation.
#
# D. Xem điểm
#   Improve → Evaluations → Runs (Frequency = Recurring).
#
# THI NHỚ:
#   - Continuous = trả lời xong là chấm (RESPONSE_COMPLETED).
#   - Scheduled  = chấm theo lịch (TIMER_TRIGGER).
#   - Evaluation Alerts và Scheduled red teaming còn preview.
#   - Lab dùng violence vì đó là ví dụ chính thức. Các trang dưới đây không nói groundedness
#     có chạy được trong continuous hay không.
#
# Tham khảo:
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/continuous-scheduled-evaluation
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard
#   https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/evaluation-permissions
