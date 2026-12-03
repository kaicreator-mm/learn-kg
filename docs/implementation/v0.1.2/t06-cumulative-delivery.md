# T06 — v0.1.2 累计交付与范围/权利/HOLD 对账

状态：COMPLETED_SCOPED。此报告绑定已经完整验证并推送的实施提交，不将候选技术交付夸大为专业资格或 release。

## Exact implementation tuple

- Repository: `kaicreator-mm/learn-kg`
- Branch: `version/v0.1.2`
- Tested implementation HEAD: `6c5afc7ae7fc9a2d03fd1229b2dc13a6cfd85957`
- Tested implementation TREE: `e1db935ac7344def7e7887599fe7eccf04bcfca6`
- Parent/base HEAD: `cb056c0f0cc41e24556ac759854a5b2d5999b050`
- Base TREE: `fd558e6d1a32ab047eb904a1d67d9ad54ccb4fa2`

## Delivered package

Current package is `0.1.2-hsk-integrated-b16`, manifest SHA256 `a14eec8c73a8accf9a27b71b7b3a18255b295029d63121ccb0b06858ae55f451`. It contains 7,055 records and 10,591 typed refs. The v0.1.1 B15 baseline is preserved with only the expected local versioned-ref rebind.

- New records: 51 Claims, 32 shared ConditionSpecs, 51 Relations, 1 Topic and 1 Requirement.
- Relation mix: 11 dimension-bounded antonym pairs, 7 near-synonym comparisons, 7 usage contrasts, 26 ordered collocation components.
- 136 project-example attestations (50 semantic, 86 collocation); 11 provenance source files hash-verified.
- 245 existing H04 `scope_topic` relations retained.
- No new Lexeme, Sense or Construction. B12 remains 72 constructions / 375 exact occurrences / 14 unmapped / 0 ambiguous; these occurrences were not converted to Relations.

## Cumulative verification

- DB01 contract and T02 relation contract: PASS_SCOPED.
- T03 package schema, dependency, provenance and endpoint verifier: PASS_SCOPED.
- T04: 25/25 bounded query tests; conflicts and source-Claim conflicts fail closed; no inverse or transitive closure.
- T05: existing importer consumed 3 pinned evidence packages plus B16 in memory SQLite. All 51 new relations were queryable; 25 symmetric reverse queries succeeded; 26 ordered collocation reverse queries correctly returned no match.
- T05 performed 255 typed-ref checks, 0 query database mutations, 0 FK violations; all 4 connections were query-only, integrity-checked, memory-only and closed. Rebuild + verifier output was byte-identical.

## Scope and authority boundaries

- Concrete subject scope: HSK 1–3 only. No HSK4–9, English, Japanese, mathematics or vocational subject content was added.
- New records remain `CANDIDATE`; a context match never promotes qualification.
- `automatic_inverse=false`; `automatic_transitive=false`; no unsupported prerequisite or recommended-sequence edge was created.
- Rights remain HOLD; official HSK membership remains UNKNOWN_HOLD.
- Independent external professional acceptance remains NOT_PERFORMED; learner outcome validation remains NOT_TESTED.
- No persistent SQLite file or release authorization was created.

## Next gate

T01–T06 are now COMPLETED_SCOPED as technical delivery tasks. The next meaningful step is one cumulative independent review, bound to the exact implementation HEAD/TREE above, under Issue #132. Reuse the receipts; do not rerun full historical matrices or expand the subject scope.

Machine-readable receipt: [t06-cumulative-delivery.json](t06-cumulative-delivery.json).
