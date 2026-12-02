# B12 — HSK common lexical gaps and construction binding

B12 is an HSK-only candidate successor to the integrated B10 snapshot. It uses the corrected B11 construction map and adds only lexical entries that occur in the existing 72 HSK example constructions.

## Delivered delta

- 11 whole Lexeme candidates: `没`, `排`, `市场`, `梨`, `墙`, `挂`, `道`, `熟`, `记住`, `拿走`, `上车`.
- 12 Sense candidates: the 11 lexical entries above plus a distinct general-looking sense for the existing `看` Lexeme. The existing reading-text and television/movie senses remain separate.
- 11 Reading candidates and 5 HanCharacter identity candidates (`排`, `墙`, `挂`, `熟`, `梨`). Character records assert only that the glyph occurs in the supplied whole-word row; they do not assert standalone HSK membership, literacy skill, stroke order or components.
- All 72 constructions retained (36 B02 + 36 CORE); 375 exact lexical occurrences now have typed Lexeme/Sense refs. Fourteen spans remain explicitly unmapped; no ambiguous spans remain.
- `桌` in `桌上` continues to resolve to the existing `桌子` Lexeme. No duplicate `桌` lexical entry is created.

## Deliberate boundaries

- `起` remains unmapped in the temporal-onset construction; the existing “get up” sense is not reused.
- `出来` remains unmapped in the potential-resultative construction; the directional sense is not reused.
- `进场` remains unmapped (source level 7); no compound splitting is attempted.
- Proper names/place names remain non-lexical spans. `梨` is now a bounded fruit-noun candidate because the source example is explicitly “我买了苹果和梨。”
- `拿走` is retained as a whole, example-bounded candidate despite its supplied level-6 label; the level label is descriptive source metadata, not official HSK qualification.

## Source and acceptance status

The owner-provided `word.json` extract is byte-pinned to SHA256 `d192c9cf3c4009334863e9cd2c2c76f2c29e3e80e79224669d85b727d5624f7d`; its row fields establish only the supplied form, pinyin and level/POS fields. Project-authored examples bound the candidate senses and POS interpretation. Neither source proves official HSK membership, general corpus frequency, learner mastery or reuse rights.

All records remain `CANDIDATE`; rights remain `HOLD`; official HSK membership remains `UNKNOWN_HOLD`. Independent professional acceptance has not been performed. No canonical schema/importer changes and no non-HSK subject additions are included.

## Rebuild and verify

From the repository root:

```bash
python3 -Werror -m py_compile docs/implementation/v0.1.1/basic-b12/build.py docs/implementation/v0.1.1/basic-b12/verify.py
python3 docs/implementation/v0.1.1/basic-b12/build.py
python3 docs/implementation/v0.1.1/basic-b12/verify.py
```

The builder pins the B10 manifest and B11 map hashes. The verifier checks the unchanged B10 baseline, all typed refs, source hashes and JSON pointers, all exact character spans, and actual read-only SQLite import/query/integrity/FK/closure behavior.
