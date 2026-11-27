import os
import json
import time
import uuid
import logging
import urllib.request

from fastapi import FastAPI, HTTPException
import uvicorn

app = FastAPI()
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("hs2")

HEC_URL = os.getenv("SPLUNK_HEC_URL")      # e.g. http://splunk:8088/services/collector/event
HEC_TOKEN = os.getenv("SPLUNK_HEC_TOKEN")
ENV = os.getenv("ENVIRONMENT", "local")
STEPS = ["read_case", "pick_skill", "get_facts", "run_rules", "reply"]


def send(event: dict) -> None:
    """Write one structured event to the app log and, if configured, to Splunk HEC."""
    event.update({"env": ENV, "service": "hs2-api"})
    log.info(json.dumps(event))
    if not (HEC_URL and HEC_TOKEN):
        return
    body = json.dumps({"event": event, "sourcetype": "_json", "index": "hs2"}).encode()
    req = urllib.request.Request(
        HEC_URL, data=body, headers={"Authorization": f"Splunk {HEC_TOKEN}"}
    )
    try:
        urllib.request.urlopen(req, timeout=2)
    except Exception as e:  # pragma: no cover
        log.warning(f"splunk send failed: {e}")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/cases/{case_id}/run")
def run_case(case_id: str, fail_at: str = ""):
    trace_id = uuid.uuid4().hex[:8]
    for step in STEPS:
        start = time.time()
        if step == fail_at:
            send({"case_id": case_id, "trace_id": trace_id, "step": step,
                  "status": "error", "error": "simulated failure"})
            raise HTTPException(status_code=500, detail=f"failed at {step}")
        time.sleep(0.05)
        send({"case_id": case_id, "trace_id": trace_id, "step": step, "status": "ok",
              "duration_ms": round((time.time() - start) * 1000)})
    return {"case_id": case_id, "trace_id": trace_id, "result": "done"}


if __name__ == "__main__":  # pragma: no cover
    uvicorn.run(app, host="0.0.0.0", port=8001)