# B13 implementation and verification report

## Result

B13 is an actual, reproducible two-package candidate successor to B12.

| Package | Version | Records | Typed refs |
|---|---|---:|---:|
| Chinese | 0.1.1-hsk-integrated-b13 | 6,893 | 10,299 |
| Evidence | 0.1.1-hsk-task-topic-b13 | 2 | 0 |
| Combined | | 6,895 | 10,299 |

The B12 Chinese package baseline contains 6,191 records. All 6,191 are preserved semantically in B13; the Chinese package adds 702 records.

## HSK 1–3 coverage

- 54 source task categories: HSK 1 = 15, HSK 2 = 17, HSK 3 = 22.
- 189 source topic nodes: HSK 1 = 50, HSK 2 = 57, HSK 3 = 82.
- Topic depth totals: level 1 = 16, level 2 = 55, level 3 = 118.
- 3 candidate level competency descriptors, each backed by a source-paraphrase Claim and a separate project-derived task-dimension Claim.
- 246 SourceMembership records: 189 topic, 54 task, 3 ability.
- 245 typed scope_topic Relations: 189 source-topic membership links + 56 task-to-topic candidate links.
- Relation direction is explicit and automatic inverse/transitive behavior is disabled.

## Source verification

- Syllabus PDF: 4,636,209 bytes, 406 pages; SHA256 ec74ce0439e837bbb15154be13e747ae798903b2fd3a331629df6c3b45504941.
- Ability PDF: 73,684 bytes, 1 page; SHA256 8cb62d88440287d0a94f05d7f011e0af89af907455ab3fb2f4a1d25f2085fa16.
- 24 selected page-text hashes verified locally with pypdf==5.9.0.
- Both Drive file IDs and exact locators are recorded in source evidence and the separate Evidence Package.
- Source extraction was rebuilt independently and byte-identical to the pinned evidence JSON and source-verification receipt.

Authority and rights are not independently qualified. The source cover's stated dates are recorded as self-description only. Source.rights=HOLD, Source.qualification=HOLD, and standard status remains CANDIDATE.

## Actual import and SQL consumption

The verifier invoked the existing importer in research mode for the Chinese package and its pinned Evidence dependency.

- Both package connections materialized successfully.
- Chinese package: 6,893 records / 10,299 typed refs.
- Evidence package: 2 Source records.
- Chinese SQLite integrity_check=ok; evidence SQLite integrity_check=ok.
- Both foreign_key_check results empty.
- Both connections have query_only=1 and close successfully.
- 16 targeted SQL assertions passed, including 54 task memberships, 189 topic memberships, 3 ability memberships and 245 scope_topic relations.
- The package rebuild and source extraction were both repeated; all package files and source evidence remained byte-identical.

## Deliberate exclusions

- No TaskSpec: task headings/categories are not actual assessment prompts.
- No Goal: no learner success evidence or outcome criteria were sourced.
- No official HSK qualification, learner achievement or mastery claims.
- No HSK 4–9 records in this increment.
- No new public schema, IF01 endpoint, importer, runtime or rights changes.
- No raw PDFs or long page text committed.

## Status

B13_ACTUAL_IMPORT_SOURCE_MEMBERSHIP_AND_SQL_VERIFIED_CANDIDATE

Professional acceptance remains outstanding. Official HSK membership remains UNKNOWN_HOLD; rights remain HOLD.
