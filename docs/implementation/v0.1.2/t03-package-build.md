# T03 — HSK 1–3 relation successor package build

Status: COMPLETED_SCOPED. Canonical candidate package: `0.1.2-hsk-integrated-b16`.

## Output

- `knowledge/v0.1.2/chinese-integrated-b16/chinese.manifest.json`
- `H02.jsonl`, `H03.jsonl`, `H04.jsonl` and package README
- Reproducible builder: `docs/implementation/v0.1.2/build_package.py`
- Structural/source verifier: `docs/implementation/v0.1.2/verify_package.py`
- Machine results: `package-build-results.json`, `package-verification.json`

## Counts

| Item | Count |
|---|---:|
| Total records | 7,055 |
| Typed refs | 10,591 |
| New Claim / ConditionSpec / Relation | 51 / 32 / 51 |
| New Topic / Requirement | 1 / 1 |
| Antonym / near-synonym / usage contrast / collocation | 11 / 7 / 7 / 26 |
| Semantic source-example attestations | 50 |
| Collocation source-example attestations | 86 |
| Distinct bounded condition groups | 32 |
| Existing H04 `scope_topic` relations preserved | 245 |
| New Lexeme / Sense / Construction | 0 / 0 / 0 |

11 unique provenance source files are hash-verified, including the two B10 sidecars, their exact project-example sources and the v0.1.2 scope/contract declaration.

The 32 ConditionSpecs are shared only when relation type, context field and exact context value are identical. Every Relation still points to its own Claim; each shared ConditionSpec retains all Claims in its group. This avoids 19 duplicate condition records without merging semantic claims.

The 72-construction B12 map remains separate: 375 exact lexical occurrences, 14 unmapped spans and 0 ambiguous spans. It was not converted into semantic Relations.

## Integrity and reproducibility

- Base B15 package manifest SHA256: `601d23c62d3023a7584cb1362988ae9070b58950808c302faaa8d707be26b8db`
- B10 semantic sidecar SHA256: `6ddef0132bc2b1bce0400607b590b4a1f2f308c1ec692905caff0fe193421d9f`
- B10 collocation sidecar SHA256: `3a075dabdc6c6afdbef113656fe7925120fa96012dca2edac9c47534b7185d94`
- Manifest includes the required DB01 file `format` declarations and passes the existing Manifest Schema.
- The verifier checks every record against the canonical schema, all local typed refs, direct evidence dependencies, B15 semantic preservation, 51 exact candidate mappings, 32 shared conditions and exact provenance pointers.

## Boundaries

All new Claims, Relations, ConditionSpecs, Topic and Requirement remain `CANDIDATE`; unknown condition is `HOLD`; inverse and transitive closure are disabled. Source/Locator records were not fabricated: project-authored examples retain exact path/SHA256/JSON-pointer provenance. Rights remain HOLD; official HSK membership remains UNKNOWN_HOLD; independent professional review and learner-outcome validation are not performed. SQLite consumption is T05.


## Exact package pins

- B16 manifest SHA256: a14eec8c73a8accf9a27b71b7b3a18255b295029d63121ccb0b06858ae55f451
- B16 H02 / H03 / H04 SHA256: 94405023cfcc068826244796e09fc8a140957be8ec0b0982bae80cf6d2b6a874 / bd808f43d9a86f0f7fc76b451255e607a44f9bbc712b5fd65c06c46ad4cf500a / 50bc23e71b6a88fd4abcc945ece575380b8f06e839db2ba4641d0219e7f11a21
- B16 README SHA256: 51e2a30c6ba4184a7b521221466c90f2656973803de3876151a9f57625cd0551
