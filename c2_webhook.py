import requests
import queue
import threading
from typing import Dict, Any

DEFAULT_C2_URL = "http://localhost:5000/api/incidents"
_alert_queue = queue.Queue(maxsize=100)

def _webhook_worker():
    while True:
        item = _alert_queue.get()
        c2_url = item.get("url", DEFAULT_C2_URL)
        data = item.get("data")
        try:
            requests.post(c2_url, json=data, timeout=2.0)
        except Exception as e:
            # Fails silently at edge; SQLite retains local ground truth
            pass
        finally:
            _alert_queue.task_done()

_worker_thread = threading.Thread(target=_webhook_worker, daemon=True)
_worker_thread.start()

def forward_breach_alert(incident_data: Dict[str, Any], c2_url: str = DEFAULT_C2_URL) -> bool:
    try:
        _alert_queue.put_nowait({"url": c2_url, "data": incident_data})
        return True
    except queue.Full:
        return False