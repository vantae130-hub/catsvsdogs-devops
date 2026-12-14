#!/usr/bin/env bash
# Puts the dashboard JSON in a ConfigMap. The label makes Grafana load it automatically.
kubectl create configmap catsvsdogs-dashboard -n monitoring \
  --from-file=monitoring/grafana-dashboard.json --dry-run=client -o yaml \
  | kubectl label --local -f - grafana_dashboard=1 -o yaml \
  | kubectl apply -f -
