# T04 — bounded relation query adapter

Status: COMPLETED_SCOPED. The implementation is a pure in-memory adapter over the versioned human-readable package; it is intentionally reusable by the T05 SQLite reader without embedding SQLite in the domain query rules.

## Implemented

- Exact typed Sense endpoint validation (package/version/kind/owner).
- Symmetric lookup for `antonym_in_dimension`, `near_synonym_comparison` and `usage_contrast`; stored pair order remains canonical.
- Ordered lookup for `collocation_component`; reverse order is not a match.
- `ConditionSpec` supports only `EQ` clauses combined with `ALL` in this query contract.
- Missing required context returns `HOLD_MISSING_CONTEXT`; unknown context values, unsupported operators/combinations, malformed stored endpoints or missing condition/claim evidence return `HOLD`.
- A known allowed value that does not match the relation condition returns `NOT_APPLICABLE`.
- Multiple matching candidate rows return `HOLD_CONFLICT`.
- Results preserve the exact Relation, Claim and ConditionSpec refs, provenance and negative boundary. The relation status is returned unchanged as `CANDIDATE`.

## Verification

`verify_queries.py` passed 25 finite tests covering exact match, reverse symmetric lookup, known mismatch, missing and unknown context, near-synonym context, `CONVERSE_ACTION` for 买/卖, forward/reverse collocation, invalid endpoints, unsupported legacy relation type, missing ConditionSpec, unsupported operator/combination, ALL semantics, conflicting candidates and conflicting source Claims, malformed stored endpoint, automatic inverse rejection, all 51 candidate relations queryable, and no-match behavior.

`verify_relation_contract.py` also passes with 16 condition cases. The query adapter performs no fuzzy search, ranking, LLM call, inference, inverse materialization or transitive closure. A context match never upgrades CANDIDATE to QUALIFIED.

## Not included

No SQLite database or persistent store is created here. Actual package import and SQLite consumer parity are recorded in T05. Independent semantic review and learner outcome validation remain pending.
