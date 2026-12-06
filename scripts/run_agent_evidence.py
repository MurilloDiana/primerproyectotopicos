"""Evidence for the five exam cases. Run from the repository root."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
CASES = [
    ("CP-01", "Analiza esta reseña y recomienda una acción.", "El producto llegó roto y no funciona.", "analyze", "ok", 2, 1),
    ("CP-02", "¿Qué significa la confianza del clasificador?", None, "concept", "ok", 2, 0),
    ("CP-03", "Quiero analizar una reseña.", None, "clarify", "needs_input", 1, 0),
    ("CP-04", "¿Cuál es el clima de hoy?", None, "out_of_scope", "out_of_scope", 1, 0),
    ("CP-05", "Analiza esta reseña.", "El producto llegó roto.", "analyze", "prediction_error", 1, 1),
]


def request_json(url, payload=None):
    req = Request(url, data=None if payload is None else json.dumps(payload, ensure_ascii=False).encode(),
                  headers={"Content-Type": "application/json"})
    with urlopen(req, timeout=180) as response:
        return json.loads(response.read().decode())


def controlled_failure(payload):
    # Only the classifier is mocked; the LLM uses its actual configured provider.
    sys.path.insert(0, str(ROOT / "backend"))
    from unittest.mock import patch
    from app.schemas.agent import AgentRequest
    from app.services.agent_service import run_agent
    with patch("app.services.model_service.is_model_loaded", return_value=False):
        return run_agent(AgentRequest(**payload)).model_dump(mode="json")


def check(response, expected, direct=None):
    trace = response.get("trace", [])
    metrics = next((e for e in trace if e.get("step") == "metrics"), {})
    patterns = next((e for e in trace if e.get("step") == "patterns"), {})
    complete = set(patterns.get("completed", []))
    attempted = set(patterns.get("executed", []))
    wanted = {"router_specialist"}
    if expected["llm_calls"] == 2:
        wanted.add("prompt_chaining")
    if expected["prediction_calls"]:
        wanted.add("tool_use")
    successful = wanted - ({"tool_use"} if expected["status"] == "prediction_error" else set())
    checks = {
        "route": response.get("route") == expected["route"],
        "status": response.get("status") == expected["status"],
        "message": bool(response.get("message")),
        "run_id": bool(response.get("run_id")),
        "llm_calls": metrics.get("llm_calls") == expected["llm_calls"],
        "prediction_calls": metrics.get("prediction_calls") == expected["prediction_calls"],
        "attempted_patterns": attempted == wanted,
        "completed_patterns": complete == successful,
        "finish": bool(trace) and trace[-1].get("step") == "finish",
        "prediction": (bool(direct) and response.get("prediction") == direct
                       if expected["route"] == "analyze" and expected["status"] == "ok"
                       else response.get("prediction") is None),
    }
    if expected["status"] == "prediction_error":
        checks["prediction_error_trace"] = any(e.get("step") == "error" and e.get("phase") == "prediction" for e in trace)
    return checks


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "artifacts/agent-evidence")
    args = parser.parse_args()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    folder = args.output_dir / stamp
    folder.mkdir(parents=True, exist_ok=False)
    if os.name != "nt":
        folder.chmod(0o700)

    def save(name, value):
        target = folder / name
        target.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if os.name != "nt":
            target.chmod(0o600)

    base = args.base_url.rstrip("/")
    rows = []
    for cid, message, review, route, status, llm_calls, prediction_calls in CASES:
        payload = {"message": message, "review": review}
        expected = dict(route=route, status=status, llm_calls=llm_calls, prediction_calls=prediction_calls)
        item = dict(case_id=cid, captured_at=datetime.now(timezone.utc).isoformat(),
                    evidence_type="real_llm_controlled_classifier_failure" if cid == "CP-05" else "live_api",
                    request=payload, expected=expected)
        try:
            response = controlled_failure(payload) if cid == "CP-05" else request_json(base + "/api/v1/agent", payload)
            item["observed"] = response
            direct = request_json(base + "/api/v1/predict", {"text": review}) if cid == "CP-01" else None
            if direct is not None:
                item["direct_prediction"] = direct
            item["checks"] = check(response, expected, direct)
            item["passed"] = all(item["checks"].values())
        except Exception as exc:
            item["error_type"] = type(exc).__name__
            item["passed"] = False
        save(cid + ".json", item)
        rows.append(item)
        print(cid, "PASS" if item["passed"] else "FAIL")
    save("summary.json", {"passed": sum(r["passed"] for r in rows), "total": len(rows),
                          "cases": [{"id": r["case_id"], "passed": r["passed"]} for r in rows]})
    lines = ["# Matriz de pruebas observadas", "", "| Caso | Entrada | Esperado | Observado | Resultado | Registro |",
             "|---|---|---|---|---|---|"]
    for r in rows:
        obs = r.get("observed", {})
        e = r["expected"]
        lines.append(f"| {r['case_id']} | {r['request']['message']} {r['request']['review'] or ''} | {e['route']} / {e['status']} | {obs.get('route', '-')} / {obs.get('status', r.get('error_type', '-'))} | {'PASS' if r['passed'] else 'FAIL'} | [{r['case_id']}.json]({r['case_id']}.json) |")
    (folder / "matriz_resultados.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Evidencias:", folder)
    return 0 if all(r["passed"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main())
