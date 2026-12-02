# B14 — HSK 1–3 historical exam sample structure evidence

B14 adds a small, source-bound historical exam-format evidence slice to the B13 HSK candidate package. It does **not** assert that these samples describe the current HSK 3.0 examination.

## Selected samples

One source-index `complete_candidate` group per level was selected for a bounded sample, not a corpus-wide scan:

- HSK1 `11008` / body test code `H11008`
- HSK2 `21008` / body test code `H21008`
- HSK3 `31327` / body test code `H31327`

For each group, the question paper, answer key and listening transcript PDFs were downloaded from the owner's Drive. All nine file byte hashes match the existing S01 Drive provider metadata. All 55 PDF pages were text-extracted with `pypdf==5.9.0`; 55 per-page text hashes are retained. No raw PDF, page text, question, answer value or transcript wording is stored in Git.

## Actual sample facts

| Sample | Paper sections | Items | Cover-stated section time | Whole paper | Listening subparts |
|---|---|---:|---|---:|---|
| HSK1 H11008 | Listening + Reading | 40 | 20 / 20 | about 40 min | 5 / 5 / 5 / 5 |
| HSK2 H21008 | Listening + Reading | 60 | 35 / 25 | about 55 min | 10 / 10 / 10 / 5 |
| HSK3 H31327 | Listening + Reading + Writing | 80 | 40 / 30 / 10 | about 90 min | 10 / 10 / 10 / 10 |

Answer-key item-number ranges are contiguous and match the paper totals: 1–40, 1–60 and 1–80 respectively. These are statements about the selected documents only; one sample per level does not establish prevalence or representativeness.

## Identity conflicts preserved

- H21008 answer PDF: embedded metadata Title says `H21006卷答案`, while the document body header says `H21008`.
- H31327 answer PDF: embedded metadata Title says `H31111卷答案`, while the body header says `H31327`.
- H31327 transcript PDF metadata creation date is 2014-03-11, while the question PDF metadata creation date is 2013-02-25. These are PDF metadata dates, not exam administration dates.
- H31327 question PDF was initially indexed as `possible_question_paper`; its body was locally checked and contains the H31327 exam cover/instructions and item layout. The source-index role remains preserved as provenance.

No conflict is silently repaired. Body identity and embedded metadata are stored separately.

## Version and rights boundary

The samples self-describe as `新汉语水平考试` and their PDF metadata dates are mainly 2012/2013. The cover self-description includes `国家汉办/孔子学院总部编制`; authorship and authority were not externally verified. The B13 newer-syllabus copy self-describes 2025-11 publication / 2026-07 implementation, but its authority is also unverified. Therefore B14 keeps the older samples in a separate historical-candidate topic and does not map them to B13's newer syllabus, current HSK 3.0, official HSK membership or current TaskSpec.

Rights remain `HOLD`; official membership remains `UNKNOWN_HOLD`. The Drive files remain in place. No source PDFs or audio files are copied into the repository or B14 archive. No audio bytes were downloaded or independently verified in this batch.

## Rebuild

The nine private PDFs must be placed in `inputs/` using the filenames in `source-catalog.json`. The directory is intentionally git-ignored.

```bash
python3 -m pip install -r docs/implementation/v0.1.1/legacy-exam-b14/requirements.txt
python3 -Werror -m py_compile docs/implementation/v0.1.1/legacy-exam-b14/{extract-source,build,verify}.py
python3 docs/implementation/v0.1.1/legacy-exam-b14/extract-source.py --input-dir docs/implementation/v0.1.1/legacy-exam-b14/inputs
python3 docs/implementation/v0.1.1/legacy-exam-b14/build.py
python3 docs/implementation/v0.1.1/legacy-exam-b14/verify.py
```

The importer consumes B14 `Source` records in the separate Evidence package and `Locator` records in the Chinese package, consistent with the existing research importer contract. B14 adds three sample-bound Claims only; it creates no `TaskSpec`, `Goal`, score, learner outcome or schema/importer change.
