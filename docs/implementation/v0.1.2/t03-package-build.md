# T03 — HSK 1–3 relation successor package build

Status: COMPLETED_SCOPED. Package: `0.1.2-hsk-semantic-r01`.

## Output

- `knowledge/v0.1.2/chinese-integrated-r01/chinese.manifest.json`
- `H02.jsonl`, `H03.jsonl`, `H04.jsonl` and package README
- Reproducible builder: `docs/implementation/v0.1.2/build_package.py`
- Structural/source verifier: `docs/implementation/v0.1.2/verify_package.py`
- Machine results: `package-build-results.json`, `package-verification.json`

## Counts

| Item | Count |
|---|---:|
| Total records | 7,072 |
| Typed refs | 10,590 |
| New Claim / ConditionSpec / Relation | 51 / 51 / 51 |
| Antonym / near-synonym / usage contrast / collocation | 11 / 7 / 7 / 26 |
| Semantic source-example attestations | 50 |
| Collocation source-example attestations | 86 |
| Unique provenance files hash-verified | 10 |
| Existing H04 `scope_topic` relations preserved | 245 |
| New Lexeme / Sense | 0 / 0 |

The 72-construction B12 map remains separate: 375 exact lexical occurrences, 14 unmapped spans and 0 ambiguous spans. It was not converted into 375 semantic Relations.

## Integrity and reproducibility

- Base B15 package manifest SHA256: `601d23c62d3023a7584cb1362988ae9070b58950808c302faaa8d707be26b8db`
- B10 semantic sidecar SHA256: `6ddef0132bc2b1bce0400607b590b4a1f2f308c1ec692905caff0fe193421d9f`
- B10 collocation sidecar SHA256: `3a075dabdc6c6afdbef113656fe7925120fa96012dca2edac9c47534b7185d94`
- New package manifest SHA256: `54839e29edcb85085676c99f8ebcfea920182daafa1a4e6de78a2016ac347e97`
- H02 / H03 / H04 SHA256: `da70630ea7ee96bfa077852e51a6de3b8f41366879007bf47a7b63752a7788d9` / `e7f8638928b3a2241ef5db06a5bdf6ad400e04c04661ed1625879b3ad28aa242` / `d9de4de6ff67773a10197a681b367251fa240e728c97db6c7d5e2036e8792a2a`
- `verify_package.py`: PASS_SCOPED; all 7,072 records validated against DB01 canonical schema, local refs resolve, external refs bind to declared evidence dependencies, original B15 shards are unchanged except local package-version rebinding, and every provenance file hash/pointer is verified.
- A second build was byte-identical for manifest, all three shards and build results.

## Boundaries

All 51 new Relations, Claims and ConditionSpecs remain `CANDIDATE`; unknown condition is `HOLD`; inverse and transitive closure are disabled. Source/Locator records were not fabricated: H03 has no typed Source/Locator inventory for these project-authored examples, so exact path/SHA256/JSON-pointer provenance is retained directly. Rights remain HOLD; official HSK membership remains UNKNOWN_HOLD; independent professional review and learner-outcome validation are not performed. No importer/SQLite consumer was run in T03; that is T05.
