"""Run the exam scenarios against a live local API and save observed responses."""
import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


CASES = [
    {"id": "analysis", "message": "Analiza esta reseña y recomienda una acción de atención al cliente.", "review": "El producto llegó roto y no funciona."},
    {"id": "concept", "message": "¿Qué significa la confianza del clasificador?", "review": None},
    {"id": "clarification", "message": "Quiero analizar una reseña.", "review": None},
    {"id": "out_of_scope", "message": "¿Cuál es el clima de hoy?", "review": None},
]


def get_json(url):
    with urlopen(url, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def post_json(url, payload):
    request = Request(url, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                      headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=180) as response:
        return json.loads(response.read().decode("utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/agent-evidence"))
    args = parser.parse_args()
    base = args.base_url.rstrip("/")
    try:
        health = get_json(base + "/api/v1/health")
        if not health.get("model_loaded"):
            raise RuntimeError("El API respondió, pero el clasificador no está cargado.")
        observed = []
        for case in CASES:
            response = post_json(base + "/api/v1/agent", {k: case[k] for k in ("message", "review")})
            item = {"case_id": case["id"], "request": case, "response": response}
            if case["id"] == "analysis":
                direct = post_json(base + "/api/v1/predict", {"text": case["review"]})
                item["direct_prediction"] = direct
                item["prediction_matches_original_endpoint"] = response.get("prediction") == direct
                if not item["prediction_matches_original_endpoint"]:
                    raise RuntimeError("La predicción del agente no coincide con /api/v1/predict.")
            observed.append(item)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        target = args.output_dir / f"agent-evidence-{stamp}.json"
        payload = {"evidence_type": "observed_live_api", "captured_at": datetime.now(timezone.utc).isoformat(),
                   "base_url": base, "health": health, "cases": observed}
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if os.name != "nt":
            target.chmod(0o600)
        print(f"Evidencia observada guardada en: {target}")
    except (URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        parser.error(f"No se generó evidencia: {exc}")


if __name__ == "__main__":
    main()
