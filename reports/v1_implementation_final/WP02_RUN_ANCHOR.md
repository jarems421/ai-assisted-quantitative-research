# WP-02 — Run anchor

**Status:** `IMPLEMENTED_TESTED`. **Branch:** `development/v1-implementation`.
**Baseline for this work:** `25f6475`. **Findings addressed:** S13-F01, and the
anchor half of C3-F01 (the outcome re-derivation half is WP-03).

**Claim boundary.** Synthetic run trees and fixture keys only. No provider, credential,
real dataset or market claim. Every anchor and verdict carries `authorises: []`.

## What exists

New module `src/research/lab_v1/anchor.py`:

- `build_manifest(run_root, ...)` walks every regular file under the run root, refuses
  symlinks and junctions, sorts by POSIX path, refuses a casefold collision, and records
  `{path, sha256, kind}` for each file.
- `manifest_root(manifest)` is the SHA-256 of the canonical manifest bytes. The manifest
  has no self-referential field.
- `seal(run_root, out_dir, ...)` writes `root_manifest.json` and `anchor.json` **outside**
  the run root. The anchor binds `run_id`, `plan_sha256`, `programme_id`, `attempts`,
  `artifact_root`, `journal_head_sha256`, `root_sha256`, signer fingerprint, owner and
  status.
- `verify_anchor(manifest_path, anchor_path, ...)` recomputes the file hashes, the
  manifest root and the MAC. It returns one verdict with three separate flags:

| Flag | Meaning |
| --- | --- |
| `content_matches` | Every file under the run root matches the manifest, in both directions. |
| `chain_consistent` | The stored manifest hashes to the root the anchor names. |
| `authentic` | The MAC verifies with a key that the owner trust file names. |

Status is `ANCHORED` only when all three are true. A self-consistent chain without a key
returns `UNANCHORED` with `authentic: false`. It never returns `VERIFIED`.

Other verdicts: `CONTENT_CHANGED`, `ANCHOR_ROOT_CHANGED`, `ANCHOR_SIGNATURE_INVALID`,
`ANCHOR_MISMATCH` (replay against a different run, plan or programme).

Refusals: `ANCHOR_KEY_MISSING`, `ANCHOR_TRUST_MISSING`, `ANCHOR_PATH_ESCAPE`,
`ANCHOR_INSIDE_ROOT` (anchor, key or trust inside the run root), `ANCHOR_EXISTS`,
`ANCHOR_SCHEMA`, `ANCHOR_MANIFEST`, `ANCHOR_READ`, `ANCHOR_ROOT_MISSING`,
`ANCHOR_WRITE`.

## Signature form and its limit

The repository declares only `tzdata`; the standard library has no Ed25519. The anchor
therefore uses HMAC-SHA256 with a caller-supplied key file of 32–4096 bytes. The trust
file is JSON:

```json
{"schema": "RUN_ANCHOR_TRUST_V001",
 "keys": {"<sha256 of key bytes>": {"owner": "Owner Name"}}}
```

**The MAC proves possession of the key, not human identity.** Any holder of the same key
bytes can produce the same MAC. The trust file lets the owner state which fingerprint is
theirs; it does not authenticate a person. The public-key form (Ed25519 or SSH signature)
is a future change and would use the same manifest, anchor and verdict contracts.

No key and no trust means `UNANCHORED`. A declared key that is missing, or comes without
a trust file, is refused rather than silently downgraded. A key or trust file inside the
run root is refused; an optional `checkout_root` also refuses one inside the checkout.

## Tests

`tests/test_run_anchor_v1.py`, 18 tests, all synthetic:

- an unsigned run is `UNANCHORED`, `authentic: false`, and never `VERIFIED`;
- a signed run is `ANCHORED` with `authentic: true`;
- the manifest lists every file, sorted, with the right kinds;
- an edited result is `CONTENT_CHANGED`;
- an edited result plus a rewritten ledger is still `CONTENT_CHANGED`;
- a new file after the seal is `CONTENT_CHANGED`;
- a wrong key is `ANCHOR_SIGNATURE_INVALID`;
- a missing trust file is `UNANCHORED`;
- a key without trust, trust without key, and a missing key file are refused;
- an anchor directory or key inside the run root is refused;
- a changed anchor root is `ANCHOR_ROOT_CHANGED`;
- replay against another run, plan or programme is `ANCHOR_MISMATCH`;
- a manifest path escape and a casefold duplicate are refused;
- an unsigned anchor still detects a changed file.

Command:

```
python -s -m unittest tests.test_run_anchor_v1 -v
Ran 18 tests in 1.194s
OK
```

## Not wired, because another owner holds the file

1. **`contracts_v003.py` (WP-00/A):** register `RUN_ROOT_MANIFEST_V001`,
   `RUN_ANCHOR_V001` and `RUN_ANCHOR_TRUST_V001`. `unregistered_schemas(["…/anchor.py"])`
   currently returns all three. This is a cross-component request and was not edited here.
2. **`campaign.py` / `driver.py` (WP-03/G):** at the end of a run, call
   `anchor.seal(run_root, anchor_dir, run_id=…, plan_sha256=…,
   programme_id=…, attempts=…, journal_head_sha256=…, key_path=…, trust_path=…)` with
   `anchor_dir` outside the run root. The journal head must come from the verified
   programme journal, not from an unverified read.
3. **`campaign.status` (WP-03):** call `verify_anchor` and report `ANCHORED` or
   `UNANCHORED`. A run that is not `ANCHORED` must not be reported as `VERIFIED`.
4. **Battle bridge (WP-18):** require `ANCHORED`, or a recorded `UNANCHORED` limitation,
   before a strategy state is frozen from a confirmation.
5. **CLI (WP-20):** no verb was added. The module is a library.

## Limitations

- HMAC is symmetric. The trust file is owner-controlled data, not an identity provider.
- The anchor covers the run root at the moment of sealing. Artifacts written later are
  `CONTENT_CHANGED`; a new acceptance needs a new anchor directory.
- `summary_sha256` is optional so a torn run can still be anchored. A completed run should
  supply it.
- `journal_head_sha256` is supplied by the caller. This module does not read or verify the
  programme journal; that is WP-01's contract.
- The module has no lock. Two concurrent seals to the same directory make one fail with
  `ANCHOR_EXISTS`; they cannot silently overwrite.
- `verify_anchor` trusts the filesystem for the key and trust paths. A compromised
  filesystem can replace both; that is outside this module's boundary.
