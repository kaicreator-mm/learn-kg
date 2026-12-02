# B13 — HSK 1–3 task, topic and competency candidate integration

B13 is a source-bound, HSK-only successor to the B12 integrated package. It structures the supplied HSK 1–3 task-category headings, three-level topic taxonomy and level ability summaries. It does not create exam items, scoring rules, learner outcomes or non-HSK subjects.

## Source scope

Two owner-provided Google Drive PDFs were downloaded and byte-hash checked locally:

- 新版HSK考试大纲1219.pdf — 4,636,209 bytes, 406 PDF pages, SHA256 ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941, Drive file ID 15e4vAM8xwYvPAlMJiL9YHU2vHtME96KN.
- HSK3.0考试能力描述.pdf — 73,684 bytes, 1 PDF page, SHA256 8cb62d88440287d0a94f05d7f011e0af89af907455ab3fb2f4a1d25f2085fa16, Drive file ID 1_37ohdMBOOo93o9XoGip5GxC4xJfFEp-.

The extraction pins 23 syllabus pages (PDF pages 5–20 and 59–65) plus the single ability-description page. All 24 page-text hashes are recorded. No raw PDF or full page text is committed. The file IDs and Drive locators are recorded for traceability.

Qualification boundary: the files' publisher/authority and effective edition have not been independently verified. The cover's 2025-11 publication / 2026-07 implementation statement is retained as source self-description only. Rights remain HOLD; no public redistribution grant is assumed.

## Delivered records

| Item | HSK 1 | HSK 2 | HSK 3 | Total |
|---|---:|---:|---:|---:|
| Task categories | 15 | 17 | 22 | 54 |
| Level-1 topic nodes | 5 | 5 | 6 | 16 |
| Level-2 topic nodes | 15 | 18 | 22 | 55 |
| Level-3 topic nodes | 30 | 34 | 54 | 118 |
| All topic nodes | 50 | 57 | 82 | 189 |

The package adds three candidate Competency descriptors. Their level summaries are source paraphrases; the dimensions are explicitly marked as project-derived from task-description behavior, not as an official published dimension taxonomy.

Candidate relations:

- 189 scope_topic links bind source topic memberships to their structured Topic nodes.
- 56 scope_topic links bind task-category memberships to candidate topic nodes.
- Every relation is directed, candidate, and has automatic_inverse=false and automatic_transitive=false.

## Package layout and preservation

- Chinese package: chinese@0.1.1-hsk-integrated-b13, 6,893 records / 10,299 typed refs.
- Separate evidence package: evidence@0.1.1-hsk-task-topic-b13, 2 Source records.
- Combined package records: 6,895.
- The exact B12 base (6,191 records) is preserved semantically and all prior Chinese-package refs are rebound to B13.
- No canonical schema, IF01 interface, mapping contract or importer change.

Task headings are not actual exam prompts. Therefore B13 creates zero TaskSpec and zero Goal records. The competency descriptors are not learner achievement evidence.

## Build and verify

Install the pinned extractor dependency, then run from the repository root:

    python3 -m pip install -r docs/implementation/v0.1.1/task-topic-b13/requirements.txt
    python3 -Werror -m py_compile docs/implementation/v0.1.1/task-topic-b13/extract-source.py docs/implementation/v0.1.1/task-topic-b13/build.py docs/implementation/v0.1.1/task-topic-b13/verify.py
    python3 docs/implementation/v0.1.1/task-topic-b13/extract-source.py --syllabus /path/to/新版HSK考试大纲1219.pdf --ability /path/to/HSK3.0考试能力描述.pdf
    python3 docs/implementation/v0.1.1/task-topic-b13/build.py
    python3 docs/implementation/v0.1.1/task-topic-b13/verify.py

The extraction and package rebuild were each repeated and produced byte-identical outputs. The verifier runs the actual research importer, checks the B12 baseline, all package and source pins, typed references, topic hierarchy, task/topic mappings, both SQLite package connections, integrity/FK/query-only/close behavior and targeted SQL assertions.

All records remain candidates. Official HSK membership is UNKNOWN_HOLD; source authority and rights remain HOLD.
