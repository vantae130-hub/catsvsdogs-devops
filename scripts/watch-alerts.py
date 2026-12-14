"""Prints every alert state change in Prometheus with its time.
Usage: python scripts/watch-alerts.py <seconds>   (needs a port-forward to Prometheus on 9090)"""
import json, sys, time, urllib.request

end, last = time.time() + int(sys.argv[1]), {}
while time.time() < end:
    try:
        data = json.load(urllib.request.urlopen("http://localhost:9090/api/v1/alerts", timeout=5))
    except OSError:
        time.sleep(2); continue
    now = {(a["labels"]["alertname"], a["labels"].get("pod", "")): a["state"] for a in data["data"]["alerts"]}
    for key in sorted(set(now) | set(last)):
        if now.get(key) != last.get(key):
            print(time.strftime("%H:%M:%S"), *key, "->", now.get(key, "resolved"), flush=True)
    last = now
    time.sleep(3)
