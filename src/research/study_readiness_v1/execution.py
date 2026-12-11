"""Execute one verified Level A packet as a local descriptive reconstruction.

This is the consuming path that was missing: an approval is verified first, then
the packet's declared construction is evaluated from its own measurement rows.
It performs no network request, no model call, no spend and no acquisition. It
returns a reconstruction and explicitly authorises nothing. A real signed
packet and human review remain external validation.
"""
from __future__ import annotations

from pathlib import Path

from src.research.spec import canonical, digest
from .approval import verify
from .gate import Packet, require, sha

SCHEMA = "LEVEL_A_EXECUTION_RESULT_V001"


def _roots(packet):
    measures = {item["id"]: item for item in packet["measurements"]}
    nodes = {item["id"]: item for item in packet["construction"]}
    seen = {}

    def evaluate(nid):
        if nid in seen:
            return seen[nid]
        require(nid in measures or nid in nodes, f"CONSTRUCTION_UNKNOWN:{nid}")
        if nid in measures:
            item = measures[nid]
            seen[nid] = (item["value"], item["units"], nid)
            return seen[nid]
        node = nodes[nid]
        args = [evaluate(item) for item in node["inputs"]]
        require(args, "CONSTRUCTION: missing inputs")
        op = node["op"]
        if op == "IDENTITY":
            value = args[0][0]
        elif op == "CONVERT":
            value = args[0][0] * node["factor"]
        elif op == "DIFFERENCE":
            value = args[0][0] - args[1][0]
        elif op == "SUM":
            value = sum(arg[0] for arg in args)
        else:
            require(False, f"CONSTRUCTION_OP_UNSUPPORTED:{op}")
        seen[nid] = (value, node["units"], nid)
        return seen[nid]

    pred = evaluate(packet["predictor_root"])
    out = evaluate(packet["outcome_root"])
    return pred, out, measures


def run(packet_path, approval_path, signature_path, out, *, trust_path=None, mode=None):
    """Verify the signed approval, then write one local reconstruction.

    The output is outside the packet and created exclusively, so a second
    execution cannot overwrite the first. Nothing in the result is an
    authorisation, recommendation or market claim.
    """
    approval = verify(packet_path, approval_path, signature_path,
                      trust_path=trust_path, mode=mode)
    require(approval.get("ready"), f"APPROVAL_BLOCKED:{approval.get('blocker')}")
    require(approval.get("fixture") == "SYNTHETIC",
            "LEVEL_A_EXECUTION_SYNTHETIC_FIXTURE_ONLY")
    packet = Packet(packet_path)
    payload = packet.check()
    scope = packet.p["owner_scope"]
    require(scope["action"] == "LOCAL_LEVEL_A_ANALYSIS"
            and scope["network_requests"] == 0 and scope["model_calls"] == 0
            and scope["spend"] == 0, "OWNER_SCOPE_INVALID")
    pred, outcome, measures = _roots(packet.p)
    output = Path(out).resolve()
    require(not output.is_relative_to(packet.root), "OUTPUT: must be outside packet")
    output.parent.mkdir(parents=True, exist_ok=True)
    result = {
        "schema": SCHEMA,
        "status": "EXECUTED_LOCAL_RECONSTRUCTION",
        "fixture": approval["fixture"],
        "packet_sha256": sha(packet.manifest_raw),
        "approval": {"status": approval["status"],
                     "design_sha256": approval["design_sha256"],
                     "scope_sha256": approval["scope_sha256"],
                     "signature_verified": approval["signature_verified"],
                     "human_identity_authenticated": False},
        "design_sha256": payload["design_sha256"],
        "owner_scope_sha256": payload["owner_scope_sha256"],
        "predictor": {"root": packet.p["predictor_root"], "value": pred[0], "units": pred[1]},
        "outcome": {"root": packet.p["outcome_root"], "value": outcome[0], "units": outcome[1]},
        "measurements": [{"id": item["id"], "value": item["value"], "units": item["units"],
                          "nature": item["nature"], "source_id": item["source_id"],
                          "period": item["period"]} for item in packet.p["measurements"]],
        "analysis": {"kind": "DESCRIPTIVE_RECONSTRUCTION", "estimator": "NONE",
                     "inference": "NONE", "claim": "RETROSPECTIVE_ECONOMIC_ONLY",
                     "causal_claim": False, "actionable_claim": False},
        "resources": {"network_requests": 0, "model_calls": 0, "spend": 0,
                      "acquisition": False},
        "authorises": [],
    }
    raw = canonical(result) + b"\n"
    try:
        with output.open("xb") as handle:
            handle.write(raw)
    except FileExistsError:
        require(False, "OUTPUT_EXISTS")
    return {"status": "EXECUTED", "output": str(output), "sha256": sha(raw),
            "predictor": result["predictor"], "outcome": result["outcome"],
            "authorises": [], "digest": digest(result)}
