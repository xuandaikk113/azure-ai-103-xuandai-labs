"""
====================================================================
LAB 07/ADV-04 · PII: categories_filter, domain_filter='phi', và redaction policy
                (CharacterMask / EntityMask / NoMask / SyntheticReplacement)
--------------------------------------------------------------------
Dịch vụ       : Azure AI Language - PII detection
Biến .env     : LANGUAGE_ENDPOINT, LANGUAGE_API_KEY
SDK tiền nhiệm: azure-cognitiveservices-language-textanalytics -> azure-ai-textanalytics 5.4.
Chạy          : uv run 07_vision_language_and_speech/advanced_labs/04_language_pii_categories_phi_domain_redaction_policy.py
====================================================================
⚠ SDK FACT: azure-ai-textanalytics 5.4.0 (API 2023-04-01) CHƯA có tham số redaction policy —
  redacted_text luôn che bằng dấu '*'. Redaction policy (redactionPolicies) chỉ có ở REST
  api-version 2025-11-15-preview trở đi -> phần 3 gọi REST thẳng bằng urllib (stdlib).
"""

# ── stdlib ──────────────────────────────────────────────────────
import os                       # đọc biến môi trường
import sys                      # thoát chương trình khi thiếu cấu hình
import json                     # dựng/đọc body JSON cho REST
import urllib.request           # gọi REST preview (SDK chưa hỗ trợ) — không thêm dependency
import urllib.error             # bắt lỗi HTTP của urllib

# Windows: console mặc định cp1252 không in được tiếng Việt -> ép stdout sang UTF-8.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp file .env vào os.environ.
from dotenv import load_dotenv

# ── xác thực ────────────────────────────────────────────────────
# azure-core: AzureKeyCredential (API key).
from azure.core.credentials import AzureKeyCredential

# ── SDK Azure AI Language ───────────────────────────────────────
# azure-ai-textanalytics (tiền nhiệm: azure-cognitiveservices-language-textanalytics).
# PiiEntityCategory: enum ~170 loại PII (Person, Email, CreditCardNumber, USSocialSecurityNumber, ..., All, Default).
# PiiEntityDomain  : enum domain, hiện chỉ có PROTECTED_HEALTH_INFORMATION = 'phi'.
from azure.ai.textanalytics import TextAnalyticsClient, PiiEntityCategory, PiiEntityDomain

REDACTION_PREVIEW_API_VERSION = "2025-11-15-preview"

SAMPLE_DOCUMENTS = [
    "Patient John Smith, SSN 859-98-0987, phone 425-555-0199, email john@contoso.com, "
    "was prescribed 20mg Lipitor by Dr. Adams at Contoso Hospital on 2026-03-01.",
]


def require_env(*names: str) -> dict:
    """Nạp .env rồi đọc các biến BẮT BUỘC; thiếu biến nào thì báo rõ và thoát."""
    load_dotenv()
    values, missing = {}, []
    for name in names:
        value = os.getenv(name)
        (values.__setitem__(name, value) if value else missing.append(name))
    if missing:
        sys.exit(f"[THIẾU CẤU HÌNH] Thêm vào .env: {', '.join(missing)}")
    return values


def print_pii_results(label: str, results) -> None:
    """In redacted_text + danh sách entity của kết quả PII."""
    print(f"\n-- {label}")
    for document in results:
        if document.is_error:
            print(f"   lỗi: {document.error.code} {document.error.message}")
            continue
        print(f"   redacted: {document.redacted_text}")
        print(f"   entities: {[(entity.text, entity.category) for entity in document.entities]}")


def call_pii_rest_with_redaction_policy(endpoint: str, api_key: str, redaction_policy: dict) -> str:
    """Gọi REST analyze-text (preview) với 1 redaction policy, trả về redactedText."""
    url = f"{endpoint.rstrip('/')}/language/:analyze-text?api-version={REDACTION_PREVIEW_API_VERSION}"
    body = {
        "kind": "PiiEntityRecognition",
        "parameters": {"modelVersion": "latest", "redactionPolicies": [redaction_policy]},
        "analysisInput": {"documents": [{"id": "1", "language": "en", "text": SAMPLE_DOCUMENTS[0]}]},
    }
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers={"Ocp-Apim-Subscription-Key": api_key, "Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read())
    document = payload["results"]["documents"][0]
    # NoMask -> không có trường redactedText.
    return document.get("redactedText", "(NoMask: không trả redactedText, chỉ trả entities)")


def main() -> None:
    config = require_env("LANGUAGE_ENDPOINT", "LANGUAGE_API_KEY")
    client = TextAnalyticsClient(config["LANGUAGE_ENDPOINT"], AzureKeyCredential(config["LANGUAGE_API_KEY"]))

    # ── 1) categories_filter ────────────────────────────────────
    # Mặc định (None) = phát hiện bộ category MẶC ĐỊNH của ngôn ngữ đó.
    # Truyền list -> CHỈ trả/che các category trong list (phần còn lại GIỮ NGUYÊN trong redacted_text).
    # PiiEntityCategory.ALL = mọi category (kể cả loại không bật mặc định cho ngôn ngữ đó).
    print("== 1) categories_filter ==")
    for categories, scenario in [
        (None, "Mặc định: che mọi PII phổ biến"),
        ([PiiEntityCategory.PERSON], "Ẩn danh tên khách hàng trước khi chia sẻ transcript, giữ số điện thoại cho CSKH"),
        ([PiiEntityCategory.US_SOCIAL_SECURITY_NUMBER, PiiEntityCategory.CREDIT_CARD_NUMBER],
         "PCI/tài chính: chỉ che SSN + số thẻ, giữ tên bác sĩ/bệnh viện"),
        ([PiiEntityCategory.ALL], "Ẩn danh tối đa trước khi đưa vào data lake"),
    ]:
        results = client.recognize_pii_entities(SAMPLE_DOCUMENTS, language="en", categories_filter=categories)
        print_pii_results(f"categories_filter={[str(category) for category in categories] if categories else None} | {scenario}", results)

    # ── 2) domain_filter='phi' ──────────────────────────────────
    # None (mặc định) = PII chung. 'phi' (PiiEntityDomain.PROTECTED_HEALTH_INFORMATION) = chỉ trả PII
    # thuộc nhóm thông tin sức khoẻ được bảo vệ (HIPAA) -> dùng cho bệnh án.
    # ⚠ Bẫy: domain_filter='phi' KHÔNG trích xuất thuốc/chẩn đoán — muốn có thuốc/liều dùng thì dùng
    #   Text Analytics for HEALTH (begin_analyze_healthcare_entities, lab ADV-05).
    print("\n== 2) domain_filter ==")
    for domain_filter in (None, PiiEntityDomain.PROTECTED_HEALTH_INFORMATION):
        results = client.recognize_pii_entities(SAMPLE_DOCUMENTS, language="en", domain_filter=domain_filter)
        print_pii_results(f"domain_filter={domain_filter}", results)

    # ── 3) redaction policy (REST preview) ──────────────────────
    # policyKind:
    #   characterMask (MẶC ĐỊNH) : thay từng ký tự bằng redactionCharacter (mặc định '*'), GIỮ độ dài/offset.
    #   entityMask              : thay bằng nhãn loại '[PERSON_1]' -> người đọc vẫn hiểu ngữ cảnh (huấn luyện bot CSKH).
    #   noMask                  : không trả redactedText, chỉ trả danh sách entity (tự xử lý phía app).
    #   syntheticReplacement    : thay bằng giá trị GIẢ hợp lý ('Sam Johnson') -> dữ liệu test/demo tự nhiên.
    print("\n== 3) redactionPolicies (REST api-version 2025-11-15-preview) ==")
    for redaction_policy, scenario in [
        ({"policyKind": "characterMask"}, "Log hệ thống: giữ nguyên độ dài để không vỡ format"),
        ({"policyKind": "characterMask", "redactionCharacter": "#"}, "Đổi ký tự che theo quy định nội bộ"),
        ({"policyKind": "entityMask"}, "Transcript cho analyst: biết chỗ đó là TÊN hay SĐT"),
        ({"policyKind": "noMask"}, "Chỉ cần vị trí entity, app tự che/mã hoá"),
        ({"policyKind": "syntheticReplacement"}, "Tạo dữ liệu test giống thật mà không lộ PII"),
    ]:
        try:
            redacted_text = call_pii_rest_with_redaction_policy(
                config["LANGUAGE_ENDPOINT"], config["LANGUAGE_API_KEY"], redaction_policy,
            )
            print(f"  {json.dumps(redaction_policy)} | {scenario}\n     -> {redacted_text}")
        except urllib.error.HTTPError as error:
            print(f"  {json.dumps(redaction_policy)} -> HTTP {error.code}: {error.read()[:200]!r} "
                  "(region/resource có thể chưa bật preview)")


if __name__ == "__main__":
    # Bắt lỗi để khi học thấy thông báo thân thiện thay vì traceback dài.
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 07_vision_language_and_speech/advanced_labs/04_language_pii_categories_phi_domain_redaction_policy.py
# == 1) categories_filter ==
#
# -- categories_filter=None | Mặc định: che mọi PII phổ biến
#    redacted: ******* **********, SSN ***********, phone ************, email ****************, was prescribed 20mg Lipitor by Dr. ***** at **************** on **********.
#    entities: [('Patient', 'PersonType'), ('John Smith', 'Person'), ('859-98-0987', 'USSocialSecurityNumber'), ('425-555-0199', 'PhoneNumber'), ('john@contoso.com', 'Email'), ('Adams', 'Person'), ('Contoso Hospital', 'Organization'), ('2026-03-01', 'DateTime')]
#
# -- categories_filter=['PiiEntityCategory.PERSON'] | Ẩn danh tên khách hàng trước khi chia sẻ transcript, giữ số điện thoại cho CSKH
#    redacted: Patient **********, SSN 859-98-0987, phone 425-555-0199, email john@contoso.com, was prescribed 20mg Lipitor by Dr. ***** at Contoso Hospital on 2026-03-01.
#    entities: [('John Smith', 'Person'), ('Adams', 'Person')]
#
# -- categories_filter=['PiiEntityCategory.US_SOCIAL_SECURITY_NUMBER', 'PiiEntityCategory.CREDIT_CARD_NUMBER'] | PCI/tài chính: chỉ che SSN + số thẻ, giữ tên bác sĩ/bệnh viện
#    redacted: Patient John Smith, SSN ***********, phone 425-555-0199, email john@contoso.com, was prescribed 20mg Lipitor by Dr. Adams at Contoso Hospital on 2026-03-01.
#    entities: [('859-98-0987', 'USSocialSecurityNumber')]
#
# -- categories_filter=['PiiEntityCategory.ALL'] | Ẩn danh tối đa trước khi đưa vào data lake
#    redacted: ******* **********, SSN ***********, phone ************, email ****************, was prescribed 20mg Lipitor by Dr. ***** at **************** on **********.
#    entities: [('Patient', 'PersonType'), ('John Smith', 'Person'), ('859-98-0987', 'USSocialSecurityNumber'), ('425-555-0199', 'PhoneNumber'), ('john@contoso.com', 'Email'), ('Adams', 'Person'), ('Contoso Hospital', 'Organization'), ('2026-03-01', 'DateTime')]
#
# == 2) domain_filter ==
#
# -- domain_filter=None
#    redacted: ******* **********, SSN ***********, phone ************, email ****************, was prescribed 20mg Lipitor by Dr. ***** at **************** on **********.
#    entities: [('Patient', 'PersonType'), ('John Smith', 'Person'), ('859-98-0987', 'USSocialSecurityNumber'), ('425-555-0199', 'PhoneNumber'), ('john@contoso.com', 'Email'), ('Adams', 'Person'), ('Contoso Hospital', 'Organization'), ('2026-03-01', 'DateTime')]
#
# -- domain_filter=PiiEntityDomain.PROTECTED_HEALTH_INFORMATION
#    redacted: Patient **********, SSN ***********, phone ************, email ****************, was prescribed 20mg Lipitor by Dr. ***** at **************** on **********.
#    entities: [('John Smith', 'Person'), ('859-98-0987', 'USSocialSecurityNumber'), ('425-555-0199', 'PhoneNumber'), ('john@contoso.com', 'Email'), ('Adams', 'Person'), ('Contoso Hospital', 'Organization'), ('2026-03-01', 'DateTime')]
#
# == 3) redactionPolicies (REST api-version 2025-11-15-preview) ==
#   {"policyKind": "characterMask"} | Log hệ thống: giữ nguyên độ dài để không vỡ format
#      -> ******* **********, SSN ***********, phone ************, email ****************, was prescribed 20mg Lipitor by Dr. ***** at **************** on **********.
#   {"policyKind": "characterMask", "redactionCharacter": "#"} | Đổi ký tự che theo quy định nội bộ
#      -> ####### ##########, SSN ###########, phone ############, email ################, was prescribed 20mg Lipitor by Dr. ##### at ################ on ##########.
#   {"policyKind": "entityMask"} | Transcript cho analyst: biết chỗ đó là TÊN hay SĐT
#      -> [PERSONTYPE_1] [PERSON_1], SSN [USSOCIALSECURITYNUMBER_1], phone [PHONENUMBER_1], email [EMAIL_1], was prescribed 20mg Lipitor by Dr. [PERSON_2] at [ORGANIZATION_1] on [DATETIME_1].
#   {"policyKind": "noMask"} | Chỉ cần vị trí entity, app tự che/mã hoá
#      -> (NoMask: không trả redactedText, chỉ trả entities)
#   {"policyKind": "syntheticReplacement"} | Tạo dữ liệu test giống thật mà không lộ PII
#      -> Client Sam Johnson, SSN 219-09-9999, phone 312-555-0147, email sam@example.com, was prescribed 20mg Lipitor by Dr. Baker at Fabrikam Clinic on 2025-07-14.
#
# ── Đọc output ──
# - categories_filter: chỉ che loại bạn chọn, phần còn lại để nguyên. Danh sách in tên enum; SDK gửi đi giá trị ngắn như 'Person'.
# - phi: trong ví dụ, 'Patient' (PersonType) không bị che; thuốc 'Lipitor 20mg' cũng không bị coi là PII. Tập loại thật tùy model.
# - characterMask giữ nguyên độ dài câu. entityMask và syntheticReplacement đổi độ dài, nên offset cũ không dùng trên câu mới được.
# - syntheticReplacement chọn giá trị giả ngẫu nhiên, mỗi lần chạy có thể khác.
