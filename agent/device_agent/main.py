"""Safe opt-in agent: it only registers/heartbeats. Command polling is intentionally absent.
Add approved commands only after an authenticated server-side command queue is implemented.
"""
import json, platform, sys, time
from pathlib import Path
import httpx

CONFIG_PATH = Path(sys.argv[1] if len(sys.argv) > 1 else "config.json")
TOKEN_PATH = CONFIG_PATH.with_suffix(".token")

def load_config(): return json.loads(CONFIG_PATH.read_text())

def register(client, cfg):
    response = client.post(f"{cfg['server_url'].rstrip('/')}/api/devices/register", headers={"X-API-Key": cfg["api_key"]}, json={
        "id": cfg["device_id"], "name": cfg["device_name"], "operating_system": platform.platform(),
        "capabilities": cfg.get("capabilities", []), "agent_version": "0.1.0"})
    response.raise_for_status(); TOKEN_PATH.write_text(response.json()["device_token"]); return response.json()

def main():
    cfg = load_config()
    with httpx.Client(timeout=10) as client:
        if TOKEN_PATH.exists():
            interval = cfg.get("heartbeat_seconds", 60)
        else:
            try:
                interval = register(client, cfg)["heartbeat_seconds"]
            except httpx.HTTPError as err:
                print(f"Registration failed: {err}"); return
        while True:
            try:
                token = TOKEN_PATH.read_text().strip()
                client.post(f"{cfg['server_url'].rstrip('/')}/api/devices/heartbeat", headers={"X-Device-Token": token}, json={"id": cfg["device_id"]}).raise_for_status()
            except httpx.HTTPError as err:
                print(f"Heartbeat failed (will retry): {err}")
            time.sleep(interval)

if __name__ == "__main__": main()
