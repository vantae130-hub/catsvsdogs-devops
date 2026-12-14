"""Shows each Pod's CPU use (% of limit) and throttling between two Unix times, from Prometheus."""
import json, sys, time, urllib.parse, urllib.request

start, end = sys.argv[1], sys.argv[2]
SEL = 'namespace="catsvsdogs", container="catsvsdogs"'
QUERIES = {
    "CPU % of limit": f'100 * sum by (pod) (rate(container_cpu_usage_seconds_total{{{SEL}}}[1m])) / 0.25',
    "% of periods throttled": f'100 * sum by (pod) (rate(container_cpu_cfs_throttled_periods_total{{{SEL}}}[1m])) / sum by (pod) (rate(container_cpu_cfs_periods_total{{{SEL}}}[1m]))',
}
for title, q in QUERIES.items():
    url = "http://localhost:9090/api/v1/query_range?" + urllib.parse.urlencode({"query": q, "start": start, "end": end, "step": "15"})
    print(title)
    for s in json.load(urllib.request.urlopen(url))["data"]["result"]:
        print(" ", s["metric"]["pod"][-5:], " ".join(f"{float(v):.0f}" for _, v in s["values"]))
