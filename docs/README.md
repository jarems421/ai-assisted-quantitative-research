# Documentation

One entry point for the repository's documentation set. The documents themselves are unchanged: many are hash-bound evidence records, so consolidation here means an index, a search command and a check, not moving or rewriting files.

## Find a document

| I want to... | Command |
| --- | --- |
| Browse everything | [INDEX.md](INDEX.md) — every document, grouped by area, with date and opening summary |
| Search full text | `python -m src.research.docs_index find "measurement gate"`; the count is the true total, `--limit N` controls how many rows print |
| Search the whole repository | `python -m src.research.docs_index find --repo "owner instruction"` |
| See why a match ranked first | add `--json`; returns `{total, shown, rows}` with the score and matching line |
| Verify the index and local links | `python -m src.research.docs_index check` |
| Regenerate after a documentation change | `python -m src.research.docs_index build` |

`find` requires every term to appear in the document. Title matches rank above path matches, which rank above body matches. The heading reports the true number of matching documents; `--limit` (default 20) only controls how many rows are printed, and says so when it truncates. The public test suite runs `check`, so a stale index or a new broken local link fails CI rather than quietly rotting.

## What the index contains

Every `docs/**/*.md` file except the generated `INDEX.md` itself gets one entry. Each entry is derived from the document:

- **Title** — the first level-one heading; otherwise the first readable line if it is title-like, else the humanized filename. Reply notes that begin with an agent prompt therefore stay distinguishable.
- **Date** — the first ISO date in the opening section, otherwise a date in the filename (`_YYYY-MM-DD` or `_YYYYMMDD`). `—` means neither was present.
- **Summary** — the opening paragraph after the heading, with Markdown removed and long hashes/URLs shortened. It is a reading aid, not an editorial claim.
- **Area** — the directory that owns the document. The index lists the area's purpose and document count.
- **Earlier versions** — a same-directory `_vNNN` family with a later revision is grouped under **Earlier versions**, with a link to the revision that supersedes it. Current documents stay in the main table.

The index does not infer status. A document's own opening lines say whether it is proposed, active, frozen, paused, superseded or a receipt; read them before relying on it. In particular, an `M PASSED` or `PROPOSED` label is scoped by the document that records it.

## Adding or changing a document

1. Put the document in the area that owns it. Create a subdirectory only when the area has a real, durable boundary; the index will pick it up and list it after the known areas.
2. Start with one `#` heading. The heading becomes the index title, so make it a name a reader would search for.
3. Put the date and any state in the opening paragraph, for example `**2026-12-05. PROPOSED; NOT ACTIVE.**`. This is the summary readers see in the index.
4. Use `_vNNN` only for a revision of the *same* document. Never reuse a version number, rename a published version, or delete an old one. Historical documents are frequently cited by path and SHA-256.
5. Link related documents with paths relative to the linking file. `check` resolves every local link; external `https://`, `mailto:`, `#anchor`, root-absolute `/...` and template links are ignored.
6. Run `python -m src.research.docs_index build` and commit `INDEX.md` with the document. `check` will fail until you do.

If a historical document has a genuinely broken link and its bytes are hash-bound, add the pair to `LINK_EXCEPTIONS` in `src/research/docs_index.py` with the reason and hash. Do not edit the historical bytes to satisfy a link checker.

## Boundaries

- The index covers `docs/`. The search command can cover `README.md`, `AGENTS.md`, `reports/`, `experiments/` and `src/` with `--repo`; those are not indexed because they are not part of the documentation set.
- Generated `INDEX.md` is the only file here that is not a document. Do not hand-edit it.
- An index entry is not an endorsement, a current-status claim or a substitute for the document's own scope and limits.
