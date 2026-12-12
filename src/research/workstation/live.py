"""Live provider settings and real-dataset campaign assembly for Forgehall.

This module is the bridge between the workstation and the components that
already do the work:

* ``intelligence_v1.provider_registry_v2`` owns the model registry, routing
  schema, ``ProviderSet``, spend ledger and reply parser;
* ``intelligence_v1.operational`` owns the Scout objective, lanes, criticism and
  handoff;
* ``lab_v1.init`` owns the three-stage plan, the specs and the campaign check;
* ``lab_v1.dataset`` owns manifest verification.

Nothing here invents a second conductor, a second budget or a second verification
rule. A live Scout uses ``ProviderSet`` with the real spend ledger. A real-data
campaign is scaffolded by ``lab_v1.init`` and checked by ``campaign.check``.

The key rule: only a credential *variable name* is stored. The value is read at
dispatch by ``http_transport`` and is never returned to the browser, written to
the workspace, or put in an error.
"""
from __future__ import annotations

import csv
import json
import os
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

from src.research.artifact_v1 import read_json
from src.research.intelligence_v1 import operational as op
from src.research.intelligence_v1 import provider_budget_v2 as budget
from src.research.intelligence_v1 import provider_registry_v2 as registry
from src.research.intelligence_v1.http_transport import HTTPTransport
from src.research.lab_v1 import dataset as D
from src.research.lab_v1 import init as LAB_INIT
from src.research.spec import digest

from . import WorkstationError, need

PROVIDER_SCHEMA = "FORGEHALL_PROVIDER_V001"
DATASETS_SCHEMA = "FORGEHALL_DATASETS_V001"
REVIEW_SCHEMA = "FORGEHALL_LIVE_REVIEW_V001"
LIVE_FIXTURE = "LIVE"
SUPPORTED = ("ANTHROPIC_MESSAGES", "OPENAI_RESPONSES")
LANE = "FORGE_MEASURE"
CALLS_FOR_LANE = 6
SECRET_FIELDS = ("api_key", "apikey", "key", "secret", "token", "password",
                 "credential", "authorization")
DEFAULT_CEILINGS = {"max_calls": CALLS_FOR_LANE, "max_tokens": 200_000,
                    "max_usd": "2.00", "max_retries": 0, "timeout_s": 180}


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    temp = path.with_name(f".{path.name}.{uuid.uuid4().hex[:8]}.tmp")
    temp.write_bytes(raw)
    os.replace(temp, path)


def _provider_path(root):
    return Path(root).resolve().parent / "forgehall" / "provider.json"


def _datasets_path(root):
    return Path(root).resolve().parent / "datasets.json"


def _text(value, where, limit=400):
    need(isinstance(value, str) and value.strip(), f"{where}_REQUIRED")
    need(len(value.strip()) <= limit, f"{where}_TOO_LONG")
    return value.strip()


# ---------------------------------------------------------------------------
# Registry and provider configuration
# ---------------------------------------------------------------------------
def models():
    """The active, priced models this transport can actually speak to."""
    rows = []
    for model_id, entry in sorted(registry.MODELS.items()):
        if entry.get("status") != "ACTIVE" or entry.get("price_state") != "VERIFIED":
            continue
        adapters = [item for item in entry.get("adapters", []) if item in SUPPORTED]
        if not adapters:
            continue
        rows.append({"model_id": model_id, "provider": entry["provider"],
                     "adapters": adapters, "context_tokens": entry["context_tokens"],
                     "max_output_tokens": entry["max_output_tokens"],
                     "reasoning_values": list(entry["reasoning_values"]),
                     "default_reasoning": entry["default_reasoning"],
                     "price_input_usd_per_mtok": entry["price_input_usd_per_mtok"],
                     "price_output_usd_per_mtok": entry["price_output_usd_per_mtok"],
                     "verified_at": entry["verified_at"]})
    need(rows, "PROVIDER_MODELS_EMPTY")
    return rows


def _ceiling(value, config_entry):
    raw = {**(config_entry or {}), **(value or {})}
    calls = raw.get("max_calls")
    need(type(calls) is int and 1 <= calls <= 100, "PROVIDER_MAX_CALLS")
    tokens = raw.get("max_tokens")
    need(type(tokens) is int and 1 <= tokens <= 1_000_000_000, "PROVIDER_MAX_TOKENS")
    amount = str(raw.get("max_usd", "")).strip()
    try:
        number = float(amount)
    except (TypeError, ValueError) as error:
        raise WorkstationError("PROVIDER_MAX_USD") from error
    need(number > 0 and number <= 10_000, "PROVIDER_MAX_USD")
    retries = raw.get("max_retries", 0)
    need(type(retries) is int and 0 <= retries <= 2, "PROVIDER_MAX_RETRIES")
    timeout = raw.get("timeout_s", 120)
    need(type(timeout) in (int, float) and 1 <= timeout <= 3600, "PROVIDER_TIMEOUT")
    return {"max_calls": calls, "max_tokens": tokens, "max_usd": f"{number:.6f}",
            "max_retries": retries, "timeout_s": float(timeout)}


def validate_config(value):
    """Validate one provider setting. No secret, URL credential or fallback."""
    need(isinstance(value, dict), "PROVIDER_OBJECT")
    leaked = sorted(set(value) & set(SECRET_FIELDS))
    if leaked:
        raise WorkstationError(f"PROVIDER_SECRET_FIELD:{leaked[0]}: only the "
                               "environment variable name is stored")
    for key, item in value.items():
        if key == "credential_env":
            continue
        if isinstance(item, str) and any(word in key.lower() for word in SECRET_FIELDS):
            raise WorkstationError(f"PROVIDER_SECRET_FIELD:{key}")
    adapter = str(value.get("adapter") or "").strip()
    need(adapter in SUPPORTED, "PROVIDER_ADAPTER")
    model_id = str(value.get("model_id") or "").strip()
    from src.research.intelligence_v1 import IntelligenceError
    try:
        entry = registry.model(model_id)
    except IntelligenceError as error:
        raise WorkstationError(str(error)) from error
    need(entry["status"] == "ACTIVE", f"PROVIDER_MODEL_{entry['status']}")
    need(entry["price_state"] == "VERIFIED", "PROVIDER_PRICE_UNVERIFIED")
    need(adapter in entry["adapters"], "PROVIDER_ADAPTER_MODEL")
    reasoning = value.get("reasoning", entry["default_reasoning"])
    need(reasoning in entry["reasoning_values"], "PROVIDER_REASONING")
    max_output = value.get("max_output_tokens", 4096)
    need(type(max_output) is int and 1 <= max_output <= entry["max_output_tokens"],
         "PROVIDER_MAX_OUTPUT")
    env = _text(value.get("credential_env"), "PROVIDER_CREDENTIAL_ENV", 80)
    need(env.upper() == env and env.isidentifier(), "PROVIDER_CREDENTIAL_ENV")
    endpoint = value.get("endpoint")
    if endpoint is not None:
        endpoint = _text(endpoint, "PROVIDER_ENDPOINT", 500)
        from src.research.intelligence_v1.http_transport import endpoint as check
        try:
            endpoint = check(adapter, endpoint,
                             openai_mode=value.get("openai_mode", "responses"))
        except ValueError as error:
            raise WorkstationError(str(error)) from error
    mode = value.get("openai_mode", "responses")
    need(mode in ("responses", "chat"), "PROVIDER_OPENAI_MODE")
    ceilings = _ceiling(value.get("ceilings") or {}, {})
    body = {"schema": PROVIDER_SCHEMA, "adapter": adapter, "model_id": model_id,
            "provider": entry["provider"], "reasoning": reasoning,
            "max_output_tokens": max_output, "credential_env": env,
            "endpoint": endpoint, "openai_mode": mode, "ceilings": ceilings,
            "price_verified_at": entry["verified_at"],
            "updated_at": value.get("updated_at") or _now(),
            "note": "Only the environment variable name is stored; its value is never "
                    "sent to this workstation.",
            "authorises": []}
    body["config_sha256"] = digest(body)
    return body


def load(root, *, required=False):
    path = _provider_path(root)
    if not path.is_file():
        need(not required, "PROVIDER_NOT_CONFIGURED")
        return None
    value = read_json(path)
    need(isinstance(value, dict) and value.get("schema") == PROVIDER_SCHEMA,
         "PROVIDER_CONFIG_SCHEMA")
    verified = validate_config(value)
    need(verified["config_sha256"] == value.get("config_sha256"),
         "PROVIDER_CONFIG_CHANGED")
    return verified


def save(root, value):
    config = validate_config(value)
    _write(_provider_path(root), config)
    return describe(root)


def key_present(config):
    if not config:
        return False
    value = os.environ.get(config.get("credential_env") or "")
    return isinstance(value, str) and bool(value.strip())


def describe(root):
    config = load(root) if _provider_path(root).is_file() else None
    return {"schema": PROVIDER_SCHEMA, "configured": config is not None,
            "current": (None if config is None else {**config,
                                                     "key_present": key_present(config)}),
            "models": models(), "adapters": list(SUPPORTED),
            "lane": LANE, "calls": CALLS_FOR_LANE,
            "defaults": dict(DEFAULT_CEILINGS), "authorises": []}


def routing(config, *, owner, programme_id, ledger_path, ceilings=None):
    """One declared route for every role Scout may call. No fallback."""
    need(config is not None, "PROVIDER_NOT_CONFIGURED")
    ceilings = _ceiling(ceilings or config.get("ceilings") or {}, {})
    route = {"adapter": config["adapter"], "model_id": config["model_id"],
             "reasoning": config["reasoning"],
             "max_output_tokens": config["max_output_tokens"],
             "response_json": True}
    body = {"schema": registry.ROUTING_SCHEMA, "owner": owner,
            "programme_id": programme_id, "fixture": False,
            "routes": {role: dict(route) for role in
                       ("GENERATION", "MEASUREMENT", "CRITIC", "REFINEMENT")},
            "ledger_path": str(Path(ledger_path).resolve()),
            "credential_envs": {config["adapter"]: config["credential_env"]},
            "ceilings": ceilings,
            "note": "Forgehall live Scout: one owner route, one ledger, no fallback."}
    return registry.routing(body)


def transport(config, *, record_dir=None, open_url=None):
    endpoints = ({config["adapter"]: config["endpoint"]}
                 if config.get("endpoint") else None)
    return HTTPTransport({config["adapter"]: config["credential_env"]},
                         endpoints=endpoints, open_url=open_url,
                         record_dir=record_dir,
                         openai_mode=config.get("openai_mode", "responses"))


# ---------------------------------------------------------------------------
# Live Scout
# ---------------------------------------------------------------------------
def _cards(result, out):
    refined = result.get("refinement") or {}
    if refined.get("path"):
        value = read_json(Path(refined["path"]))
        return [row["card"] for row in value["cards"]]
    batch = read_json(Path(out) / "batch" / "batch.json")
    return list(batch.get("cards") or [])


def _responses(result, out):
    refined = result.get("refinement") or {}
    if not refined.get("path"):
        return []
    value = read_json(Path(refined["path"]))
    cards = value.get("cards") or []
    return list((cards[0].get("responses") if cards else []) or [])


def _dataset_cutoff(root):
    """Earliest verified dataset end, or UNKNOWN when no dataset is registered.

    The earliest end is conservative across the catalogue: a hypothesis cannot
    silently receive a later information boundary from a second dataset. The
    model's own training cutoff remains a separate, often unknown, exposure.
    """
    ends = []
    for item in datasets(root)["items"]:
        if item.get("status") != "VERIFIED":
            continue
        end = (item.get("range") or {}).get("end")
        if isinstance(end, str) and end:
            ends.append(end)
    return (min(ends), "MIN_VERIFIED_DATASET_END") if ends else ("UNKNOWN", "NO_VERIFIED_DATASET")


def run_scout(root, objective, *, config=None, workspace_root=None, ceilings=None,
              catalogue=None, transport_override=None, open_url=None,
              knowledge_cutoff=None):
    """Run one live Scout batch and return its recorded review.

    ``transport_override`` is an injected transport for tests. A live run without
    it needs the named environment variable; a missing key refuses before the
    first reservation.
    """
    root = Path(root)
    config = config or load(workspace_root or root, required=True)
    ceilings = _ceiling(ceilings or config.get("ceilings") or {}, {})
    need(ceilings["max_calls"] >= CALLS_FOR_LANE,
         f"PROVIDER_CALL_CEILING: lane {LANE} needs {CALLS_FOR_LANE} calls")
    if transport_override is None:
        need(key_present(config),
             f"PROVIDER_KEY_MISSING:{config['credential_env']}: set the variable in "
             "the engine process; the workstation never receives it")
    words = (catalogue or _catalogue_from_datasets(workspace_root or root))
    need(words, "LIVE_SCOUT_CATALOGUE: register a verified dataset or pass a catalogue")
    if knowledge_cutoff is None:
        knowledge_cutoff, cutoff_basis = _dataset_cutoff(workspace_root or root)
    else:
        cutoff_basis = "OWNER_DECLARED"
    knowledge_cutoff = _text(knowledge_cutoff, "LIVE_KNOWLEDGE_CUTOFF", 40)
    session = op.objective(
        objective["question"],
        campaign={"campaign_id": objective["objective_id"], "family": "live",
                  "budget": {"max_experiments": 8, "max_stage_runs": 120}},
        catalogue=words, tags=["live", "forgehall"],
        knowledge_cutoff=knowledge_cutoff)
    ledger = budget.SpendLedger(root / "spend.jsonl",
                                programme_id=objective["objective_id"])
    routing_value = routing(config, owner=objective["owner"],
                            programme_id=objective["objective_id"],
                            ledger_path=ledger.path, ceilings=ceilings)
    provider = registry.ProviderSet(
        routing_value,
        transport=(transport_override or transport(
            config, record_dir=root / "replies", open_url=open_url)),
        ledger=ledger)
    attempt = root / "generation"
    number = 2
    while attempt.exists():
        attempt = root / f"generation-{number}"
        number += 1
    try:
        result = op.run(session, LANE, provider, attempt, authorised=True)
    finally:
        audit = root / "audit.json"
        number = 2
        while audit.exists():
            audit = root / f"audit-{number}.json"
            number += 1
        provider.audit(audit)
    cards = _cards(result, attempt)
    batch = read_json(attempt / "batch" / "batch.json")
    receipt = ledger.verify()
    review = {
        "schema": REVIEW_SCHEMA, "objective_id": objective["objective_id"],
        "question": objective["question"], "owner": objective["owner"],
        "lane": LANE, "fixture": LIVE_FIXTURE,
        "objective_sha256": session["objective_sha256"],
        "knowledge_cutoff": knowledge_cutoff, "knowledge_cutoff_basis": cutoff_basis,
        "model_training_cutoff": "UNKNOWN",
        "cards": cards, "cards_original": result.get("cards"),
        "revision_lineage": result.get("revision_lineage"),
        "ideas": batch.get("ideas") or [],
        "rejected": list(batch.get("rejected") or []),
        "findings": list((result.get("critique") or {}).get("findings") or []),
        "responses": _responses(result, attempt),
        "calls": [row["role"] for row in provider.records],
        "limit": ceilings["max_calls"], "receipt": receipt,
        "provider": {"adapter": config["adapter"], "model_id": config["model_id"],
                     "reasoning": config["reasoning"],
                     "model_returned": next((row["model_returned"] for row in
                                             provider.records if row.get("status") == "OK"),
                                            None),
                     "prompt_sha256": next((row["prompt_sha256"] for row in
                                            provider.records if row.get("status") == "OK"),
                                           None)},
        "usage": provider.usage(), "memory": result.get("memory"),
        "prior": None, "comparison": None,
        "note": "Live Scout over the owner's configured route. A proposal is not a "
                "result, an approval or a market claim.",
        "authorises": [],
    }
    review["review_sha256"] = digest(review)
    return review


def _catalogue_from_datasets(root):
    rows = []
    for item in datasets(root)["items"]:
        if item.get("status") != "VERIFIED":
            continue
        columns = item.get("columns") or []
        rows.append({"source": item["dataset_id"], "access": "ACCESSIBLE",
                     "fields": columns,
                     "note": f"Verified {item['fixture']} dataset {item['sha256'][:16]}."})
    return rows


# ---------------------------------------------------------------------------
# Dataset registry
# ---------------------------------------------------------------------------
def _empty_registry():
    return {"schema": DATASETS_SCHEMA, "items": [], "authorises": []}


def _load_registry(root):
    path = _datasets_path(root)
    if not path.is_file():
        return _empty_registry()
    value = read_json(path)
    need(isinstance(value, dict) and value.get("schema") == DATASETS_SCHEMA,
         "DATASETS_SCHEMA")
    need(isinstance(value.get("items"), list), "DATASETS_ITEMS")
    return value


def _panel_columns(manifest_path):
    manifest = read_json(Path(manifest_path))
    panel = Path(manifest_path).parent / manifest["panel"]
    with panel.open("r", encoding="utf-8-sig", newline="") as handle:
        header = next(csv.reader(handle), [])
    return [name for name in header if name]


def _describe_dataset(manifest_path):
    manifest_path = Path(manifest_path).resolve()
    checked = D.verify(manifest_path)
    manifest = read_json(manifest_path)
    return {"manifest": manifest_path.as_posix(), "status": "VERIFIED",
            "dataset_id": manifest.get("dataset_id"), "fixture": manifest.get("fixture"),
            "sha256": checked["sha256"], "range": checked["range"],
            "rows": checked["rows"], "entities": checked["entities"],
            "source": (manifest.get("source") or {}).get("name"),
            "columns": _panel_columns(manifest_path)}


def datasets(root):
    registry_value = _load_registry(root)
    items = []
    for row in registry_value["items"]:
        try:
            item = _describe_dataset(row["manifest"])
            item["added_at"] = row.get("added_at")
            try:
                from src.research.lab_v1 import eligibility
                item["eligibility"] = {
                    purpose: eligibility.evaluate(item["manifest"], purpose)["status"]
                    for purpose in eligibility.PURPOSES}
            except (ValueError, OSError, KeyError, TypeError) as error:
                item["eligibility"] = {"error": str(error)[:200]}
            items.append(item)
        except (ValueError, OSError, KeyError, TypeError) as error:
            items.append({"manifest": row.get("manifest"), "status": "UNVERIFIED",
                          "error": str(error)[:300], "added_at": row.get("added_at")})
    return {"schema": DATASETS_SCHEMA, "items": items, "count": len(items),
            "authorises": []}


def register(root, manifest):
    need(isinstance(manifest, str) and manifest.strip(), "DATASET_MANIFEST_REQUIRED")
    path = Path(manifest).expanduser()
    need(path.is_absolute(), "DATASET_MANIFEST_ABSOLUTE")
    need(path.is_file(), "DATASET_MANIFEST_MISSING")
    path = path.resolve()
    registry_value = _load_registry(root)
    existing = {Path(row["manifest"]).resolve() for row in registry_value["items"]}
    need(path not in existing, "DATASET_ALREADY_REGISTERED")
    item = _describe_dataset(path)
    registry_value["items"].append({"manifest": path.as_posix(), "added_at": _now(),
                                    "sha256": item["sha256"]})
    _write(_datasets_path(root), registry_value)
    return item


def suggest_folds(root, index):
    """Three expanding folds over the verified range. A suggestion, not a policy."""
    listed = datasets(root)["items"]
    need(type(index) is int and 0 <= index < len(listed), "DATASET_INDEX")
    item = listed[index]
    need(item.get("status") == "VERIFIED", "DATASET_UNVERIFIED")
    start = date.fromisoformat(item["range"]["start"])
    end = date.fromisoformat(item["range"]["end"])
    span = (end - start).days
    need(span >= 120, "DATASET_RANGE_TOO_SHORT")
    cuts = [start + (end - start) * share // 100 for share in (50, 65, 80)]
    need(len(set(cuts)) == 3 and cuts[-1] < end, "DATASET_FOLDS")
    from datetime import timedelta
    folds = []
    for index, cut in enumerate(cuts):
        test_start = cut + timedelta(days=1)
        test_end = (cuts[index + 1] if index + 1 < len(cuts) else end)
        folds.append({"train_start": start.isoformat(), "train_end": cut.isoformat(),
                      "test_start": test_start.isoformat(),
                      "test_end": test_end.isoformat()})
    return {"dataset_id": item["dataset_id"], "folds": folds,
            "note": "Suggested expanding folds. The owner must confirm or replace them.",
            "authorises": []}


# ---------------------------------------------------------------------------
# Campaign assembly from reviewed cards on a verified dataset
# ---------------------------------------------------------------------------
def _check_folds(folds, start, end):
    need(isinstance(folds, list) and 2 <= len(folds) <= 8, "FOLDS_REQUIRED")
    previous_end = None
    clean = []
    for index, fold in enumerate(folds):
        need(isinstance(fold, dict), f"FOLD_{index}_OBJECT")
        need(set(fold) == {"train_start", "train_end", "test_start", "test_end"},
             f"FOLD_{index}_FIELDS")
        try:
            values = {key: date.fromisoformat(str(fold[key])) for key in fold}
        except ValueError as error:
            raise WorkstationError(f"FOLD_{index}_DATE") from error
        need(values["train_start"] <= values["train_end"] < values["test_start"]
             <= values["test_end"], f"FOLD_{index}_ORDER")
        need(start <= values["train_start"] and values["test_end"] <= end,
             f"FOLD_{index}_RANGE")
        need(previous_end is None or values["test_start"] > previous_end,
             f"FOLD_{index}_OVERLAP")
        previous_end = values["test_end"]
        clean.append({key: values[key].isoformat() for key in
                      ("train_start", "train_end", "test_start", "test_end")})
    return clean


def compile_campaign(build_dir, objective, build_id, review, dataset_manifest,
                     folds, max_stage_runs):
    """Write one Lab init plan for the reviewed cards and build it.

    The function refuses an unverified dataset, an unknown card field, a fold
    outside the verified range, and any plan that ``init`` or ``campaign.check``
    refuses. It writes no result and runs no stage.
    """
    need(review.get("fixture") == LIVE_FIXTURE, "BUILD_REVIEW_NOT_LIVE")
    need(review.get("objective_id") == objective["objective_id"], "BUILD_REVIEW_OBJECTIVE")
    path = Path(dataset_manifest).expanduser()
    need(path.is_absolute(), "DATASET_MANIFEST_ABSOLUTE")
    need(path.is_file(), "DATASET_MANIFEST_MISSING")
    item = _describe_dataset(path)
    need(item.get("status") == "VERIFIED", "DATASET_UNVERIFIED")
    columns = set(item["columns"])
    start = date.fromisoformat(item["range"]["start"])
    end = date.fromisoformat(item["range"]["end"])
    clean_folds = _check_folds(folds, start, end)
    cards = review.get("cards") or []
    need(cards, "BUILD_NO_REVIEWED_CARDS")
    experiments = []
    for number, card in enumerate(cards, 1):
        predictor = str(card.get("predictor") or "").strip()
        outcome = str(card.get("outcome") or "").strip()
        need(predictor in columns, f"DATASET_FIELD_MISSING:{predictor}")
        need(outcome in columns, f"DATASET_FIELD_MISSING:{outcome}")
        need(predictor.replace("_", "").isalnum(), f"FEATURE_NAME:{predictor}")
        direction = str(card.get("direction") or "POSITIVE").upper()
        need(direction in {"POSITIVE", "NEGATIVE", "TWO_SIDED"}, "CARD_DIRECTION")
        experiments.append({
            "id": f"EXP-{number}", "hypothesis_id": "H-" + digest(card)[:12],
            "family": "LIVE", "comparison_family": "LIVE-Q20",
            "features": [predictor], "predictor": predictor, "signal": predictor,
            "statement": f"The coefficient on {predictor} is {direction.lower()}.",
            "direction": direction, "falsifier": str(card.get("falsifier") or ""),
            "outcome": outcome, "review_tier": "STANDARD",
            "hypothesis": {"mechanism": str(card.get("mechanism")
                                            or card.get("title")
                                            or "Reviewed live card")[:500],
                           "predictor": predictor[:500], "outcome": outcome[:500]}})
    need(type(max_stage_runs) is int and 3 <= max_stage_runs <= 2000,
         "BUILD_MAX_STAGE_RUNS")
    try:
        relative = os.path.relpath(path, build_dir)
    except ValueError as error:
        raise WorkstationError("DATASET_PATH_OTHER_DRIVE: move the workspace beside "
                               "the dataset or copy the verified dataset") from error
    plan = {"schema": LAB_INIT.PLAN_SCHEMA, "campaign_id": build_id,
            "programme": {"root": "programme",
                          "programme_id": objective["objective_id"]},
            "fixture": item["fixture"],
            "dataset": {"manifest": Path(relative).as_posix(),
                        "sha256": item["sha256"]},
            "question": objective["question"], "folds": clean_folds,
            "experiments": experiments,
            "rules": {"max_stage_runs": max_stage_runs},
            "notes": ["Built by Forgehall from a live Scout review and a verified "
                      "dataset. No stage is run by this step."]}
    plan_path = Path(build_dir) / "init.json"
    _write(plan_path, plan)
    Path(build_dir).mkdir(parents=True, exist_ok=True)
    built = LAB_INIT.build(plan_path, Path(build_dir))
    meta = {"fixture": item["fixture"], "dataset_id": item["dataset_id"],
            "dataset_sha256": item["sha256"],
            "dataset_manifest": path.as_posix(),
            "provider": review.get("provider"), "usage": review.get("usage"),
            "cards": len(cards), "plan_sha256": built["plan_sha256"]}
    return meta
