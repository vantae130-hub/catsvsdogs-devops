# Screenshot checklist

Save each image in `screenshots/` with the exact filename. Take terminal shots in your own
PowerShell window and run this line first, so your identity and the time are visible:

    echo "Sharon Mathew | 2547247 | $(Get-Date)"

| Done | Filename | Task | Must show |
|---|---|---|---|
| [x] | Q3_01_git_setup.png | Q3 Git setup | user.name, user.email, remote URL, commit log |
| [ ] | Q3_02a_pr_open.png | Q3 Pull Request | PR #1 "Open", with checks passed (wait for the billing fix) |
| [ ] | Q3_02b_pr_merged.png | Q3 Pull Request | PR #1 with the purple "Merged" label |
| [ ] | Q3_03_actions_success.png | Q3 Actions | Green run with the steps expanded (wait for the billing fix) |
| [ ] | Q3_06_dockerhub_tags.png | Q3 Docker Hub | node-mongo-app tags 1.0.0 and latest (after push) |
| [x] | Q3_07_compose_ps.png | Q3 Compose | app and mongo both "healthy" |
| [ ] | Q3_09a_app_browser.png | Q3 Verify | localhost:3000 with a note and Delete button (after merge) |
| [x] | Q3_09b_persistence.png | Q3 Storage | down, up, then the same note returned |
| [ ] | Q1a_04_pods_deployments.png | Q1a Scale | 4 running Pods and deployment 4/4 |
| [ ] | Q1a_05_rollout_history.png | Q1a Rolling update | rollout history with v1 and v2, image v2 |
| [ ] | Q1a_06_browser_v2.png | Q1a Access | localhost:30090 with the green "Version 2" banner |
| [ ] | Q1b_01_jobs_cronjobs.png | Q1b Job and CronJob | init Job Complete, CronJob, cleanup Jobs, init log |
| [ ] | Q1b_03_config_secret.png | Q1b ConfigMap and Secret | ConfigMap values, Secret sizes only |
| [ ] | Q1b_05_helm_history.png | Q1b Helm | helm list and history with 2 revisions |
| [ ] | Q1b_05_helm_browser.png | Q1b Helm | localhost:8082 with title "Cats vs Dogs (Helm upgraded)" |
