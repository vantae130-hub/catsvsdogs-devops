# catsvsdogs-devops

Cats vs Dogs voting app on Kubernetes (MCA523-5 DevOps, Questions 1 and 2).
Sharon Mathew | 2547247

| Folder | Contents |
|---|---|
| `app/` | Node.js app, tests, Dockerfile, Job and CronJob scripts |
| `k8s/` | Deployment, Services, Job, CronJob, ConfigMap, Secret example |
| `helm/catsvsdogs/` | Helm chart |
| `.github/workflows/ci-cd.yml` | Build, Test, Publish, Deploy pipeline |
| `monitoring/` | Prometheus, Alertmanager and Grafana configuration |
| `scripts/` | Evidence capture and helper scripts |
| `evidence/`, `screenshots/` | Captured output and screenshots |
| `report/` | Report builder and report |

## Run

    kind create cluster --config scripts/kind-ete.yaml
    kubectl apply -f k8s/namespace.yaml -f k8s/deployment.yaml -f k8s/service.yaml

Open http://localhost:30090

## Rebuild the report

    python report/build_report.py

Close the Word document first.
