# Armoury V001: append-only research memory

**2026-12-09. IMPLEMENTED OFFLINE; RETRIEVAL AID ONLY.**

Armoury V001 records stage outcomes and short descriptive lessons in a hash-chained JSONL file. It answers: “what did we already try, and what happened?”

It does not record human judgments, certify a finding or decide the next hypothesis. The native stage result remains the source of truth.

## Commands

```sh
python -m src.research.armoury_v1 record --memory memory.jsonl --result runs/INV-001/result.json --lesson "Association was not supported." --tag rates
python -m src.research.armoury_v1 query --memory memory.jsonl --tag rates --limit 20
python -m src.research.armoury_v1 brief --memory memory.jsonl --hypothesis HYP-002 --tag rates
```

## Entry

Each entry stores:

- `hypothesis_id` — the campaign hypothesis, not a model opinion;
- `stage` — `CRUCIBLE`, `WHETSTONE`, `TEMPER`, `CAMPAIGN` or `BATTLE` (added 2026-12-10 with Battle V002; the record schema is unchanged);
- `classification`;
- `result_sha256`;
- a short `lesson`;
- tags;
- `actor_class` — only `AGENT_SUMMARY` or `SYSTEM_DERIVED`.

A human judgment is never written by this tool. If a human decision is needed, it lives in its own signed or reviewed record.

## Rules

- Append only. There is no update, delete or rewrite command.
- Every entry is chained to the previous hash. A changed byte refuses the whole read.
- A lock left by a crash refuses a new write. It is never removed automatically.
- Retrieval is substring and tag matching, not semantic search. A hit is not evidence.
- `brief` returns prior outcomes that did not pass. It does not say a hypothesis is false.

## Limits

- The memory can contain a wrong lesson. It is a summary by an agent, not a finding.
- Duplicate results are avoided by the conductor, but the memory itself does not enforce global uniqueness.
- It does not feed the next hypothesis automatically. A human or an authorised Scout loop must read the brief.
- It does not replace the Graph, the Discovery ledger or the native result.

## Tests

`python -m unittest discover -s tests -p "test_armoury_v1.py" -v` checks append, query, brief, tamper refusal and refusal of a `HUMAN` actor label.
