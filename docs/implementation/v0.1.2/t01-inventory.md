# T01 — v0.1.2 HSK relation inventory and semantic boundaries

Status: **COMPLETE_SCOPED**. This is a source-pinned inventory and design input, not a professional qualification or acceptance of the candidate relationships.

## Exact baseline

- Parent: `version/v0.1.1`
- Baseline HEAD: `1a46ca3595f01532a451b5dc580a6abceaa075e8`
- Baseline TREE: `f34d19edc4ad5a9c869588018509d2effd2e5e24`
- B15 package: 6,919 records / 10,335 typed refs; B14's 6,907 records preserved.
- Rights: HOLD; official HSK membership: UNKNOWN_HOLD; independent external professional acceptance: NOT_PERFORMED; learner outcome validation: NOT_TESTED.

All source paths and Git blob pins are recorded in `baseline.json`.

The 8 B09/B10 project-authored source files are not external Sources. B15 H03 currently has no Source or Locator records; H04's 14 Locators are B15 paper-page locators. For T03, preserve the project-authored example path, SHA256 and JSON pointer directly in each Claim/Relation provenance. Do not invent 131 typed Locator records merely to wrap internal JSON pointers.

## B09/B10 sidecar integrity repair

During v0.1.2 preflight, six GitHub support files were found truncated. They were restored byte-for-byte from the original Owner Drive archives and committed into the v0.1.1 base lineage. B09 archive SHA256: `858e1a7a11e38b250933318352aac2220dfb7b8596addcc394df911beac168aa`; B10 archive SHA256: `40c3d7aef8bf54368e72ec78005e19d6cb675ce3a9ed7c60962c2731cf73a869`. All archive files match. B10 successor verifier passes; 8/8 source hashes match; all 25 semantic endpoints and 26 collocation component refs resolve to B15 with zero missing refs. B09 standalone verifier was not rerun because the B08 baseline package is not present in the Git tree; B10's successor verifier covers the B09 candidates after exact B10 rebinding.

## Reconciled candidate inventory

| Input | Current count | Meaning |
|---|---:|---|
| B09 semantic pairs | 25 (11 antonym, 7 near-synonym, 7 usage contrast) | Sidecar candidates, not canonical Relation records |
| B10 semantic pairs | 25 | Same candidates rebound to exact B10 Sense refs |
| B10 collocations | 26 | 86 project-authored example attestations; not corpus frequency |
| B12 construction map | 72 constructions / 375 exact lexical occurrences | 14 unmapped spans, 0 ambiguous; exact examples only |
| B15 research | 5 papers / 79 PDF pages | Bounded evidence only; not a systematic review |
| B13 existing relations | 245 `scope_topic` | SourceMembership-to-Topic links, not lexical semantic relations |

B11's initial map (360 occurrences, 27 unmapped, 2 ambiguous) is superseded by the corrected B12 map (375, 14, 0). Do not use the B11 initial counts for current coverage.

## Semantic decisions

### 1. Antonym pairs

The 11 pairs are dimension-bounded: 大/小 (size), 高/矮 (vertical height), 多/少 (quantity), 快/慢 (speed), 早/晚 (relative time), 远/近 (distance), 热/冷 (temperature), 新/旧 (newness/use), 贵/便宜 (price), 长/短 (length), 难/容易 (difficulty).

They apply only to the selected Sense and named dimension. Do not propagate to homographs, other parts of speech, other senses, or different evaluation dimensions.

### 2. Near-synonym comparisons

Seven comparisons: 觉得/认为、喜欢/爱、学/学习、说/讲、做/干、常常/经常、和/跟.

The distinctions are usage- and context-bounded. They do not establish full equivalence or unrestricted substitution. In particular, 和/跟 is restricted to the listed noun-phrase connection use and does not collapse all prepositional uses.

### 3. Usage/function contrasts

Seven comparisons: 再/又、还是/或者、刚/刚才、因为/所以、来/去、听/听见、买/卖.

These are not all antonyms or near-synonyms. The B10 sidecar supplies the exact contrast dimensions REPETITION_TIME, CHOICE_SCOPE, RECENT_TIME_FORM, CAUSE_RESULT, DEICTIC_DIRECTION, PROCESS_RESULT and CONVERSE_ACTION. 因为/所以 are complementary cause/result discourse functions. 买/卖 is a converse participant-role relation and should use `usage_contrast` with the explicit `TRANSACTION_PARTICIPANT_ROLE_CONVERSE` subtype. IF01 v1 only defines the endpoint pair for `converse_in_context`; it does not define the semantic meaning, so do not reuse it based on its name alone.

### 4. Collocations

The current B10 set contains 26 candidates: the 22 B09 patterns plus 坐车、坐地铁、看电视、看电影, made possible by bounded new senses in B10. Pattern distribution: 17 VERB_OBJECT, 3 VERB_GOAL, and one each VERB_RECIPIENT_OR_OBJECT, VERB_NOUN_COLLOCATION, VERB_CONTENT_OBJECT, VERB_CLASSIFIER_OBJECT, plus 2 VERB_RECIPIENT_CONTENT_FRAME.

The 86 attestations are project-authored examples, not natural-corpus frequency. The seven pattern categories are retained as explicit condition values; `VERB_RECIPIENT_CONTENT_FRAME` only links the listed verb/content-object pair and does not create a missing recipient sense. Collocation component order and role matter. Existing whole expressions 打电话、睡觉、上班、开车 must not be decomposed. 告诉我地址 remains HOLD because 地址 has no accepted Sense/POS. Temporal 起, potential-resultative 出来, level-7 进场 and proper names remain unmapped.

### 5. Construction-to-lexical links

The corrected B12 map covers all 72 constructions with 375 exact lexical occurrences, 14 explicitly unmapped spans and no ambiguous spans. This demonstrates the occurrence in a specific authored example only; it does not prove free slot substitution, entailment, semantic relation or learner mastery. Keep this as exact-example evidence rather than generating 375 new Relation records.

### 6. Research and prerequisite boundaries

B15's two 「了」 research Claims already link to three existing constructions through six typed refs. The review reports four error categories and inconsistent findings about the acquisition order of 「了1/了2」. Do not create a fixed sequence or prerequisite.

No HSK necessary-prerequisite or recommended-sequence edge is justified by the inspected B09–B15 evidence. Keep existing IF01 types available, but do not manufacture positive edges from co-occurrence or a suggested teaching order.

## IF01 / DB01 implications

- IF01 v1 currently registers 12 relation endpoint types. It includes Sense→Sense `converse_in_context`, and Element/SkillType prerequisite/sequence types, but does not include the B09/B10 antonym, near-synonym, usage-contrast or collocation categories.
- DB01 Relation already has `relation_type`, `conditions`, `negative_boundary`, `claim_refs`, `condition_refs`, directed endpoints and hard-false automatic inverse/transitive fields.
- DB01 ConditionSpec already provides bounded clauses, ALL/ANY and `unknown=HOLD`.

Therefore the current evidence supports a narrow IF01 endpoint/vocabulary delta; it does not justify a new DB01 schema, importer or runtime. T02 should add only four Sense→Sense endpoint categories: `antonym_in_dimension`, `near_synonym_comparison`, `usage_contrast`, `collocation_component`. The first three use canonical symmetric-pair ordering; collocation remains directed/ordered. Reuse `converse_in_context` for 买/卖 if its current semantics match.

## Execution optimization

The useful work is bounded to 25 semantic pairs and 26 collocations already researched. Re-reading the 570-paper inventory, rebuilding all lexical rows or creating one audit per relation adds little value. The corrected B12 map and B15 research links should be reused by exact digest. Next, T02 should finalize only the relation vocabulary/endpoint delta and a small set of context fields; T03 can then batch-build the package.

All new relations remain CANDIDATE. No official HSK membership, source-rights or learner-effect qualification is inferred.
