"""Builds the exam report from the real files, evidence/ and screenshots/.

Run again after adding screenshots:  python report/build_report.py
"""
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

A = Path(__file__).resolve().parent.parent          # catsvsdogs-devops
B = A.parent / "node-mongo-devops"
OUT = A / "report" / "DevOps_ETE_Sharon_Mathew_2547247.docx"

REPO_A = "https://github.com/vantae130-hub/catsvsdogs-devops"
REPO_B = "https://github.com/vantae130-hub/node-mongo-devops"

doc = Document()
sec = doc.sections[0]
sec.page_height, sec.page_width = Cm(29.7), Cm(21)
sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Cm(2)

normal = doc.styles["Normal"]
normal.font.name, normal.font.size = "Calibri", Pt(11)
normal.paragraph_format.space_after = Pt(6)
for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11)):
    st = doc.styles[name]
    st.font.name, st.font.size, st.font.color.rgb = "Calibri", Pt(size), RGBColor(0x1F, 0x3A, 0x5F)

figures = {}      # sub-task id -> number of figures so far
missing = []      # screenshots not yet saved


# ---------------------------------------------------------------- helpers
def shade(paragraph, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    paragraph._p.get_or_add_pPr().append(shd)


def field(paragraph, instruction, placeholder=""):
    def char(kind):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        return el
    paragraph.add_run()._r.append(char("begin"))
    text = OxmlElement("w:instrText")
    text.set(qn("xml:space"), "preserve")
    text.text = instruction
    paragraph.add_run()._r.append(text)
    paragraph.add_run()._r.append(char("separate"))
    paragraph.add_run(placeholder)
    paragraph.add_run()._r.append(char("end"))


def h(level, text):
    return doc.add_heading(text, level)


def para(text="", bold=False, align=None, size=None):
    p = doc.add_paragraph()
    r = p.add_run(text)
    r.bold = bold
    if size:
        r.font.size = Pt(size)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    return p


def label(text):
    p = para(text, bold=True)
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(2)


def steps(*items):
    label("Steps performed")
    for i, item in enumerate(items, 1):
        p = doc.add_paragraph(f"{i}. {item}")
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.first_line_indent = Cm(-0.5)
        p.paragraph_format.space_after = Pt(1)


def bullets(*items):
    for item in items:
        doc.add_paragraph(item, style="List Bullet")


def table(rows, widths, header=True):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, value in enumerate(row):
            cell = t.cell(i, j)
            cell.width = Cm(widths[j])
            cell.text = str(value)
            for r in cell.paragraphs[0].runs:
                r.font.size = Pt(10)
                r.bold = header and i == 0
            cell.paragraphs[0].paragraph_format.space_after = Pt(0)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


def code(text):
    p = doc.add_paragraph()
    f = p.paragraph_format
    f.space_after, f.space_before, f.line_spacing = Pt(8), Pt(0), 1.0
    r = p.add_run(text.rstrip("\n"))
    r.font.name, r.font.size = "Consolas", Pt(9)
    r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "Consolas")
    shade(p, "F0F0F0")


def clean(text):
    """Remove colour codes and shorten repeated docker progress lines (marked)."""
    text = re.sub(r"\x1b\[[0-9;]*m|\^\[\[[0-9;]*m", "", text)
    text = re.sub(r"[\x00-\x08\x0b-\x1f]", "", text)
    out, skipped = [], 0
    for line in text.split("\n"):
        if re.match(r"^[0-9a-f]{12}: (Waiting|Preparing)$", line.strip()):
            skipped += 1
            continue
        if skipped:
            out.append(f"   [... {skipped} repeated 'Waiting' lines omitted ...]")
            skipped = 0
        out.append(line)
    return "\n".join(out)


def excerpt(text, start=None, end=None, note="full file in the repository"):
    lines = text.split("\n")
    i = next((n for n, l in enumerate(lines) if start and l.startswith(start)), 0)
    j = next((n for n, l in enumerate(lines) if n > i and end and l.startswith(end)), len(lines))
    return "\n".join(lines[i:j]).rstrip() + f"\n# (excerpt; {note})"


def source(path, base=A):
    return (base / path).read_text(encoding="utf-8")


def show_file(path, base=A):
    label(f"File: {path}")
    code(source(path, base))


def output(*names, limit=70):
    label("Commands and captured output")
    for name in names:
        lines = clean((A / "evidence" / f"{name}.txt").read_text(encoding="utf-8", errors="replace")).rstrip().split("\n")
        if len(lines) > limit:
            head = limit * 2 // 3
            tail = limit - head
            lines = lines[:head] + [f"[... {len(lines) - limit} lines omitted; full output in evidence/{name}.txt ...]"] + lines[-tail:]
        code("\n".join(lines))


def png_size(path):
    head = path.read_bytes()[:24]
    return struct.unpack(">II", head[16:24])


def shot(task, filename, caption):
    figures[task] = figures.get(task, 0) + 1
    path = A / "screenshots" / f"{filename}.png"
    if path.exists():
        w, height = png_size(path)
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        if height / w * 17 > 20:
            p.add_run().add_picture(str(path), height=Cm(20))
        else:
            p.add_run().add_picture(str(path), width=Cm(17))
    else:
        missing.append(filename)
        t = doc.add_table(rows=1, cols=1)
        t.style = "Table Grid"
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.rows[0].height = Cm(8)
        cell = t.cell(0, 0)
        cell.width = Cm(15)
        cell.vertical_alignment = 1
        cell.text = f"[Paste screenshot: {filename}.png — {caption}]"
        cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = para(f"Figure {task}-{figures[task]}: {caption}", align="center", size=9.5)
    p.runs[0].italic = True


def task(tid, title, marks, concept):
    h(2, f"{tid}  {title}")
    p = doc.add_paragraph()
    p.add_run("Task: ").bold = True
    p.add_run(f"{title}  ({marks})")
    p = doc.add_paragraph()
    p.add_run("Concept: ").bold = True
    p.add_run(concept)


def result(text):
    p = doc.add_paragraph()
    p.add_run("Result: ").bold = True
    p.add_run(text)


def checklist(rows):
    h(2, "Submission checklist")
    table([("Exam submission item", "Where it is satisfied")] + rows, (8, 9))


def new_page():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


# ---------------------------------------------------------------- cover
for _ in range(4):
    para()
para("CHRIST (Deemed to be University), Bengaluru", bold=True, align="center", size=18)
para("Department of Computer Science", align="center", size=14)
para()
para("End Trimester Examination – December 2026", bold=True, align="center", size=14)
para("MCA523-5  DevOps  (50 Marks)", align="center", size=14)
para()
para("Kubernetes, CI/CD and Monitoring of a Cats vs Dogs application,\nand a Node.js + MongoDB application with Docker Compose", align="center", size=13)
for _ in range(5):
    para()
para("Sharon Mathew", bold=True, align="center", size=16)
para("Reg No: 2547247", align="center", size=13)
para("Date: 14 December 2026", align="center", size=12)
new_page()

# ---------------------------------------------------------------- contents + links
para("Table of Contents", bold=True, size=15)
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")
new_page()

h(1, "Links")
table([
    ("Item", "Link / value"),
    ("Repository A: Cats vs Dogs (public)", REPO_A),
    ("Repository B: Node.js + MongoDB (public)", REPO_B),
    ("Pull Request (Q3)", REPO_B + "/pull/1"),
    ("Successful CI run after merge (Q3)", REPO_B + "/actions/runs/49211413824"),
    ("Successful CI/CD run (Q2a)", REPO_A + "/actions/runs/49212904064"),
    ("Docker Hub: catsvsdogs", "https://hub.docker.com/r/sharonmattheww/catsvsdogs"),
    ("Docker Hub: node-mongo-app", "https://hub.docker.com/r/sharonmattheww/node-mongo-app"),
    ("catsvsdogs image tags", "v1, v2 (manual); v1.0.1, sha-f8fdb60, latest (pipeline)"),
    ("node-mongo-app image tags", "1.0.0, latest"),
], (7, 10))
para("Environment: Windows 11, Docker Desktop, a single-node kind cluster named \"ete\" (kind is used in "
     "place of Minikube), kubectl, Helm and GitHub Actions. The application is reached at "
     "http://localhost:30090 (kind maps this to NodePort 30080).")
new_page()

# ================================================================ Q1a
h(1, "Question 1(a): Deploying Cats vs Dogs on Kubernetes")
para("The application is a Node.js Express voting app with a version banner, /healthz for probes and "
     "/metrics for Prometheus. Each Pod keeps its own vote counts in memory.")

task("Q1a.1", "Create a Deployment with two replicas", "1 mark",
     "A Deployment keeps the requested number of identical Pods running and replaces any that fail. "
     "Two replicas mean one failing Pod does not take the application down.")
steps("Built the image and pushed sharonmattheww/catsvsdogs:v1 and :v2 to Docker Hub.",
      "Created the namespace catsvsdogs and applied the Deployment.",
      "Waited for the rollout and listed the Deployment and Pods.")
show_file("app/Dockerfile")
show_file("k8s/namespace.yaml")
show_file("k8s/deployment.yaml")
output("Q1a_00_images", "Q1a_01_deployment")
result("2 of 2 Pods were Running and Ready.")

task("Q1a.2", "Create a Service to expose the application", "1 mark",
     "A Service gives the changing set of Pods one stable address and shares requests between the ready ones. "
     "NodePort also opens a port on the node so the laptop can reach it.")
steps("Applied the NodePort Service (port 80 to container port 3000, nodePort 30080).",
      "Checked that both Pod IPs appear as endpoints and called /healthz.")
show_file("k8s/service.yaml")
output("Q1a_02_service")
result("The application answered on http://localhost:30090.")

task("Q1a.3", "Configure CPU and memory requests and limits", "1 mark",
     "A request is what the scheduler reserves for a container; a limit is the most it may use. Above the CPU "
     "limit a container is slowed down; above the memory limit it is killed.")
steps("Set requests of 100m CPU / 128Mi and limits of 250m CPU / 256Mi (see the resources block above).",
      "Confirmed them with kubectl describe and read live usage from metrics-server.")
output("Q1a_03_resources")
result("Idle usage was about 11–16m CPU and 12–14Mi memory, well within the limits.")

task("Q1a.4", "Scale from two to four replicas", "scaling activity",
     "Scaling out adds identical Pods so that more requests can be served. The Service includes new Pods "
     "automatically once they are Ready.")
steps("Ran kubectl scale with --replicas=4.", "Listed the Pods with their IPs and the Deployment.")
output("Q1a_04_scale")
shot("Q1a.4", "Q1a_04_pods_deployments", "Four running Pods and the Deployment at 4/4")
result("The Deployment reached 4/4 within a few seconds.")

task("Q1a.5", "Update to a new image version with a rolling update", "1 mark",
     "A rolling update replaces Pods a few at a time. With maxSurge 1 and maxUnavailable 0 a new Pod must be "
     "Ready before an old one is removed.")
steps("Started a script that sends requests continuously and counts failures.",
      "Changed the image to v2 with kubectl set image and recorded the change cause.",
      "Watched the Pods, then checked rollout status and history.")
show_file("scripts/availability-check.sh")
output("Q1a_05_rolling_update", "Q1a_05c_zero_downtime")
output("Q1a_05b_pods_watch", limit=30)
para("Exit code 124 on the watch command only means it was stopped by the 70-second timeout.", size=9.5)
shot("Q1a.5", "Q1a_05_rollout_history", "Rollout history (taken later, so revision 3 from the ConfigMap step also appears)")
result("202 requests were answered during the update (79 by v1, 123 by v2) with 0 failures.")

task("Q1a.6", "Verify the deployment and show it is accessible", "1 mark",
     "After an update, the image in the Deployment, the Pod status and a real request are checked together.")
steps("Listed the Deployment, Pods and Service and confirmed the image is v2.",
      "Called the application through the NodePort and through kubectl port-forward.",
      "Opened the application in the browser.")
output("Q1a_06_verify")
shot("Q1a.6", "Q1a_06_browser_v2", "Application showing Version 2 (taken after Q1b, so the title and theme come from the ConfigMap)")
result("The application was accessible after the update and showed the v2 banner.")

checklist([
    ("Deployment YAML", "Q1a.1, k8s/deployment.yaml"),
    ("Service YAML", "Q1a.2, k8s/service.yaml"),
    ("Output of kubectl get pods and get deployments", "Q1a.1, Q1a.4, Q1a.6"),
    ("Output of scaling and rollout commands", "Q1a.4, Q1a.5"),
    ("Screenshot showing accessibility", "Figure Q1a.6-1"),
])
new_page()

# ================================================================ Q1b
h(1, "Question 1(b): Jobs, configuration, secrets and Helm")

task("Q1b.1", "Kubernetes Job for a one-time task", "1 mark",
     "A Job runs a Pod until the task completes successfully, then stops. Here it checks and warms up every "
     "application Pod.")
steps("Added a headless Service so the task can find the IP of every Pod.",
      "Applied the Job, waited for completion and read its log.")
show_file("k8s/headless-service.yaml")
show_file("k8s/job.yaml")
show_file("app/scripts/init-task.js")
output("Q1b_01_job")
label("Problem found and fixed")
para("The first run failed with \"queryA ENOTFOUND catsvsdogs-headless\". Node's dns.resolve4 sends the name "
     "as written, without the Kubernetes search suffixes. Setting PODS_HOST to the full name "
     "catsvsdogs-headless.catsvsdogs.svc.cluster.local fixed it for both the Job and the CronJob. The failed "
     "output is kept in evidence/troubleshooting/.")
result("The Job completed 1/1 and reported all four Pods healthy.")

task("Q1b.2", "CronJob for scheduled cleanup", "1 mark",
     "A CronJob creates a Job on a cron schedule. Here it deletes vote history older than 60 seconds from "
     "each Pod every two minutes.")
steps("Cast some votes so there was data to clean.", "Applied the CronJob and waited for two runs.",
      "Listed the CronJob and Jobs and read both logs.")
show_file("k8s/cronjob.yaml")
show_file("app/scripts/cleanup-task.js")
output("Q1b_02_cronjob")
shot("Q1b.2", "Q1b_01_jobs_cronjobs", "Jobs, CronJob and the log of the init Job")
result("The second run removed 24 stale votes from four Pods.")

task("Q1b.3", "ConfigMap injected into the application Pod", "1 mark",
     "A ConfigMap keeps non-sensitive settings outside the image, so they can change without a rebuild. They "
     "are injected here both as environment variables (envFrom) and as files in /etc/config.")
steps("Created the ConfigMap.", "Patched the Deployment to load it (the same patch adds the Secret).",
      "Checked the variables and files inside a Pod and the change on the web page.")
show_file("k8s/configmap.yaml")
show_file("k8s/config-patch.yaml")
output("Q1b_03_configmap")
result("The page showed the new title and the dark theme with no new image.")

task("Q1b.4", "Secret for a sample database credential", "1 mark",
     "A Secret holds sensitive values and controls who can read them through Kubernetes permissions. Its "
     "values are only base64-encoded, not encrypted, so real values are never committed to Git.")
steps("Created the Secret from the command line with a randomly generated sample password.",
      "Injected it with secretKeyRef variables and a read-only volume at /etc/secrets (mode 0440).",
      "Confirmed that only sizes are shown and the page reports \"loaded: yes\".")
show_file("k8s/secret.example.yaml")
output("Q1b_04_secret")
shot("Q1b.4", "Q1b_03_config_secret", "ConfigMap contents and Secret details (sizes only)")
result("The application received the credential; its value appears nowhere in the outputs.")

task("Q1b.5", "Package with Helm and upgrade a configuration value", "1 mark",
     "Helm packages all the manifests as one chart with settings in values.yaml. Each install or upgrade is a "
     "numbered revision that can be inspected or rolled back.")
steps("Wrote the chart and ran helm lint.", "Installed it as release cvd in namespace catsvsdogs-helm.",
      "Upgraded it, changing config.appTitle and config.theme.",
      "A checksum/config annotation changes with the ConfigMap, so the Pods were replaced automatically.")
for name in ("Chart.yaml", "values.yaml", "templates/_helpers.tpl", "templates/deployment.yaml",
             "templates/service.yaml", "templates/configmap.yaml", "templates/secret.yaml", "templates/NOTES.txt"):
    show_file(f"helm/catsvsdogs/{name}")
output("Q1b_05a_helm_lint", "Q1b_05_helm")
shot("Q1b.5", "Q1b_05_helm_history", "helm list and helm history with two revisions")
shot("Q1b.5", "Q1b_05_helm_browser", "Helm release showing the upgraded title and theme")
result("Revision 2 is deployed and the page shows \"Cats vs Dogs (Helm upgraded)\".")

checklist([
    ("Job and CronJob YAML files", "Q1b.1, Q1b.2"),
    ("ConfigMap and Secret YAML (no real credentials)", "Q1b.3, Q1b.4 (secret.example.yaml)"),
    ("Helm chart directory", "Q1b.5"),
    ("Output of kubectl get jobs and get cronjobs", "Q1b.1, Q1b.2"),
    ("Output of helm list and helm history", "Q1b.5 and its figures"),
])
new_page()

# ================================================================ Q2a
wf_path = ".github/workflows/ci-cd.yml"
wf = source(wf_path)
h(1, "Question 2(a): CI/CD pipeline with GitHub Actions")
para("Pipeline: Build → Test → Publish → Deploy. The first three jobs run on GitHub's Linux machines. "
     "Deploy runs on a self-hosted runner on the laptop, because the Kubernetes cluster is there. "
     "The runner was removed after the successful run, before the repository was made public.")

task("Q2a.1", "Trigger the pipeline automatically on push", "2 marks",
     "The \"on: push\" rule makes GitHub start the workflow by itself when matching files change on main.")
steps("Added the two Docker Hub values as repository secrets.",
      "Registered a self-hosted runner and confirmed it was online.",
      "Pushed the repository. The very first push to the empty repository did not start a run.",
      "Changed the banner to \"Version 3 – deployed by CI/CD\" and pushed; the run started by itself.")
show_file(wf_path)
output("Q2a_01_push")
result("Run #1 was started by the push event.")

task("Q2a.2", "Automated build stage", "1 mark",
     "The build job installs dependencies, checks the code and builds the Docker image once; later jobs reuse "
     "exactly that image.")
steps("npm ci and npm run build.", "Built the image with Buildx and passed it on as an artifact.")
code(excerpt(wf, "  build:", "  test:"))
shot("Q2a.2", "Q2a_02_build_log", "Build job: Docker image being built")
result("Image sharonmattheww/catsvsdogs:v1.0.1 was built.")

task("Q2a.3", "Automated testing stage", "2 marks",
     "Unit tests check the code; a smoke test starts the real image and calls it, which catches packaging "
     "mistakes. A failure stops the pipeline before anything is published.")
steps("Ran 8 Jest and Supertest tests.", "Started the built image and requested /healthz and /.")
code(excerpt(wf, "  test:", "  publish:"))
show_file("app/test/app.test.js")
shot("Q2a.3", "Q2a_03_test_log", "Test job: 8 tests passed and smoke test")
result("8 of 8 tests passed and the container answered.")

task("Q2a.4", "Publish the image to a container registry", "2 marks",
     "A registry stores images so that the cluster can pull them. Version and commit tags make every image "
     "traceable.")
steps("Logged in to Docker Hub with repository secrets.", "Pushed the tags v1.0.1, sha-f8fdb60 and latest.")
code(excerpt(wf, "  publish:", "  deploy:"))
output("Q2a_04_dockerhub")
shot("Q2a.4", "Q2a_04_publish_log", "Publish job: tags pushed (the user name is masked by GitHub)")
shot("Q2a.4", "Q2a_04_dockerhub_tags", "Docker Hub tags created by the pipeline")
result("All three tags point to the same image digest.")

task("Q2a.5", "Automated deployment to Kubernetes", "2 marks",
     "The deploy job changes the Deployment's image and waits for the rolling update. It fails if the new "
     "version does not answer.")
steps("kubectl set image to the new version.", "Waited for the rollout.",
      "Checked that /healthz reports the new version.")
code(excerpt(wf, "  deploy:"))
shot("Q2a.5", "Q2a_05_deploy_log", "Deploy job: rollout and version check")
result("The rolling update succeeded and /healthz reported v1.0.1.")

task("Q2a.6", "Successful run and running application", "1 mark",
     "The result is verified both in GitHub and in the cluster.")
output("Q2a_02_pipeline", "Q2a_03_deployed")
shot("Q2a.6", "Q2a_01_actions_graph", "Pipeline run with all four jobs successful")
shot("Q2a.6", "Q2a_06_describe_image", "Deployment image v1.0.1 and running Pods")
shot("Q2a.6", "Q2a_06_browser_v3", "Application showing the version deployed by CI/CD")
para("The Error Pods in Figure Q2a.6-2 belong to a cleanup run that fired during the simulated outage of "
     "Q2b, when there were no application Pods to find. Later runs completed.", size=9.5)
result("The cluster runs the image built by the pipeline.")

checklist([
    ("Jenkinsfile or pipeline YAML file", "Q2a.1, .github/workflows/ci-cd.yml"),
    ("Pipeline execution screenshot", "Figure Q2a.6-1"),
    ("Docker image and version tag", "Q2a.4 (v1.0.1)"),
    ("Kubernetes deployment update evidence", "Q2a.5, Q2a.6"),
    ("Application accessibility after deployment", "Figure Q2a.6-3"),
])
new_page()

# ================================================================ Q2b
h(1, "Question 2(b): Monitoring with Prometheus, Alertmanager and Grafana")

task("Q2b.1", "Collect metrics with Prometheus and exporters", "2 marks",
     "Prometheus pulls (scrapes) metrics at intervals. The app exposes its own /metrics, kube-state-metrics "
     "reports object state such as available replicas, the kubelet (cAdvisor) reports container CPU and "
     "memory, and node-exporter reports the node.")
steps("Installed kube-prometheus-stack with Helm; the Grafana password was passed on the command line.",
      "Added a ServiceMonitor for the application.",
      "Exported the generated Prometheus configuration from its Secret.",
      "Checked that the targets are up.")
show_file("monitoring/values-kps.yaml")
show_file("monitoring/servicemonitor.yaml")
label("How the ServiceMonitor becomes a scrape configuration")
para("The Prometheus Operator watches ServiceMonitor objects and writes a matching scrape job into the "
     "Prometheus configuration, here serviceMonitor/catsvsdogs/catsvsdogs/0. The job discovers the endpoints "
     "of Services labelled app=catsvsdogs and scrapes their port \"http\" at /metrics every 15 seconds, so new "
     "Pods are monitored without editing the configuration.")
label("File: monitoring/prometheus-generated.yaml (the application's job)")
gen = source("monitoring/prometheus-generated.yaml")
code(excerpt(gen, "- job_name: serviceMonitor/catsvsdogs", "- job_name: serviceMonitor/monitoring"))
output("Q2b_01_install", "Q2b_01_targets", limit=40)
shot("Q2b.1", "Q2b_01_targets", "Prometheus targets with the application Pods UP")
result("All targets, including every application Pod, were up.")

task("Q2b.2", "Alert rules and Alertmanager", "2 marks",
     "Prometheus evaluates the rules; a condition that stays true for the \"for\" time fires. Alertmanager "
     "groups alerts and routes them by severity to a receiver.")
steps("Created rules for unavailability, high CPU (over 80% of the limit) and high memory.",
      "Routed critical and warning alerts to separate webhook receivers.",
      "Deployed a small in-cluster logger that stands in for the operations team.")
show_file("monitoring/prometheusrule.yaml")
show_file("monitoring/alert-webhook.yaml")
para("The Alertmanager configuration is the alertmanager.config block of monitoring/values-kps.yaml above.")
output("Q2b_02_configure")
result("All three rules loaded with health \"ok\".")

task("Q2b.3", "Grafana dashboard with at least three metrics", "3 marks",
     "Grafana draws Prometheus queries as panels. The dashboard is kept as JSON and loaded from a labelled "
     "ConfigMap, so it can be recreated.")
steps("Wrote the dashboard JSON with five panels.", "Loaded it through a ConfigMap labelled grafana_dashboard=1.")
table([
    ("Panel", "PromQL"),
    ("CPU usage per Pod", 'sum by (pod) (rate(container_cpu_usage_seconds_total{namespace="catsvsdogs", container="catsvsdogs"}[1m]))'),
    ("Memory per Pod", 'sum by (pod) (container_memory_working_set_bytes{namespace="catsvsdogs", container="catsvsdogs"})'),
    ("Available and desired Pods", "kube_deployment_status_replicas_available and kube_deployment_spec_replicas"),
    ("HTTP requests per second", 'sum by (route) (rate(http_requests_total{namespace="catsvsdogs"}[1m]))'),
    ("Votes by animal", 'sum by (animal) (increase(votes_total{namespace="catsvsdogs"}[15m]))'),
], (4.5, 12.5))
show_file("scripts/load-dashboard.sh")
para("The full dashboard definition is in monitoring/grafana-dashboard.json.")
shot("Q2b.3", "Q2b_03_grafana_incident", "Dashboard showing the CPU spike and then zero available Pods")
shot("Q2b.3", "Q2b_03_grafana_recovered", "Dashboard after recovery")
result("Five panels show CPU, memory, availability, request rate and votes.")

task("Q2b.4", "Simulate a failure, verify the alert and analyse", "3 marks",
     "Alerts are only trustworthy if they are tested: first a resource problem (high load), then a complete "
     "outage.")
steps("Started a load generator that makes every Pod burn CPU for 240 seconds and sends requests.",
      "Recorded each alert state change with a small script.",
      "Scaled the Deployment to 0 to simulate an outage and left it down while checking the dashboards.",
      "Scaled back to 2 and confirmed that the alert resolved.")
show_file("monitoring/load-generator.yaml")
show_file("scripts/watch-alerts.py")
label("Part 1: high load")
output("Q2b_04a_high_cpu", limit=80)
label("Part 2: outage")
output("Q2b_04b_outage", "Q2b_04c_webhook")
label("Part 3: recovery")
output("Q2b_04d_recovery")
shot("Q2b.4", "Q2b_04_alert_firing", "Prometheus: CatsVsDogsDown firing")
shot("Q2b.4", "Q2b_04_alertmanager", "Alertmanager: critical alert routed to ops-critical")
shot("Q2b.4", "Q2b_04_webhook_log", "Notifications received by the webhook logger")
result("Both the warning and the critical alert fired, were delivered, and the critical alert resolved.")

h(2, "Q2b  Observed application behaviour")
table([
    ("Time (IST)", "Event"),
    ("09:27:34", "Load generator started"),
    ("09:28:38", "HighCPU pending on the first Pods"),
    ("09:29:38", "HighCPU firing"),
    ("09:33:42", "Deployment scaled to 0"),
    ("09:34:08", "CatsVsDogsDown pending"),
    ("09:34:38", "CatsVsDogsDown firing (about 56 seconds after the failure)"),
    ("09:57:08", "Deployment scaled to 2; both Pods ready within about 7 seconds"),
    ("09:57:52", "CatsVsDogsDown resolved"),
], (3, 14))
para("Times are from the Windows clock. Alertmanager's own timestamps are in UTC from the cluster clock, "
     "which was about 17 seconds behind.", size=9.5)
label("Under high load")
bullets("Every Pod used 250m, exactly its CPU limit, and was throttled. A CPU limit slows a container but does not kill it.",
        "All 19,600 requests succeeded and no Pod restarted: the burn ran in a separate thread, so health probes were still answered.",
        "Memory stayed below about 40 MiB of 256 MiB, so the memory alert never fired.",
        "The CPU alert switched between pending, firing and resolved. The Grafana graph shows short dips below the threshold line, "
        "each of which restarts the one-minute timer; not every change is explained by the 15-second graph.")
label("During the outage")
bullets("A request one second after the scale command still succeeded, because Pods wait 5 seconds (preStop) before stopping.",
        "Available replicas dropped to 0; the 30-second \"for\" time prevented an alert for a very short gap.",
        "The notification reached the critical receiver, and a \"resolved\" message followed recovery.",
        "The cleanup CronJob failed during the outage because there were no Pods to contact.",
        "Vote counts were lost when the Pods were removed, because they are kept in memory.")
label("Improvements")
bullets("A HorizontalPodAutoscaler on CPU (for example 2 to 6 replicas) to absorb high traffic.",
        "A PodDisruptionBudget for node maintenance, and RBAC to limit who can scale (a budget does not stop a manual scale to 0).",
        "keep_firing_for on the CPU rule to reduce flapping, and a real channel such as Slack or e-mail.",
        "A shared store such as Redis for votes, and authentication on the /admin routes before real use.",
        "An external HTTP probe, so that alerts reflect what users see as well as the replica count.")

checklist([
    ("Prometheus configuration file", "Q2b.1, monitoring/prometheus-generated.yaml"),
    ("Alert rules and Alertmanager configuration", "Q2b.1 (values-kps.yaml), Q2b.2"),
    ("Alert firing or notification evidence", "Q2b.4 and its figures"),
    ("Grafana dashboard screenshot", "Figures under Q2b.3"),
    ("Explanation of observed behaviour", "Section \"Q2b Observed application behaviour\""),
])
new_page()

# ================================================================ Q3
ci = ".github/workflows/ci.yml"
h(1, "Question 3: Node.js application with Git, GitHub Actions and Docker Compose")
para("A small notes application: Express and Mongoose, with GET /, GET and POST /notes, DELETE /notes/:id "
     "and GET /health.")

task("Q3.1", "Configure Git and connect to GitHub", "2 marks",
     "Git records the history locally; a remote connects that repository to GitHub.")
steps("git init, set user.name and user.email, and made the first commit.",
      "Added the GitHub repository as origin and pushed main.")
show_file("src/app.js", B)
show_file("src/server.js", B)
show_file("src/note.js", B)
show_file("package.json", B)
output("Q3_01_git_setup")
shot("Q3.1", "Q3_01_git_setup", "Git identity, remote URL and history")
result("The local project is connected to " + REPO_B + ".")

task("Q3.2", "Feature branch and Pull Request", "2 marks",
     "A feature branch keeps new work away from main until it has been checked and merged through a Pull Request.")
steps("Created feature/add-delete-note and added DELETE /notes/:id with tests.",
      "Pushed the branch and opened Pull Request #1.",
      "Merged it in the browser after the checks passed, then pulled main.")
output("Q3_02_branch_pr")
shot("Q3.2", "Q3_02a_pr_open", "Pull Request open with checks passed")
shot("Q3.2", "Q3_02b_pr_merged", "Pull Request merged")
result("The feature is on main through a merge commit.")

task("Q3.3", "GitHub Actions workflow that runs on push", "2 marks",
     "A workflow is a set of steps GitHub runs automatically for events such as a push or a Pull Request.")
show_file(ci, B)
output("Q3_03_actions")
shot("Q3.3", "Q3_03_actions_success", "Successful workflow run with its steps")
result("Every push and the Pull Request ran the workflow successfully.")

task("Q3.4", "Install dependencies and check the build", "2 marks",
     "npm ci installs the exact locked versions; the build script checks every source file for syntax errors.")
steps("The workflow runs npm ci, npm run build, npm test and a trial docker build.",
      "The same checks were run locally; 7 tests passed.")
show_file("test/app.test.js", B)
result("The application installs, builds and passes its tests.")

task("Q3.5", "Dockerfile", "3 marks",
     "A Dockerfile is the recipe for an image. A small base image, locked dependencies and a non-root user keep "
     "it small and safer.")
show_file("Dockerfile", B)
show_file(".dockerignore", B)
result("The image is about 49 MB compressed, as shown on Docker Hub.")

task("Q3.6", "Build, tag and push to Docker Hub", "2 marks",
     "A tag names a particular version of an image in the registry.")
steps("Built after the merge with the tags 1.0.0 and latest.", "Pushed both tags.")
output("Q3_05_build_push", limit=40)
shot("Q3.6", "Q3_06_dockerhub_tags", "Docker Hub tags of node-mongo-app")
result("sharonmattheww/node-mongo-app:1.0.0 is available on Docker Hub.")

task("Q3.7", "Docker Compose with MongoDB", "3 marks",
     "Compose describes several containers in one file and starts them together. The app waits until MongoDB "
     "is healthy.")
show_file("docker-compose.yml", B)
output("Q3_07_compose_up")
result("Both containers started and became healthy.")

task("Q3.8", "Networking and persistent storage", "2 marks",
     "A user-defined bridge network lets the app reach the database by the name \"mongo\"; a named volume keeps "
     "the data when containers are removed. MongoDB has no published port.")
output("Q3_08_network_volume")
result("Both containers are on app-net and the data is in the volume mongo-data.")

task("Q3.9", "Start the containers and verify", "2 marks",
     "The application is verified through its health check, by writing and reading data, and by restarting.")
steps("Started the stack and checked /health.", "Added a note and read it back.",
      "Ran docker compose down and up again; the note was still there.",
      "After the merge, recreated the app with the new image and tested deleting a note.")
output("Q3_09_verify", "Q3_09_persistence")
shot("Q3.9", "Q3_07_compose_ps", "Containers running and healthy with Docker Compose")
shot("Q3.9", "Q3_09a_app_browser", "Application in the browser with a note")
shot("Q3.9", "Q3_09b_persistence", "Same note returned after docker compose down and up")
result("The application works and its data survives container removal.")

checklist([
    ("GitHub repository link", REPO_B),
    ("Screenshot of successful GitHub Actions workflow", "Figure Q3.3-1"),
    ("Docker Hub image link", "https://hub.docker.com/r/sharonmattheww/node-mongo-app"),
    ("Screenshot of running containers using Docker Compose", "Figure Q3.9-1"),
])

# ================================================================ end
h(1, "Conclusion")
para("The Cats vs Dogs application moved from a single container to Kubernetes with replicas, resource limits "
     "and rolling updates, gained background Jobs, external configuration and a Helm chart, and is now built, "
     "tested and deployed automatically. Monitoring detected both high load and a full outage. The notes "
     "application showed the path from a Git branch and Pull Request to a tested image and a two-container "
     "Compose deployment with persistent data.")

h(1, "Appendix: repository folder trees")


def tree(repo):
    files = subprocess.run(["git", "-C", str(repo), "ls-files"], capture_output=True, text=True, check=True).stdout.splitlines()
    lines, seen = [repo.name + "/"], set()
    for f in sorted(files):
        parts = f.split("/")
        if parts[0] in ("screenshots", "evidence"):
            if parts[0] not in seen:
                seen.add(parts[0])
                lines.append(f"  {parts[0]}/   (captured files)")
            continue
        for depth in range(len(parts)):
            key = "/".join(parts[:depth + 1])
            if key not in seen:
                seen.add(key)
                lines.append("  " * (depth + 1) + parts[depth] + ("/" if depth < len(parts) - 1 else ""))
    return "\n".join(lines)


code(tree(A))
code(tree(B))

# header and page numbers
for s in doc.sections:
    s.different_first_page_header_footer = True
    head = s.header.paragraphs[0]
    head.text = "Sharon Mathew | 2547247 | MCA523-5 DevOps"
    head.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    foot = s.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(foot, "PAGE", "1")

# refuse to write a report that contains anything shaped like a token
everything = "\n".join(p.text for p in doc.paragraphs)
if re.search(r"dckr_pat_[A-Za-z0-9_-]{10,}|gh[pousr]_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}", everything):
    sys.exit("A token-like string was found; report not saved.")

doc.save(OUT)
print("Saved", OUT)
print("Missing screenshots:", ", ".join(missing) or "none")

# ---------------------------------------------------------------- PDF (LibreOffice, else Word)
pdf = OUT.with_suffix(".pdf")
soffice = shutil.which("soffice")
try:
    if soffice:
        subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", str(OUT.parent), str(OUT)],
                       check=True, timeout=300)
    else:
        ps = f"""
$ErrorActionPreference = 'Stop'
$w = New-Object -ComObject Word.Application
$w.Visible = $false; $w.DisplayAlerts = 0
try {{
  $d = $w.Documents.Open('{OUT}')
  $d.Fields.Update() | Out-Null
  foreach ($t in $d.TablesOfContents) {{ $t.Update() }}
  $d.Save()
  $d.ExportAsFixedFormat('{pdf}', 17)
  "pages: " + $d.ComputeStatistics(2)
  $d.Close($false)
}} finally {{ $w.Quit() }}
"""
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], check=True, timeout=300)
    print("Saved", pdf)
except (subprocess.SubprocessError, OSError) as err:
    print("PDF not created:", err)
