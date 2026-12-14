# Screenshot checklist

Save each image in `screenshots/` with the exact filename. Take terminal shots in your own
PowerShell window and run this line first, so your identity and the time are visible:

    echo "Sharon Mathew | 2547247 | $(Get-Date)"

| Done | Filename | Task | Must show |
|---|---|---|---|
| [x] | Q3_01_git_setup.png | Q3 Git setup (run inside node-mongo-devops) | user.name, user.email, remote URL, commit log |
| [x] | Q3_02a_pr_open.png | Q3 Pull Request | PR #1 "Open", with checks passed |
| [x] | Q3_02b_pr_merged.png | Q3 Pull Request | PR #1 with the purple "Merged" label |
| [x] | Q3_03_actions_success.png | Q3 Actions | Green run with the steps expanded |
| [x] | Q3_06_dockerhub_tags.png | Q3 Docker Hub | node-mongo-app tags 1.0.0 and latest (after push) |
| [x] | Q3_07_compose_ps.png | Q3 Compose | app and mongo both "healthy" |
| [x] | Q3_09a_app_browser.png | Q3 Verify | localhost:3000 with a note and Delete button (after merge) |
| [x] | Q3_09b_persistence.png | Q3 Storage | down, up, then the same note returned |
| [x] | Q1a_04_pods_deployments.png | Q1a Scale | 4 running Pods and deployment 4/4 |
| [x] | Q1a_05_rollout_history.png | Q1a Rolling update | rollout history with v1 and v2, image v2 |
| [x] | Q1a_06_browser_v2.png | Q1a Access | localhost:30090 with the green "Version 2" banner |
| [x] | Q1b_01_jobs_cronjobs.png | Q1b Job and CronJob | init Job Complete, CronJob, cleanup Jobs, init log |
| [x] | Q1b_03_config_secret.png | Q1b ConfigMap and Secret | ConfigMap values, Secret sizes only |
| [x] | Q1b_05_helm_history.png | Q1b Helm | helm list and history with 2 revisions |
| [x] | Q1b_05_helm_browser.png | Q1b Helm | localhost:8082 with title "Cats vs Dogs (Helm upgraded)" |
| [x] | Q2b_04_alert_firing.png | Q2b Alerts | Prometheus Alerts page, CatsVsDogsDown firing |
| [x] | Q2b_04_alertmanager.png | Q2b Alerts | Alertmanager showing the critical alert |
| [x] | Q2b_04_webhook_log.png | Q2b Notification | webhook log lines with alert names |
| [x] | Q2b_03_grafana_incident.png | Q2b Dashboard | all panels, CPU spike and 0 available Pods |
| [x] | Q2b_01_targets.png | Q2b Exporter | Prometheus targets, app Pods UP (after recovery) |
| [x] | Q2b_03_grafana_recovered.png | Q2b Dashboard | Pods back, lines normal (after recovery) |
| [x] | Q2a_01_actions_graph.png | Q2a Pipeline run | four green jobs Build, Test, Publish, Deploy |
| [x] | Q2a_02_build_log.png | Q2a Build | Build job steps, Docker image built |
| [x] | Q2a_03_test_log.png | Q2a Test | tests passed and smoke test |
| [x] | Q2a_04_publish_log.png | Q2a Publish | tags pushed |
| [x] | Q2a_05_deploy_log.png | Q2a Deploy | rolled out and version check |
| [x] | Q2a_04_dockerhub_tags.png | Q2a Registry | catsvsdogs tags v1.0.1, sha-, latest |
| [x] | Q2a_06_describe_image.png | Q2a Verify | image v1.0.1 and 2 running Pods |
| [x] | Q2a_06_browser_v3.png | Q2a Verify | purple "Version 3 - deployed by CI/CD" banner |
