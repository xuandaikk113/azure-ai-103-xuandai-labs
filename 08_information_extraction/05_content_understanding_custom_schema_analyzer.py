"""
====================================================================
LAB 08/05 · Content Understanding: Custom analyzer (schema tự định nghĩa)
--------------------------------------------------------------------
Dịch vụ      : Azure AI Content Understanding
Biến .env    : CONTENT_UNDERSTANDING_ENDPOINT, CONTENT_UNDERSTANDING_API_KEY, CU_DOCUMENT_URL
               (tuỳ chọn) CU_COMPLETION_MODEL, CU_EMBEDDING_MODEL
Điều kiện    : resource đã cấu hình default model deployments (completion + embedding).
SDK tiền nhiệm: REST thủ công bằng requests -> azure-ai-contentunderstanding.
Chạy         : uv run 08_information_extraction/05_content_understanding_custom_schema_analyzer.py
Luồng        : create analyzer (field schema: extract/generate/classify) -> analyze -> delete.
               begin_create_analyzer nhận định nghĩa qua tham số 'resource'.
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
from azure.core.credentials import AzureKeyCredential

# ── SDK Content Understanding ───────────────────────────────────
from azure.ai.contentunderstanding import ContentUnderstandingClient
from azure.ai.contentunderstanding.models import AnalysisInput, AnalysisResult

CUSTOM_ANALYZER_ID = "ai103-contract-analyzer"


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
    cfg = require_env("CONTENT_UNDERSTANDING_ENDPOINT", "CONTENT_UNDERSTANDING_API_KEY", "CU_DOCUMENT_URL")
    client = ContentUnderstandingClient(
        endpoint=cfg["CONTENT_UNDERSTANDING_ENDPOINT"],
        credential=AzureKeyCredential(cfg["CONTENT_UNDERSTANDING_API_KEY"]),
    )
    # ── Alternative KEYLESS (Entra ID, khuyến nghị production) — thay cho AzureKeyCredential ──
    #   from azure.identity import DefaultAzureCredential
    #   client = ContentUnderstandingClient(
    #       endpoint=cfg["CONTENT_UNDERSTANDING_ENDPOINT"],
    #       credential=DefaultAzureCredential(),
    #   )
    #   (keyless chạy được khi principal có đúng RBAC data-plane role cho service này —
    #    vd Cognitive Services User trên resource Content Understanding; xem lab 00/04)

    # 1) Định nghĩa analyzer (theo GA API 2025-11-01, Microsoft Learn - analyzer reference):
    #    - baseAnalyzerId: analyzer cha để kế thừa cấu hình. Chỉ 4 giá trị:
    #      prebuilt-document / prebuilt-image / prebuilt-audio / prebuilt-video. Thiếu -> service từ chối.
    #    - models: TÊN model (không phải tên deployment) cho completion + embedding; BẮT BUỘC khi
    #      dùng fieldSchema với base prebuilt-document. Service map tên model -> deployment theo
    #      "defaults" cấu hình ở cấp resource (PATCH /contentunderstanding/defaults - làm 1 lần trước).
    #    - config.estimateFieldSourceAndConfidence: trả về vị trí nguồn + confidence cho field.
    # Mỗi field khai 'method':
    #    - extract : rút thông tin có sẵn trong tài liệu -> BẮT BUỘC estimateSourceAndConfidence=true
    #    - generate: để model SINH ra (vd tóm tắt)
    #    - classify: phân loại vào 1 nhóm cố định (dùng 'enum')
    completion_model = os.getenv("CU_COMPLETION_MODEL", "gpt-4.1")              # tên model completion
    embedding_model = os.getenv("CU_EMBEDDING_MODEL", "text-embedding-3-large")  # tên model embedding
    analyzer_definition = {
        "description": "Trích thông tin hợp đồng",
        "baseAnalyzerId": "prebuilt-document",
        "models": {"completion": completion_model, "embedding": embedding_model},
        "config": {
            "returnDetails": True,                       # trả thêm chi tiết (vị trí, span...)
            "estimateFieldSourceAndConfidence": True,    # grounding + confidence cho mọi field
        },
        "fieldSchema": {
            "fields": {
                "PartyName": {"type": "string", "method": "extract",
                              "estimateSourceAndConfidence": True,
                              "description": "Tên các bên ký hợp đồng"},
                "EffectiveDate": {"type": "date", "method": "extract",
                                  "estimateSourceAndConfidence": True,
                                  "description": "Ngày hợp đồng có hiệu lực"},
                "Summary": {"type": "string", "method": "generate",
                            "description": "Tóm tắt nội dung hợp đồng trong 2-3 câu"},
                "RiskLevel": {"type": "string", "method": "classify",
                              "enum": ["low", "medium", "high"],
                              "description": "Mức rủi ro pháp lý của hợp đồng"},
            }
        },
    }

    # 2) Tạo custom analyzer (long-running). Tham số 'resource' nhận định nghĩa analyzer (JSON/ContentAnalyzer).
    client.begin_create_analyzer(
        analyzer_id=CUSTOM_ANALYZER_ID,
        resource=analyzer_definition,
    ).result()
    print(f"Đã tạo analyzer: {CUSTOM_ANALYZER_ID}")

    try:
        # 3) Phân tích tài liệu thật bằng analyzer vừa tạo
        poller = client.begin_analyze(
            analyzer_id=CUSTOM_ANALYZER_ID,
            inputs=[AnalysisInput(url=cfg["CU_DOCUMENT_URL"])],
        )
        result: AnalysisResult = poller.result()
        fields = result.contents[0].fields or {}
        for name, field in fields.items():
            print(f"  {name}: {field.value if field else None}")
    finally:
        # 4) Dọn dẹp analyzer test
        client.delete_analyzer(analyzer_id=CUSTOM_ANALYZER_ID)
        print("Đã xoá analyzer test.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 08_information_extraction/05_content_understanding_custom_schema_analyzer.py
# Đã tạo analyzer: ai103-contract-analyzer
#   PartyName: Contoso Ltd., Fabrikam Inc.
#   EffectiveDate: 2026-01-01
#   Summary: Hợp đồng dịch vụ giữa Contoso Ltd. và Fabrikam Inc. Contoso cung cấp và bảo trì hệ thống SmartHub trong 12 tháng.
#   RiskLevel: low
# Đã xoá analyzer test.
#
# ── Đọc output ──
# - Giả sử CU_DOCUMENT_URL là một hợp đồng mẫu Contoso - Fabrikam, và service chấp nhận ID analyzer trong code.
# - extract (PartyName, EffectiveDate) lấy từ tài liệu; generate (Summary) tự viết; classify (RiskLevel) chỉ chọn low/medium/high.
# - EffectiveDate được SDK đổi thành datetime.date, in ra dạng YYYY-MM-DD.
# - LƯU Ý: Learn chỉ cho dùng chữ, số, dấu chấm, gạch dưới trong analyzerId. ID 'ai103-contract-analyzer' có gạch ngang nên có thể bị từ chối.
