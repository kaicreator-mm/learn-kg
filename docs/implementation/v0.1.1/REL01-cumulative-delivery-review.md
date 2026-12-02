# REL01 — v0.1.1 累计交付审查与范围裁决

日期：2026-12-03

## 1. 裁决

**ACCEPT_SCOPED_CANDIDATE_DELIVERY_WITH_HOLDS**

本裁决接受 v0.1.1 的 HSK1–3 候选知识包作为工程交付基线，允许进入后续版本建设。它不是官方 HSK 标准认证、独立专业 Oracle 签署、版权许可、真实学习者效果验证或生产发布授权。

- 专业内容内部累计审查：ACCEPT_SCOPED（限下述实际证据与候选范围）
- 实际导入/SQLite 消费：PASS
- 来源身份与版本：按来源分层记录；未核实项保持 HOLD
- 官方 HSK 成员资格：UNKNOWN_HOLD
- 来源权利：HOLD
- 独立外部专业验收：NOT_PERFORMED
- 真实学习者/生产效果：NOT_TESTED
- 正式公开版本标签：NOT_CREATED

## 2. Exact delivery baseline

- Branch: `version/v0.1.1`
- Exact HEAD: `84f2e76289b96272e63d7fe2e7b1be677a9687a1`
- Exact TREE: `eb3952ccc8770974a0caa86608e51c1a6662ad3c`
- Chinese package: `0.1.1-hsk-integrated-b15`
- Chinese manifest SHA256: `601d23c62d3023a7584cb1362988ae9070b58950808c302faaa8d707be26b8db`
- Research evidence manifest SHA256: `8e586b7db0642bb86257977fb2b7a8bf902329d042b1a4e5d93540d3bc864644`
- 6,919 canonical records / 10,335 typed references
- Exact B14 baseline of 6,907 records is preserved. B15 adds 12 records and six typed evidence links.

## 3. Cumulative content coverage

| Area | Delivered candidate evidence |
|---|---|
| HSK source-form coverage | B03/B06 verified 1,000/1,000 source-row form links; this is form coverage, not official membership or complete semantic/POS qualification |
| Lexical/character core | 1,093 Lexeme, 1,098 Sense, 1,097 Reading, 661 HanCharacter records |
| Grammar/constructions | 72 constructions; 375 exact lexical occurrences bound |
| Unmapped examples | 14 explicitly unmapped spans, 0 ambiguous spans; no forced guesses |
| Topics/tasks | 189 topic nodes, 54 task categories, 3 candidate competency descriptors |
| Source membership | 246 SourceMembership candidates; none promoted to official HSK membership |
| Relations | 245 candidate Relations; no new relation type introduced in B15 |
| Historical exam evidence | B14: 3 bounded legacy sample groups, 9 PDFs / 55 pages; explicitly not mapped to current HSK 3.0 |
| Research evidence | B15: 5 selected papers / 79 PDF pages; not a systematic review of the 570-paper inventory |

High-value semantic boundaries retained:
- Different senses/uses of 过、花、看、坐 remain separate rather than being collapsed by spelling.
- 不/一 tone and surface-sandhi differences are not silently rewritten as underlying lexical readings.
- 记住、上车、起、出来、进场 and proper-name spans are not assigned unsupported lexical meanings.
- 地址 is retained only as a HOLD record because the source row is level 4 and its POS is undefined; no Sense or HSK1–3 membership is created.
- P3 research reports four 「了」 error categories and leaves the 「了1/了2」 acquisition order unresolved. The two P3 claims are now linked through existing `Construction.claim_refs` to H04.B02.G14, H04.B02.G19 and H04.CORE.G15 (six typed links); the constructions' semantic definitions were not rewritten.

## 4. Actual consumer verification

The existing importer loaded four pinned packages (B13 evidence, B14 evidence, B15 evidence, B15 Chinese), totaling 6,935 records.

- 38 record tables checked per package
- 6,935 SQL rows counted and canonical round-trip checked
- Foreign-key violations: 0
- `integrity_check`: `ok`
- `foreign_keys`: enabled
- `query_only`: read-back true
- All SQLite connections closed
- In-memory SQLite only; no persistent database created
- Repeated build and structural verification are byte-identical

No schema, IF01, importer or runtime changes were made.

## 5. Source qualification and residual holds

- Supplied HSK syllabus: used as the current project source baseline; official publisher/version authority has not been independently established.
- B14 legacy papers: evidence only for the exact sampled historical files and their self-described edition; no inference to current HSK 3.0.
- B15 P1/P4: publication metadata matched secondary indexes; official publisher identity remains unverified.
- B15 P2/P3: bibliographic identity remains PDF-self-described and not independently verified.
- B15 P5: title/author/issue identity matched the official journal site; this does not establish peer-review status or reproduction rights.
- All new research Claims remain CANDIDATE. All Source/Locator rights and qualification remain HOLD.
- Current Chinese package has 17 HOLD records: 14 Locators plus the out-of-scope 地址 Claim/Lexeme/Reading. These are explicit holds, not silently admitted knowledge.
- Five selected papers do not constitute a systematic literature review; 565 other indexed research PDFs were not scanned in this batch.
- No raw PDF, full paper text, exam question, answer value or audio transcript is included in Git.

## 6. Delivery decision

v0.1.1 is accepted as a **scoped HSK1–3 candidate knowledge delivery**, suitable as the frozen engineering baseline for the next version. It must not be represented as an official HSK standard, independently professionally certified knowledge base, cleared-for-redistribution corpus, or validated learner-performance model.

Keep the unresolved source/rights/official-membership records in HOLD. Do not expand low-frequency cases to remove every HOLD. Continue the roadmap using this exact candidate baseline; revisit only when an authoritative source, rights evidence, or a materially relevant content correction becomes available.
