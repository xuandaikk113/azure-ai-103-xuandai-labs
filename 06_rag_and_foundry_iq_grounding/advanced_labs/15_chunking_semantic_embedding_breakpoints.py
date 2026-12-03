"""
====================================================================
LAB 06/ADV-15 · CHUNKING (d) Semantic chunking: cắt tại nơi Ý NGHĨA đổi chủ đề
               (câu -> embedding -> cosine giữa 2 câu kề nhau -> cắt khi độ tương đồng tụt)
--------------------------------------------------------------------
Dịch vụ      : Azure OpenAI (embedding) — chạy thuật toán CỤC BỘ; không tạo tài nguyên Search
Biến .env    : AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, AZURE_OPENAI_EMBEDDING_DEPLOYMENT
SDK tiền nhiệm: openai<1.0 (openai.Embedding.create) -> openai>=1.x client OpenAI trỏ endpoint /openai/v1/
               (azure-ai-inference đã DEPRECATED, retire 2026-08-26).
Chạy         : uv run 06_rag_and_foundry_iq_grounding/advanced_labs/15_chunking_semantic_embedding_breakpoints.py
Tình huống   : Bản ghi cuộc họp / bài blog KHÔNG có heading, chuyển chủ đề liên tục. Fixed-size cắt giữa ý;
               Layout skill không có heading để bám -> cần cắt theo ngữ nghĩa.
Trong Azure AI Search có 2 đường production:
   1) NATIVE (GA từ REST 2026-10-01, có sẵn trong SDK 12.1.0): ContentUnderstandingSkill với
      chunking_properties=ContentUnderstandingSkillChunkingProperties(method="semantic", unit="tokens",
      maximum_length=100..8000, overlap_length=0). 'semantic' ở đây = theo layout/đoạn/heading + giới hạn token
      (KHÔNG phải semantic ranker). Cặp hợp lệ: fixedSize+characters | semantic+tokens. Tính phí Content Understanding.
      -> lab in ra JSON cấu hình skill này (offline) ở cuối.
   2) TỰ VIẾT thuật toán embedding-breakpoint như lab này rồi đóng gói thành CUSTOM SKILL
      (WebApiSkill trỏ tới Azure Function) trong skillset; output chunks -> index projection.
Ưu điểm      : Chunk mạch lạc theo chủ đề -> retrieval chính xác, ít nhiễu.
Nhược điểm   : Tốn embedding cho TỪNG câu (chi phí ingest cao), kích thước chunk không đều (cần trần độ dài).
====================================================================
"""

# ── stdlib ──────────────────────────────────────────────────────
import json                     # in cấu hình skill dạng JSON
import os                       # đọc biến môi trường
import re                       # tách câu đơn giản
import sys                      # thoát khi lỗi cấu hình

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# ── thư viện tính toán ──────────────────────────────────────────
# numpy: tính cosine similarity giữa các vector embedding.
import numpy

# ── nạp .env ────────────────────────────────────────────────────
# python-dotenv: nạp .env vào os.environ (tiện cho local dev).
from dotenv import load_dotenv

# ── SDK ─────────────────────────────────────────────────────────
# openai: client OpenAI trỏ endpoint Azure OpenAI /openai/v1/ (khuyến nghị 2026, không cần api_version).
from openai import OpenAI
# Model cấu hình Content Understanding skill (azure-search-documents 12.1.0) — chỉ để in JSON.
from azure.search.documents.indexes.models import (
    ContentUnderstandingSkill, ContentUnderstandingSkillChunkingProperties,
    ContentUnderstandingSkillChunkingMethod, ContentUnderstandingSkillChunkingUnit,
    InputFieldMappingEntry, OutputFieldMappingEntry,
)

MEETING_TRANSCRIPT = (
    "The Q3 laptop sales grew 18 percent compared to last year. Gaming laptops drove most of the growth. "
    "Business ultrabooks were flat because corporate budgets were frozen. "
    "Next, the warehouse team reported a problem. The Hanoi warehouse ran out of shelf space in August. "
    "We will rent a second warehouse near Noi Bai airport from October. "
    "Finally, HR announced the new leave policy. Employees now get 15 days of annual leave. "
    "Unused leave expires at the end of March and cannot be cashed out."
)
MAXIMUM_CHUNK_CHARACTERS = 600   # trần an toàn: chủ đề quá dài vẫn bị cắt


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


def split_sentences(text: str) -> list:
    """Tách câu theo dấu . ? ! + khoảng trắng.
    ponytail: regex đơn giản, hỏng với 'Mr.' / '3.5'; production dùng SplitSkill mode=sentences hoặc thư viện NLP."""
    return [sentence.strip() for sentence in re.split(r"(?<=[.!?])\s+", text) if sentence.strip()]


def adjacent_similarities(embeddings: numpy.ndarray) -> numpy.ndarray:
    """Cosine similarity giữa câu i và câu i+1."""
    normalized = embeddings / numpy.linalg.norm(embeddings, axis=1, keepdims=True)
    return numpy.sum(normalized[:-1] * normalized[1:], axis=1)


def semantic_chunks(sentences: list, similarities: numpy.ndarray, percentile: float) -> list:
    """Cắt ở những chỗ similarity < ngưỡng percentile (percentile cao -> cắt nhiều hơn -> chunk nhỏ hơn).
    Dùng percentile thay vì ngưỡng tuyệt đối vì mỗi model embedding có thang similarity khác nhau."""
    threshold = numpy.percentile(similarities, percentile)
    chunks, current = [], [sentences[0]]
    for sentence, similarity in zip(sentences[1:], similarities):
        too_long = len(" ".join(current + [sentence])) > MAXIMUM_CHUNK_CHARACTERS
        if similarity < threshold or too_long:
            chunks.append(" ".join(current))
            current = []
        current.append(sentence)
    chunks.append(" ".join(current))
    return chunks


def main() -> None:
    config = require_env("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_EMBEDDING_DEPLOYMENT")
    openai_client = OpenAI(
        base_url=config["AZURE_OPENAI_ENDPOINT"].rstrip("/") + "/openai/v1/",
        api_key=config["AZURE_OPENAI_API_KEY"],
    )
    # Keyless thay thế: api_key=get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")

    # 1) Tách câu + embed TẤT CẢ câu trong 1 lần gọi (batch giảm số request).
    sentences = split_sentences(MEETING_TRANSCRIPT)
    response = openai_client.embeddings.create(
        model=config["AZURE_OPENAI_EMBEDDING_DEPLOYMENT"], input=sentences)
    embeddings = numpy.array([item.embedding for item in response.data])

    # 2) Độ tương đồng giữa các câu kề nhau — chỗ tụt sâu = ranh giới chủ đề.
    similarities = adjacent_similarities(embeddings)
    print("Cosine giữa câu i và i+1:")
    for index, similarity in enumerate(similarities):
        print(f"  [{index}->{index + 1}] {similarity:.3f}  | {sentences[index + 1][:60]}")

    # 3) So sánh nhiều mức percentile.
    for percentile in (10, 25, 50):
        chunks = semantic_chunks(sentences, similarities, percentile)
        print(f"\n══ percentile={percentile} -> {len(chunks)} chunk")
        for chunk in chunks:
            print(f"   • ({len(chunk)} ký tự) {chunk[:110]}")

    # 4) Phương án NATIVE trong Search: Content Understanding skill, semantic chunking (in JSON, không gọi Azure).
    native_skill = ContentUnderstandingSkill(
        context="/document",
        extraction_options=["locationMetadata"],
        chunking_properties=ContentUnderstandingSkillChunkingProperties(
            method=ContentUnderstandingSkillChunkingMethod.SEMANTIC,   # FIXED_SIZE (mặc định) | SEMANTIC
            unit=ContentUnderstandingSkillChunkingUnit.TOKENS,         # semantic đi với tokens; fixedSize đi với characters
            maximum_length=500,
        ),
        inputs=[InputFieldMappingEntry(name="file_data", source="/document/file_data")],
        outputs=[OutputFieldMappingEntry(name="text_sections", target_name="text_sections")],
    )
    print("\n══ Native: ContentUnderstandingSkill semantic chunking (cần allow_skillset_to_read_file_data=True"
          " + Foundry resource gắn vào skillset):")
    print(json.dumps(native_skill.as_dict(), indent=2))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        sys.exit(f"[LỖI] {type(exc).__name__}: {exc}")

# ── OUTPUT MẪU (minh họa — chưa chạy thật trên Azure; giá trị/câu chữ sẽ khác) ──
# $ uv run 06_rag_and_foundry_iq_grounding/advanced_labs/15_chunking_semantic_embedding_breakpoints.py
# Cosine giữa câu i và i+1:
#   [0->1] 0.512  | Gaming laptops drove most of the growth.
#   [1->2] 0.447  | Business ultrabooks were flat because corporate budgets were
#   [2->3] 0.183  | Next, the warehouse team reported a problem.
#   [3->4] 0.391  | The Hanoi warehouse ran out of shelf space in August.
#   [4->5] 0.468  | We will rent a second warehouse near Noi Bai airport from Oc
#   [5->6] 0.162  | Finally, HR announced the new leave policy.
#   [6->7] 0.534  | Employees now get 15 days of annual leave.
#   [7->8] 0.421  | Unused leave expires at the end of March and cannot be cashe
#
# ══ percentile=10 -> 2 chunk
#    • (334 ký tự) The Q3 laptop sales grew 18 percent compared to last year. Gaming laptops drove most of the growth. Business u
#    • (153 ký tự) Finally, HR announced the new leave policy. Employees now get 15 days of annual leave. Unused leave expires at
#
# ══ percentile=25 -> 3 chunk
#    • (168 ký tự) The Q3 laptop sales grew 18 percent compared to last year. Gaming laptops drove most of the growth. Business u
#    • (165 ký tự) Next, the warehouse team reported a problem. The Hanoi warehouse ran out of shelf space in August. We will ren
#    • (153 ký tự) Finally, HR announced the new leave policy. Employees now get 15 days of annual leave. Unused leave expires at
#
# ══ percentile=50 -> 5 chunk
#    • (168 ký tự) The Q3 laptop sales grew 18 percent compared to last year. Gaming laptops drove most of the growth. Business u
#    • (44 ký tự) Next, the warehouse team reported a problem.
#    • (120 ký tự) The Hanoi warehouse ran out of shelf space in August. We will rent a second warehouse near Noi Bai airport fro
#    • (86 ký tự) Finally, HR announced the new leave policy. Employees now get 15 days of annual leave.
#    • (66 ký tự) Unused leave expires at the end of March and cannot be cashed out.
#
# ══ Native: ContentUnderstandingSkill semantic chunking (cần allow_skillset_to_read_file_data=True + Foundry resource gắn vào skillset):
# {
#   "context": "/document",
#   "extractionOptions": [
#     "locationMetadata"
#   ],
#   "chunkingProperties": {
#     "method": "semantic",
#     "unit": "tokens",
#     "maximumLength": 500
#   },
#   "inputs": [
#     {
#       "name": "file_data",
#       "source": "/document/file_data"
#     }
#   ],
#   "outputs": [
#     {
#       "name": "text_sections",
#       "targetName": "text_sections"
#     }
#   ],
#   "@odata.type": "#Microsoft.Skills.Util.ContentUnderstandingSkill"
# }
#
# ── Đọc output ──
# - Cosine thấp nhất ở [5->6] và [2->3]: đúng chỗ đổi chủ đề (laptop -> kho -> nghỉ phép). Số cosine là minh họa.
# - percentile cao hơn cắt nhiều hơn: 10 ra 2 chunk, 25 ra 3 (khớp 3 chủ đề), 50 ra 5 (vụn). Chữ in ra bị cắt ở 110 ký tự.
# - Phần JSON Native ở cuối là output thật (offline): method=semantic phải đi với unit=tokens.
