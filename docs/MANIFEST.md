# Manifest reference

A manifest is a YAML file named `fde.yaml` at the root of an engagement
folder. Every relative path resolves against that folder.

```yaml
name: example-audit              # required, unique per engagement
domain: grc                     # free-form vertical tag
description: ""                 # optional prose
request: Audit the corpus.      # the user prompt sent with every run
ui: audit_console               # console layout hint (web console is next)
metadata: {}                    # anything an engagement wants to carry

corpus:
  source: directory             # only 'directory' in v0.1
  path: data/corpus             # required
  default_access: internal      # public | internal | confidential | restricted
  access_map:                   # relative file path or corpus id -> level
    02-vendor-addendum.md: confidential

model:
  provider: offline             # offline | savant | openai
  fixture: fixtures/offline_audit.json   # required for offline
  model: subq-savant-1.4        # optional; provider default otherwise
  base_url: null                # optional; provider default otherwise
  api_key_env: SUBQ_API_KEY     # which env var holds the key
  pricing:                      # USD per million tokens; quote rates as strings
    input_per_million: "0.40"
    cached_input_per_million: "0.04"
    output_per_million: "1.20"
  max_tokens: 32000
  temperature: null            # null = provider default; Savant serves 1.0
  timeout_seconds: 900
  max_retries: 2

prompt:
  template: prompts/audit.md    # file-based system prompt
  # system: "..."              # or inline; template wins if both are set

packet:
  strategy: full               # full | rag
  order: prefix_first          # prefix_first | request_first
  id_prefix: DOC
  include_access: true
  rag:                         # only read when strategy is rag
    top_k: 8
    chunk_chars: 1800
    overlap_chars: 200

contract:
  strict: false                # true = reject the run on malformed findings
  max_findings: 50

rules:
  - ref: fde_kit.rules.builtin:CrossDocumentNumberRule
    options: { label: retained, title: Retention }
  - ref: fde_kit.rules.builtin:ForbiddenPatternRule
    options: { pattern: auto-approved, reason: Access must be reviewed. }

gate:
  confidence_below: 0.8         # review when confidence < threshold
  impact_at_least: null         # e.g. 100000 to gate high-impact findings
  impact_field: impact_usd     # where the impact lives in finding.metadata
  require_citations: true
  grounding_policy: any        # any | per_role

evals:
  golden: evals/golden.json
  metrics: [recall, precision, citation_grounding, f1]
  sources: [model]             # empty = score model and rule findings together

exports:
  formats: [markdown, json]
```

## Rules

- `name` is required and appears in every run record.
- `corpus.path` must exist at run time; a missing directory is an error, not an
  empty corpus.
- `model.provider: offline` requires `model.fixture`. The fixture is either a
  list of responses or `{"responses": [...]}`; each response may be a string or
  a JSON object (objects are serialized for you).
- `model.provider: savant` reads `SUBQ_API_KEY` (or `api_key_env`) and defaults
  to `https://api.subq.ai/v1` + `subq-savant-1.4`.
- A rule `ref` is `package.module:Class`; `options` become constructor keyword
  arguments.
- Metric and exporter names must exist in their registries. An unknown name
  fails at `build_app` with the list of available names.

## Golden set

```json
{
  "case_id": "example-audit-v1",
  "issues": [
    {
      "id": "G-1",
      "title_keywords": ["retention"],
      "required_docs": ["DOC-001"]
    }
  ]
}
```

A predicted finding matches a golden issue when its id equals the issue id, or
when a keyword appears in its title/summary and (if `required_docs` is set) it
cites one of those document ids. Matching is one-to-one and greedy, in finding
order. This is a regression gate, not a semantic judge.
