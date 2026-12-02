# B14 implementation report

## Delivery

B14 is a self-contained successor to B13:

- Chinese package: `chinese@0.1.1-hsk-integrated-b14`, 6,907 records and 10,318 typed refs.
- Added 14 records: one historical-sample Topic, one evidence Requirement, nine Locators and three level-bound Claims.
- Separate Evidence package: `evidence@0.1.1-hsk-legacy-exam-b14`, nine Source records. The existing importer requires Evidence packages to contain Source records only; Locators therefore remain in the Chinese package and point to those Sources.
- B13 baseline: all 6,893 records are preserved semantically; existing B13 Evidence references remain pinned to the B13 Evidence manifest.

## Source and content verification

- Three sample groups, nine PDFs, 55 pages, 55 per-page text hashes.
- All nine downloaded file SHA256 values match the provider metadata from the existing S01 Drive index.
- The question-paper body code, answer-key body code and listening-transcript body code agree within each sample.
- Answer-key item-number coverage is contiguous and complete: H11008 1–40; H21008 1–60; H31327 1–80.
- Listening transcript segment counts reconcile with the listening item totals: H11008 4×5; H21008 10/10/10/5; H31327 4×10.
- Paper cover facts are sample-specific: HSK1 20 listening + 20 reading, about 40 minutes; HSK2 35 listening + 25 reading, about 55 minutes; HSK3 40 listening + 30 reading + 10 writing, about 90 minutes.

## Conflicts and limits

The H21008 answer PDF metadata Title conflicts with its body code (`H21006` vs `H21008`); H31327 answer metadata Title conflicts with its body code (`H31111` vs `H31327`). The H31327 transcript PDF metadata date (2014-03-11) differs from the question PDF metadata date (2013-02-25). These conflicts are retained, not corrected. The dates are not treated as exam dates.

The files self-describe as older `新汉语水平考试` samples and include a Hanban/Confucius Institute Headquarters cover statement. No external publisher, edition, official authority, current effectiveness or rights check was performed. B14 is a historical-format sample, not a current HSK 3.0 blueprint. One sample per level is not representative evidence. The H31327 question PDF's source-index role `possible_question_paper` is preserved although the local body content confirms an exam paper.

## Actual import verification

`verify.py` passed using the existing importer in research/read-only mode:

- B14 Chinese: 6,907 records; B14 Evidence: 9 Source records; B13 Evidence dependency: 2 Source records.
- SQLite integrity `ok`, foreign-key check empty, `query_only=1`, and all three package connections closed.
- Seven targeted SQL assertions passed for the B14 topic, requirement, three claims, nine source records and nine locators.
- No `TaskSpec` or `Goal` added; no raw question, answer or transcript text stored; no schema/importer change.

All B14 records remain candidates or held source records. Rights `HOLD`; official HSK membership `UNKNOWN_HOLD`; current HSK 3.0 mapping `NONE`.
