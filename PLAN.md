# PLAN.md — Bản đồ lab theo chương

> 128 file lab: 81 lab chính (`NN_*/*.py`) + 47 lab nâng cao (`06/07/08 advanced_labs/`).
> Mỗi file lab là **standalone** (chạy riêng: `uv run <đường_dẫn_file>.py`, không import file khác).
> Chi tiết SDK, biến `.env`, các bước chạy nằm trong **header docstring** của chính file đó.
> Kiến thức ôn nằm trong `_REVIEW.md` của từng chương. Luật viết code xem `AGENTS.md`.

**Khung chuẩn mọi file:**

1. Header docstring: mục tiêu, dịch vụ, biến `.env`, SDK tiền nhiệm.
2. `import` có comment (stdlib → dotenv → azure-identity → SDK dịch vụ).
3. `load_dotenv()` + kiểm tra thiếu biến.
4. Tạo client (ưu tiên `DefaultAzureCredential`, có nêu cách API key).
5. Logic chính của lab.
6. In kết quả + `try/except` + dọn tài nguyên test.
7. `main()` + `if __name__ == "__main__": main()`.

---

## 00 · azure_foundations

> Học trước. Kiến thức không cần code ở `azure_foundations.html` (có diagram). CI/CD mẫu ở `.github/workflows/deploy-foundry.yml`.

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_provision_storage_blob.py` | Tạo storage account + blob container bằng code. | Blob là nơi nạp/xuất dữ liệu; truy cập keyless cần role *Storage Blob Data Contributor*. |
| `02_grant_rbac_role_assignment.py` | Gán RBAC (Role-Based Access Control) role cho user hoặc managed identity. | RBAC = principal + role + scope; quyền thừa kế xuống dưới. |
| `03_rbac_scopes_and_builtin_roles.py` | Gán role ở các scope khác nhau + bảng built-in role AI hay dùng. | Chọn scope thấp nhất đủ dùng; Foundry dùng *Foundry User*, đừng dùng *Azure AI Developer*. |
| `04_rbac_managed_identity_keyless.py` | Gán role cho MI (Managed Identity) để gọi service keyless. | MI là `ServicePrincipal`; thiếu role data-plane → 401/403. |
| `05_rbac_custom_role_definition.py` | Tạo custom role khi built-in không vừa. | `actions` = control plane, `dataActions` = data plane. |
| `06_rbac_list_check_remove.py` | Liệt kê, kiểm tra và xoá 1 role assignment. | Xoá assignment cần `name` (GUID). |

## 01 · foundry_setup_and_deployments

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_auth_api_key_vs_default_credential.py` | So sánh API key với keyless `DefaultAzureCredential`. | Keyless (Entra ID) là best practice; scope `https://cognitiveservices.azure.com/.default`. |
| `02_deploy_openai_model_standard_and_ptu.py` | Tạo deployment Standard / GlobalStandard / PTU (Provisioned Throughput Unit) và xem quota. | PTU trả theo dung lượng cố định; Standard trả theo token; quota tính theo region. |
| `03_deploy_non_openai_model_serverless_maas.py` | Gọi model non-OpenAI (Llama, Mistral…) qua Serverless API (MaaS). | Dùng OpenAI SDK endpoint `/openai/v1/`; `azure-ai-inference` đã retire. |
| `04_inspect_foundry_project_and_connections.py` | Liệt kê connections và deployments của Foundry project. | `AIProjectClient` chỉ hỗ trợ Entra ID auth. |
| `05_content_safety_and_model_evaluation.py` | Kiểm duyệt nội dung + chạy evaluator. | 4 harm category; severity 0/2/4/6. |
| `06_finetune_model_customization.py` | Fine-tune model rồi deploy model đã tune. | Dữ liệu train là JSONL; model tune có phí hosting riêng. |
| `07_auth_service_principal_client_secret.py` | App ngoài Azure xác thực bằng service principal + client secret. | SP giữ secret và chạy mọi nơi; MI không có secret, chỉ chạy trên Azure. |

## 02 · genai_chat_alternatives

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_chat_azure_openai_sdk_completions.py` | Chat Completions qua `AzureOpenAI`. | `model` = tên **deployment**, không phải tên model. |
| `02_chat_openai_sdk_responses_api.py` | Gọi model qua Responses API. | Responses là nền cho agent và `previous_response_id`. |
| `03_chat_foundry_models_openai_v1.py` | Chat + embeddings với Foundry Models qua OpenAI SDK `/v1`. | Một endpoint `/v1` phục vụ cả chat lẫn embeddings. |
| `04_chat_streaming_and_structured_json_schema.py` | Stream token + ép output theo JSON Schema. | Structured output cần `strict: true` + `additionalProperties: false`. |
| `05_chat_multimodal_vision_and_audio_input.py` | Gửi ảnh / audio kèm text cho model. | Ảnh gửi dạng content part (base64); cẩn thận prompt injection trong ảnh. |
| `06_prompt_engineering_system_and_grounding.py` | System message, few-shot, grounding, temperature/top_p. | Grounding giảm bịa; temperature thấp → ổn định hơn. |

## 03 · build_and_deploy_agents

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_agent_foundry_service_prompt_agent.py` | Tạo Prompt Agent trên Foundry Agent Service. | Tạo bằng `agents.create_version(...)`; gọi qua Responses. |
| `02_agent_with_function_calling_tools.py` | Gắn Python function làm tool + vòng lặp gọi hàm. | Model chỉ yêu cầu gọi; code của bạn chạy hàm và trả `tool_output`. |
| `03_agent_with_code_interpreter_and_file_search.py` | Built-in tool Code Interpreter + File Search. | File Search cần vector store. |
| `04_agent_with_mcp_and_a2a_tools.py` | Nối agent tới MCP (Model Context Protocol) server và A2A (Agent-to-Agent). | MCP = chuẩn mở nối tool/data; A2A = agent nói chuyện với agent. |
| `05_agent_framework_local_and_foundry_client.py` | Dựng agent bằng Microsoft Agent Framework với `FoundryChatClient`. | Agent Framework = Semantic Kernel + AutoGen; nhiều provider chung 1 API. |
| `06_deploy_hosted_agent_responses_host_server.py` | Host agent thành HTTP endpoint `/responses` để deploy Hosted Agent. | Hosted agent nói "ngôn ngữ" Responses. |
| `07_agent_bing_grounding_tool.py` | Agent tra web qua Grounding with Bing. | Bing = tri thức web mới; khác RAG nội bộ (AI Search). |
| `08_agent_openapi_spec_tool.py` | Gắn REST API ngoài qua OpenAPI spec tool. | Không cần viết wrapper; auth khai trong spec. |
| `09_agent_azure_functions_tool.py` | Agent gọi Azure Functions tool. | Chạy serverless, bất đồng bộ qua storage queue. |
| `10_agent_web_iq_tool.py` | Agent tra web qua Web IQ (preview). | `require_approval` mặc định là `always`. |
| `11_web_iq_sdk_direct_grounding.py` | Gọi thẳng Web IQ rồi đưa kết quả cho model. | Chưa biết URL → `web`; đã biết URL → `browse`. |
| `12_a2a_remote_agent_server.py` | Đưa agent ra ngoài thành A2A server. | Agent Card ở `/.well-known/agent-card.json`. |
| `13_a2a_connect_to_remote_agents.py` | Kết nối remote agent; routing agent tự chọn agent để gọi. | Đọc card → kết nối → giao việc (`as_tool()`). |
| `14_a2a_foundry_agent_tool.py` | Foundry agent gọi remote agent qua `A2ATool`. | Xác thực nằm ở project connection, không nằm trong code. |
| `15_publish_agent_to_teams_direct.py` | Publish agent thẳng lên Teams / Microsoft 365 Copilot. | `Shared` không cần duyệt; `Tenant` cần admin duyệt. |
| `16_publish_agent_to_teams_package.py` | Tải gói ZIP agent để tự upload lên Teams. | Sửa tên/icon thì dùng ZIP; không sửa các id trong manifest. |
| `17_agent_endpoint_version_pin_and_rollback.py` | Ghim và lùi version trên agent endpoint. | Không ghim → luôn dùng version mới nhất. |
| `18_publish_agent_as_a2a_endpoint.py` | Mở agent cho agent khác gọi qua A2A. | Teams → Activity; agent khác → A2A; app tự viết → Responses. |

## 04 · agent_conversation_management

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_conv_stateless_manual_message_history.py` | Client tự giữ mảng `messages`, tự cắt khi dài. | Stateless tốn token khi hội thoại dài. |
| `02_conv_server_managed_threads_and_runs.py` | Server giữ lịch sử qua Conversations + Runs. | Vòng đời run: queued → in_progress → completed. |
| `03_conv_responses_api_previous_response_id.py` | Nối hội thoại bằng `previous_response_id`. | Không phải gửi lại toàn bộ lịch sử. |
| `04_conv_agent_framework_thread_persistence.py` | Lưu / khôi phục hội thoại bằng `AgentSession` + `FileHistoryProvider`. | Dùng cơ chế framework, không tự nhồi lịch sử vào prompt. |
| `05_conv_memory_store_and_context_compaction.py` | Bộ nhớ dài hạn (`FileMemoryProvider`) + nén ngữ cảnh. | Memory = fact bền; compaction (`ContextWindowCompactionStrategy`) giảm token. |

## 05 · multi_agent_orchestration_patterns

> Dùng Microsoft Agent Framework. Builder dựng sẵn nằm ở gói `agent-framework-orchestrations`.

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_orch_sequential_pipeline_workflow.py` | Pipeline tuần tự Researcher → Writer → Reviewer. | Output bước trước là input bước sau. |
| `02_orch_concurrent_fan_out_fan_in.py` | Chạy song song nhiều agent rồi gộp kết quả. | Giảm latency; cần bước tổng hợp (fan-in). |
| `03_orch_handoff_routing_agents.py` | Triage agent chuyển giao cho agent chuyên gia. | Handoff = định tuyến động theo ngữ cảnh. |
| `04_orch_supervisor_as_tool_pattern.py` | Supervisor gọi agent con như tool qua `.as_tool()`. | Agent-as-tool = kiểm soát tập trung. |
| `04b_orch_magentic_builder.py` | `MagenticBuilder`: manager agent lập kế hoạch, điều phối nhiều vòng. | Magentic = có manager lập kế hoạch cho bài toán mở. |
| `05_orch_group_chat_reflection_loop.py` | Vòng phản biện Generator ↔ Critic. | Reflection cần điều kiện dừng. |
| `06_orch_workflow_builder_graph.py` | Tự vẽ graph bằng `WorkflowBuilder` (edge, vòng lặp, điều kiện). | Dùng khi builder dựng sẵn không vừa; `max_iterations` chặn lặp vô hạn. |

## 06 · rag_and_foundry_iq_grounding

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_rag_ai_search_vector_and_hybrid_query.py` | Truy vấn Azure AI Search: vector + keyword = hybrid. | Hybrid cần field vector trong index. |
| `01b_rag_create_index_and_embed_local_files.py` | Tạo index vector, embed file local, PUSH lên index. | Push = app tự embed + tự đẩy; số chiều vector phải khớp model embedding. |
| `02_rag_ai_search_semantic_ranker.py` | Bật Semantic Ranker để rerank + lấy captions/answers. | Semantic ranker là L2 rerank; cần semantic config trên index. |
| `03_rag_indexer_skillset_enrichment_ocr.py` | PULL: data source → indexer → skillset (OCR → Merge → Split) → index. | OCR cần `image_action`; chunk riêng lẻ dùng index projections. |
| `03b_rag_indexer_content_understanding_skill.py` | PULL với 1 `ContentUnderstandingSkill` (OCR + layout + chunk) + knowledge store. | Input là file gốc → bật `allow_skillset_to_read_file_data`; tính phí từ doc đầu. |
| `04_rag_foundry_iq_agentic_retrieval.py` | Foundry IQ knowledge base cho agentic retrieval. | Chạy trên AI Search; reasoning effort `minimal` = không gọi LLM. |
| `05_rag_connect_retrieval_to_agent_workflow.py` | Gắn Azure AI Search tool / Foundry IQ vào agent. | Agent tự retrieve rồi trả lời có citation. |
| `06_agent_work_iq_tool.py` | Agent hỏi mail, lịch, Teams, file qua Work IQ. | Luôn chạy thay mặt người dùng (delegated), không có app-only. |
| `07_agent_work_iq_mcp_tool.py` | Work IQ qua MCP, chỉ mở tool `ask`. | `ask` trả câu trả lời; `retrieve` trả đoạn nguồn. |
| `08_work_iq_a2a_direct_call.py` | Gọi thẳng Work IQ bằng A2A, không cần Foundry agent. | Header `A2A-Version: 1.0`; token của `az login` không dùng được. |
| `09_agent_fabric_iq_tool.py` | Agent hỏi dữ liệu kinh doanh qua Fabric IQ. | `require_approval` mặc định là `always`. |

## 07 · vision_language_and_speech

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_vision_image_analysis_captions_tags_ocr.py` | Phân tích ảnh: caption, dense captions, tags, READ (OCR). | Image Analysis 4.0: 1 call nhiều feature. |
| `02_vision_object_detection_and_smart_crops.py` | Objects, people, smart crops. | Smart crop trả vùng quan tâm theo tỉ lệ khung. |
| `03_language_ner_pii_redaction_sentiment.py` | NER, PII + che, sentiment + opinion mining. | PII trả `redacted_text` đã che. |
| `03b_language_pii_pseudonymize_restore_multi_doc.py` | Thay PII bằng placeholder → gửi LLM → khôi phục cho UI. | `redacted_text` che một chiều; muốn đảo ngược phải tự thay theo offset + giữ map. |
| `04_language_clu_intent_and_summarization.py` | CLU (Conversational Language Understanding) + summarization. | CLU thay LUIS; có extractive và abstractive. |
| `05_translator_text_and_document_translation.py` | Dịch text + dịch tài liệu hàng loạt. | Document translation là async, cần blob + SAS. |
| `06_speech_stt_tts_and_ssml_synthesis.py` | STT, TTS, chỉnh giọng bằng SSML. | SSML điều khiển rate/pitch/break/voice. |
| `07_speech_voice_live_realtime_agent_modality.py` | Voice Live: nói chuyện realtime (speech-to-speech). | Gộp STT + LLM + TTS; SDK chỉ có async. |
| `08_vision_image_generation_and_editing.py` | Tạo ảnh từ text + sửa ảnh bằng mask. | Tạo ảnh khác phân tích ảnh (lab 01). |
| `09_vision_video_generation_and_editing.py` | Tạo video từ text / ảnh tham chiếu. | Video generation là job async (poll). |

## 08 · information_extraction

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_doc_intelligence_layout_and_tables.py` | Trích layout, bảng, toạ độ bằng `prebuilt-layout`. | Document Intelligence = tên mới của Form Recognizer. |
| `02_doc_intelligence_prebuilt_invoice_and_id.py` | Trích field từ `prebuilt-invoice` và `prebuilt-idDocument`. | Field trả kèm confidence; chọn đúng model id. |
| `03_content_understanding_prebuilt_document_analyzer.py` | CU (Content Understanding) prebuilt analyzer cho tài liệu. | CU dựa trên analyzer + schema. |
| `04_content_understanding_audio_video_multimodal.py` | CU cho audio/video: transcript, speaker, segment, tóm tắt. | CU đa phương thức; DI chỉ cho tài liệu. |
| `05_content_understanding_custom_schema_analyzer.py` | Tạo custom analyzer với schema riêng. | 3 method: extract / generate / classify. |

## 09 · observability_and_tracing

| File | Mục tiêu | Thi nhớ |
|---|---|---|
| `01_agent_tracing_opentelemetry.py` | Trace agent trên máy, project **chưa** connect App Insights. | Cần code và connection string. |
| `02_agent_monitoring_and_online_evaluation.py` | Tự chấm agent đang chạy; xem dashboard trên portal. | Continuous = `RESPONSE_COMPLETED`; scheduled = `TIMER_TRIGGER`. |
| `03_tracing_connected_project_server_agent.py` | Trace prompt agent trên Foundry, project **đã** connect. | Không cần code trace. |
| `04_tracing_connected_project_local_agent.py` | Trace agent trên máy, project **đã** connect. | Vẫn cần code, không cần dán connection string. |
| `05_tracing_client_side_app_code.py` | Trace thêm phần chạy trong app (preview). | Client-side khác server-side. |
| `06_offline_evaluation_local.py` | Chấm câu trả lời có sẵn. | Relevance = đúng câu hỏi; groundedness = đúng tài liệu. |

---

## Advanced labs (06 / 07 / 08)

Mỗi file chạy lần lượt các giá trị của **một nhóm option SDK**. Vài file `combo_` kết hợp nhiều option.

### `06_rag_and_foundry_iq_grounding/advanced_labs/`

| File | Nhóm option |
|---|---|
| `01_query_type_simple_full_semantic.py` | `query_type`: simple / full / semantic. |
| `02_search_mode_any_all_simple_syntax.py` | `search_mode` any / all + cú pháp simple + `search_fields`. |
| `03_full_lucene_fuzzy_proximity_boost_regex_highlight.py` | Combo Lucene: fielded, fuzzy, proximity, boost, regex, wildcard. |
| `04_filter_facets_orderby_select_paging.py` | OData filter, facets, order_by, select, top/skip, total count. |
| `05_semantic_ranker_captions_answers_options.py` | Semantic ranker: caption, answer, semantic_query, error mode. |
| `06_vector_query_knn_exhaustive_weight_filter_mode.py` | Vector query: k, fields, exhaustive, weight, oversampling, filter mode. |
| `07_hybrid_vector_semantic_filter_combo.py` | Combo keyword vs vector vs hybrid (RRF) + semantic rerank. |
| `08_scoring_profiles_functions_statistics.py` | Scoring profile: text weights + magnitude / freshness / distance / tag. |
| `09_analyzers_normalizers_synonyms.py` | Analyzer (built-in / ngôn ngữ / custom), normalizer, synonym map. |
| `10_indexer_datasource_skillset_options_offline.py` | Tuỳ chọn indexer / data source / skillset (offline). |
| `11_foundry_iq_retrieval_effort_output_mode_source_params.py` | Foundry IQ: reasoning effort × output mode × messages/intents. |
| `12_chunking_fixed_size_characters_split_skill.py` | Chunking theo ký tự: SplitSkill pages vs sentences. |
| `13_chunking_fixed_size_tokens_preview_rest.py` | Chunking theo token: SplitSkill `unit=azureOpenAITokens`. |
| `14_chunking_structure_aware_document_layout_skill.py` | Chunking theo cấu trúc: DocumentIntelligenceLayoutSkill. |
| `15_chunking_semantic_embedding_breakpoints.py` | Semantic chunking: cắt nơi ý nghĩa đổi chủ đề. |
| `16_chunking_recursive_character_local.py` | Recursive character splitting + sliding window (cục bộ). |
| `17_chunking_parent_child_small_to_big_projection_modes.py` | Parent-child (small-to-big) + IndexProjectionMode. |

### `07_vision_language_and_speech/advanced_labs/`

| File | Nhóm option |
|---|---|
| `01_vision_visual_features_language_gender_model_version.py` | Cả 7 VisualFeatures + language, gender-neutral caption, model version. |
| `02_vision_smart_crops_aspect_ratios_and_image_input.py` | Smart crops: không / 1 / nhiều / ngoài dải tỉ lệ + cách gửi ảnh. |
| `03_language_common_options_hints_stats_string_index.py` | Tham số chung Text Analytics: language / country hint, show_stats, model_version, string_index_type. |
| `04_language_pii_categories_phi_domain_redaction_policy.py` | PII: categories_filter, domain `phi`, redaction policy. |
| `05_language_sentiment_opinion_mining_and_healthcare.py` | Sentiment có/không opinion mining + healthcare. |
| `06_language_summarization_extractive_vs_abstractive_options.py` | Summarization extractive vs abstractive và các tham số. |
| `07_combo_language_analyze_actions_pii_sentiment_key_phrases.py` | Combo `begin_analyze_actions`: nhiều action trên 1 batch. |
| `08_language_clu_request_parameters.py` | Mọi tham số request `analyze_conversation` của CLU. |
| `09_translator_sdk_targets_profanity_script_tone.py` | Translator SDK 2.0: target, profanity, script, tone. |
| `10_combo_translator_v3_html_profanity_alignment_dictionary.py` | Combo Translator REST v3: html, profanity, alignment, dictionary. |
| `11_translator_document_batch_glossary_vs_single_document.py` | Document Translation: batch + glossary vs single document. |
| `12_combo_speech_stt_auto_language_detailed_profanity_timestamps.py` | Combo STT: auto language detect, detailed output, profanity, timestamps. |
| `13_speech_noisy_environment_base_vs_custom_model_vs_phrase_list.py` | Môi trường ồn: base model vs phrase list vs custom model. |
| `14_speech_conversation_transcription_diarization.py` | Conversation transcription (diarization) vs SpeechRecognizer. |
| `15_speech_tts_output_formats_voices_ssml_elements.py` | TTS: output format theo kênh, voice, phần tử SSML. |
| `16_voice_live_session_turn_detection_noise_echo_voice.py` | Voice Live `session.update`: turn detection, noise, echo, voice. |
| `17_generation_image_and_video_options.py` | Tham số sinh ảnh và video. |

### `08_information_extraction/advanced_labs/`

| File | Nhóm option |
|---|---|
| `01_di_model_id_read_layout_prebuilt.py` | DI (Document Intelligence) `model_id`: read vs layout vs prebuilt-*. |
| `02_di_analysis_features_add_ons.py` | DI `features` (add-on capabilities). |
| `03_di_input_pages_locale_index_format.py` | DI input, pages, locale, string_index_type, output_content_format. |
| `04_di_output_pdf_figures_result_lifecycle.py` | DI `output` pdf / figures + vòng đời `result_id`. |
| `05_di_custom_model_template_vs_neural.py` | DI custom model: `build_mode` template vs neural. |
| `06_di_custom_classifier_split_modes.py` | DI custom classifier + `split` auto / none / perPage. |
| `07_di_compose_and_copy_models.py` | DI composed model + copy model. |
| `08_cu_analyze_inputs_location_deployments.py` | CU: cách gửi input, processing_location, model_deployments. |
| `09_cu_document_analyzer_config_options.py` | CU: config analyzer tài liệu. |
| `10_cu_field_schema_types_methods.py` | CU field schema: 9 type, 3 method, enum, `$ref`, grounding. |
| `11_cu_audio_video_locales_segments.py` | CU audio/video: locales, returnDetails, segment, face blurring. |
| `12_combo_di_layout_markdown_rag_chunks.py` | Combo DI cho RAG: layout + markdown + ocrHighResolution + keyValuePairs. |
| `13_combo_cu_classify_route_to_prebuilt.py` | Combo CU: phân loại rồi route sang prebuilt analyzer. |

## Tài liệu ôn nhanh mỗi chương

Mỗi chương `NN_*/` có một file `_REVIEW.md` — chỗ ôn duy nhất của chương (tóm tắt, cú pháp, dễ nhầm, bẫy đề thi).
