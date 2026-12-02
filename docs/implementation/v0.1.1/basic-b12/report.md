# B12 implementation report

## Result

B12 builds `chinese@0.1.1-hsk-integrated-b12` as a self-contained successor snapshot. The 6,135 B10 records are preserved semantically and all package-version refs are rebound to B12. The final package contains 6,191 records and 8,576 typed refs.

| Kind | B10 | B12 | Delta |
|---|---:|---:|---:|
| Requirement | 16 | 16 | 0 |
| Topic | 16 | 16 | 0 |
| Claim | 2,121 | 2,138 | +17 |
| HanCharacter | 656 | 661 | +5 |
| Lexeme | 1,082 | 1,093 | +11 |
| Reading | 1,086 | 1,097 | +11 |
| Sense | 1,086 | 1,098 | +12 |
| Construction | 72 | 72 | 0 |
| **Total** | **6,135** | **6,191** | **+56** |

## Construction binding

- 72/72 constructions retained and source-pinned.
- 375 exact lexical occurrences with typed Lexeme/Sense refs.
- 14 explicitly unmapped spans; 0 ambiguous spans.
- Existing `桌子` handles the locative `桌上` example; no duplicate lexical record.
- The remaining gaps are predominantly proper names/place names plus the deliberately unresolved temporal `起`, potential-complement `出来`, and level-7 `进场`.

## Verification

The final verifier completed successfully:

- Exact B10 base snapshot comparison: 6,135/6,135 preserved.
- B12 manifest and all shard hashes/counts match.
- All typed refs resolve to exact local B12 records with owner/type consistency.
- Added word rows and project example JSON pointers are hash-verified.
- 375/375 lexical spans and 14/14 residual spans match their source example offsets; spans do not overlap.
- Actual importer produced 6,191 SQLite rows with 8,576 typed refs.
- SQLite `integrity_check=ok`, `foreign_key_check` empty, `query_only=1`, and connection closed.
- 39 targeted SQL assertions cover all 11 new lexemes/readings/senses, the extra `看` sense, and five glyph identities.

## Limits

This is candidate data, not professional acceptance. The owner word list's source labels are not official HSK membership evidence. Project-authored examples support only their local context, not corpus frequency or unrestricted grammatical substitution. Rights remain HOLD. No other subject, runtime, schema or importer change was introduced.
