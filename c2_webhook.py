"""
c2_webhook.py
Mock C2 Webhook Alert Forwarder.
Uses Python `requests` library to dispatch real-time border breach incidents
to a Command & Control (C2) webhook or REST API endpoint.
"""

from typing import Dict, Any, Optional
import requests
import json


DEFAULT_C2_URL = "http://localhost:5000/api/incidents"


def forward_breach_alert(
    incident_data: Dict[str, Any],
    c2_url: str = DEFAULT_C2_URL,
    timeout: float = 3.0
) -> bool:
    """
    Forward an incident alert to the C2 Command & Control center via HTTP POST webhook.
    Returns True if successfully acknowledged by C2, False otherwise.
    """
    try:
        headers = {"Content-Type": "application/json"}
        response = requests.post(c2_url, json=incident_data, headers=headers, timeout=timeout)
        if response.status_code in (200, 201):
            print(f"[C2 Webhook] Successfully forwarded alert to {c2_url} (HTTP {response.status_code})")
            return True
        else:
            print(f"[C2 Webhook] C2 returned status {response.status_code}: {response.text[:100]}")
            return False
    except requests.exceptions.RequestException as e:
        print(f"[C2 Webhook] Note: C2 server unreachable at {c2_url} ({e.__class__.__name__}). Storing locally in SQLite.")
        return False


if __name__ == "__main__":
    sample_alert = {
        "cameraId": "CAM-ALPHA-01",
        "type": "TRIPWIRE_BREACH",
        "severity": "CRITICAL",
        "trackId": 99,
        "className": "person",
        "zone": "Restricted Bollard Line",
        "snapshotPath": "alerts_snapshots/sample.jpg"
    }
    forward_breach_alert(sample_alert)
