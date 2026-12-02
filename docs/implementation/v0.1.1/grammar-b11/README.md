# B11 — HSK grammar-to-lexeme evidence map

B10-pinned, read-only sidecar linking all 72 HSK constructions (36 B02 + 36 CORE) to exact lexical occurrences in the constructions' own project-authored example sentences. Each accepted occurrence binds one B10 Lexeme and its exact Sense, with source-character offsets, POS and gloss. The map is not a general slot grammar, not a substitution lexicon, and not proof that arbitrary words fit a construction.

Run:

```sh
python3 docs/implementation/v0.1.1/grammar-b11/build.py
python3 docs/implementation/v0.1.1/grammar-b11/verify.py
```

`construction-lexical-map.json` contains 360 exact lexical occurrences, 27 explicit unmapped spans and 2 ambiguous occurrences. All 72 source pointers and 2 source-file hashes were checked; 364 typed candidate references (360 accepted occurrences plus 4 alternatives for the two ambiguous 看 occurrences) resolve to exact B10 records. No overlapping spans. The only unresolved ambiguity is the two instances in `看一看`: the object is omitted and B10's existing senses do not safely distinguish a general look from reading or media viewing.

The short form 桌 in 桌上 is linked to the existing 桌子 Lexeme only in this locative context, not introduced as a duplicate Lexeme. The unmapped spans intentionally retain proper names (小李/小林/小王), unknown/common lexical gaps (没、梨、排、市场、墙、挂、道、桌、熟、进场), and unsupported resultative/temporal constructions (记住、拿走、上车、出来、从明天起). These are not all requests to add new Lexemes; some require a constructional or function-word treatment. `北京` is retained as a proper place name rather than split into 北+京.

No canonical schema, importer, B10 package or IF01 contract was changed. Rights HOLD; official HSK membership UNKNOWN_HOLD; independent professional acceptance not performed.
