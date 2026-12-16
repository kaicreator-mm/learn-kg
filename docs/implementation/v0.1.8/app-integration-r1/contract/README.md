# AP01 consumer contract R2

A02/A03 only. `consumer_contract.py` defines strict bounded public request DTOs and pure correlation checks; `version_selector.py` selects the actual frozen EV05 state. No copied grader or application learner DB. AP02 must own server state, reserve before enqueue, one outstanding operation, deduplicate, issue server IDs, use a monotonic clock and actual prior facade. A syntactically valid caller DTO is never authority to present, grade or credit. Actual SDK runtime, concurrency/timeout/transport/stop/switch not certified by these tests.

## Public request contract
All requests use {op,request_id,...} (32KiB max UTF-8 JSON). No duplicate JSON keys, non-integer numeric values or unpaired surrogate. Operations and extra fields:
| op | fields |
|---|---|
| QUERY | query (optional level, construct, exact typed ref, record_id) |
| OPEN | view: ADOPTED or ROLLBACK |
| PRESENT | session, route |
| OBSERVE | session, presentation, response (slot-id -> string) |
| ACK / REFUSE | session, ticket |
| POLL | session, target_request_id |
| STOP / CLOSE | session |
| SWITCH | session, view |

Typed ref = {package_id,version,owner,kind,stable_id}; session = {session_id,generation,version_binding}; version_binding = {version:"0.1.8",predecessor,view,candidate_sha256,state_sha256}. The adopted and rollback identities come only from actual local verified state; never trust the caller's candidate_enabled, origin, eligibility, score, source path, adoption object or exposure. Route = {record_id,goal,role}; presentation = {presentation_id,route,target}, target = {kind:"PRIOR_TASK",task_ref} or {kind:"AUDIO",case_ref,asset_id,asset_sha256}. Task target is server-generated from the actual prior presentation/binding; caller only echoes it. Ticket = {session,request_id,presentation,delivery_id,payload_sha256,payload_bytes,encoding,format}; encoding UTF8_TEXT requires null format, PCM_S16LE requires exact {sample_rate,channels,sample_bits:16,frames} with exact payload length. Client must validate full payload and install in its buffer before ACK. No proof of hearing. Header ephemeral local capability is adapter configuration, not part of command. Do not expose source paths or answers in transport metadata. AP02 must return only prior allowed stimulus/prompt/response slots or question and format, actual status and redacted outcome/projection/decision digests. AP02 owns wire response envelopes and maps actual source result (including explicit no_action or HOLD), not fabricated next steps. Reference consumers should consume these exact request shapes and the eventual AP02 response envelope, not hardcoded results. 
   
Use `match_session`, `match_route(requested,catalog_row,selected)`, `match_presentation`, `match_ticket`, `verified_payload` at their corresponding boundaries. Exact source/ref match is required, not stable_id alone. Valid adopted HSK1 listening supports distinct SUPPORT and INDEPENDENT engineering routes; rollback must HOLD. HSK3 READ and HSK2 WRITE prior SUPPORT remain ready in either view; other 29 catalog rows HOLD. A READY routing decision does not prove actual delivery. Match the full issued presentation and pending ticket against server state, including target and role; only one ACK is accepted by the runtime, not by pure validation. No real learner/independent credit. `public_legacy_result` strictly allows the actual prior output shape (includes no_action true); unsupported results must not be promoted.

## Version verification and reproduction
Trusted explicit paths to separate immutable checkout v0.1.7-internal-research and restored root. `load_runtime(repo,restored)` verifies exact commit/tree/clean checkout, 40 file pins and manifest, fixed 24 cumulative raw digest and receipt binding, and exact prior candidate. `select(runtime,view)` invokes actual frozen finalize.resolve including source/input checks; its boolean is internal to the SDK. Do not import from successor checkout. Keep one exact runtime root in a process; set PYTHONDONTWRITEBYTECODE=1 in test runs to preserve source cleanliness. AP02 will package/configure this contract and runtime appropriately, without shadow knowledge. 
   
Actual test: `PYTHONDONTWRITEBYTECODE=1 python3 test_contract.py --repo /frozen-v017 --restored /restored --catalog /catalog-r2.json --output /new/report.json`. Tests use actual prior resolve and catalog, small byte fixture only for pure contract; actual transport later. Python and Node are the only intended reference environments; no Android/ADB or xlearn build.