# WP-02 — Run anchor

**Status:** `IMPLEMENTED_TESTED`. **Branch:** `development/v1-implementation`.
**Findings addressed:** S13-F01 and the anchor half of C3-F01.

**Claim boundary.** Synthetic run trees and fixture keys only. No provider,
credential, real dataset or market claim. Every anchor and verdict carries
`authorises: []`.

## What exists

`src/research/lab_v1/anchor.py`:

- `build_manifest(run_root, ...)` walks every regular file under the run root,
  refuses symlinks and junctions, sorts by POSIX path, refuses a casefold
  collision, and records `{path, sha256, kind}` for each file.
- `manifest_root(manifest)` is the SHA-256 of the canonical manifest bytes. The
  manifest has no self-referential field.
- `seal(run_root, out_dir, ...)` writes `root_manifest.json` and `anchor.json`
  **outside** the run root. The anchor binds `run_id`, `plan_sha256`,
  `programme_id`, `attempts`, `artifact_root`, `journal_head_sha256`,
  `root_sha256`, signer fingerprint, owner and status.
- `verify_anchor(manifest_path, anchor_path, ...)` recomputes the file hashes,
  the manifest root and the signature. It returns one verdict with three
  separate flags:

| Flag | Meaning |
| --- | --- |
| `content_matches` | Every file under the run root matches the manifest, in both directions. |
| `chain_consistent` | The stored manifest hashes to the root the anchor names. |
| `authentic` | The Ed25519 signature verifies with a key the owner trust file names. |

Status is `ANCHORED` only when all three are true. A self-consistent chain without
a key returns `UNANCHORED` with `authentic: false`. It never returns `VERIFIED`.

Other verdicts: `CONTENT_CHANGED`, `ANCHOR_ROOT_CHANGED`,
`ANCHOR_SIGNATURE_INVALID`, `ANCHOR_MISMATCH` (replay against a different run,
plan or programme).

Refusals: `ANCHOR_KEY_MISSING`, `ANCHOR_TRUST_MISSING`, `ANCHOR_PATH_ESCAPE`,
`ANCHOR_INSIDE_ROOT`, `ANCHOR_EXISTS`, `ANCHOR_SCHEMA`, `ANCHOR_MANIFEST`,
`ANCHOR_READ`, `ANCHOR_ROOT_MISSING`, `ANCHOR_WRITE`.

## Signature form

`src/research/lab_v1/ed25519.py` is a pure-Python RFC 8032 implementation:
`public_key(seed)`, `sign(seed, message)` and `verify(public_key, message,
signature)`. The key file is a 32-byte seed. The trust file maps the SHA-256 of
the **derived public key** to an owner name:

```json
{"schema": "RUN_ANCHOR_TRUST_V001",
 "keys": {"<sha256 of public key>": {"owner": "Owner Name"}}}
```

The RFC 8032 test vector 1 passes (public key, empty-message signature and
verification). `tests/test_run_anchor_v1.py` uses fixture seeds and proves:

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

```text
python -s -m unittest tests.test_run_anchor_v1 -v
Ran 20 tests in 1.447s
OK
```

## Wiring

1. `lab_v1/driver.py` seals one anchor beside every run after it writes
   `summary.json` and `report.md`. If `rules.anchor` declares `key_path`,
   `trust_path`, `checkout_root` or `trust_owner`, they are passed through.
   Without a key the anchor is `UNANCHORED`; a seal failure refuses the run.
2. `campaign.status` reads `rules.anchor` from the approved plan. It passes the
   key, trust file and checkout root to verification, refuses
   `ANCHOR_CONTENT_CHANGED`, `ANCHOR_ROOT_CHANGED` or a missing signed anchor,
   and reports `anchor: ANCHORED | UNANCHORED | MISSING`. A declared key makes
   the anchor mandatory. Legacy trees with no key stay readable and report
   `MISSING`; they are never described as authenticated.
3. `tools/interrupted_recovery.py` verifies the resumed run's anchor as part of
   recovery acceptance.

## Limitations

- Ed25519 is pure Python and not constant-time; it protects local integrity, not
  a hostile co-resident process. A native or hardware key would be stronger.
- A signature proves possession of a key, not human identity. The trust file is
  owner-controlled data, not an identity provider.
- The anchor covers the run root at the moment of sealing. Artifacts written later
  are `CONTENT_CHANGED`; a new acceptance needs a new anchor directory.
- `journal_head_sha256` is supplied by the caller. This module does not read or
  verify the programme journal; that is WP-01's contract.
- The module has no lock. Two concurrent seals to the same directory make one
  fail with `ANCHOR_EXISTS`; they cannot silently overwrite.
- `verify_anchor` trusts the filesystem for the key and trust paths. A
  compromised filesystem can replace both; that is outside this boundary.
