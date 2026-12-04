# B21E-I primary HSK character learning view

This is a source-scoped read-only derived view, not a new canonical package or a new runtime. Build on version/v0.1.1 c8f54d9017988684407e0bc2a5b6f84fb082b9e4, with the B20D integrated package regenerated using build-b20d.py and its predecessor chain. Input files must match SHA256 pins in the builder and receipt.

| CLI argument | Rebuild source |
| --- | --- |
| --memberships | B21E-R2 exact primary HSK membership projection, same SHA256 as GF0023 S2 |
| --strokes | version/v0.1.1 GF0023 build-b21e-gf0023-numeric.py output stroke-sequences.jsonl |
| --components, --component-examples, --component-delta | build-b21e-r4b-review-delta.py output component-view.jsonl, example-view.jsonl, review-delta.jsonl; successor to S8A, review comment 7404840677 |
| --independent | research/v011-134-hanzi-standards 7294adb8988b75c9cf6dfd75c54fe5e24e5d8f67, build-b21e-gf0013.py output independent-characters.jsonl |
| --fold-forms, --fold-examples, --fold-cells | same research pin, build-b21e-gf2001.py outputs forms.jsonl, examples.jsonl, glyph-cell-index.jsonl |
| --manifest | generated knowledge/v0.1.1/chinese-integrated-b20d/chinese.manifest.json |
| --out | destination for human-readable character-learning-view.jsonl, coverage.jsonl and receipt.json |

Optional --character 一 --character 爱 prints actual source-scoped queries after building. Missing membership returns null, not a negative assertion about character existence. The project source candidate records are validated by the unmodified DB01 importer. Source-derived rows are consumed in a separate read-only SQLite projection. Full derived view is rebuilt on demand from the pinned upstream inputs; no raw PDFs or full derived source tables redistributed here. Do not depend on temporary server paths for durable recovery.

GF0023 numeric sequence is accepted within its scoped qualification. GF0014 all example links remain HOLD, including corrected candidates; GF2001 examples and GF0013 membership remain candidates. No current radical table, exact fold position, glyph-level reading from word reading, HSK7–9 coverage, or learner competence inferred. The receipt shows actual uncovered registered identities, not absence of knowledge in the sources.
