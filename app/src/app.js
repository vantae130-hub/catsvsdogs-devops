// Cats vs Dogs voting app.
// Votes are kept in the memory of each Pod, so every Pod has its own counts.
// Prometheus adds the Pods together with sum(votes_total).
const os = require('os');
const { Worker } = require('worker_threads');
const express = require('express');
const client = require('prom-client');
const release = require('./release');

const ANIMALS = ['cat', 'dog'];

function createApp(env = process.env) {
  const app = express();
  const counts = { cat: 0, dog: 0 };
  let history = []; // one entry per vote: { animal, at }. Old entries are removed by the CronJob.
  let burning = false;

  // ---- Prometheus metrics ----
  const register = new client.Registry();
  client.collectDefaultMetrics({ register }); // CPU, memory, event loop of this process
  const httpRequests = new client.Counter({
    name: 'http_requests_total', help: 'HTTP requests handled',
    labelNames: ['method', 'route', 'status'], registers: [register],
  });
  const votes = new client.Counter({
    name: 'votes_total', help: 'Votes per animal', labelNames: ['animal'], registers: [register],
  });
  ANIMALS.forEach((animal) => votes.inc({ animal }, 0)); // show 0 before the first vote

  // Count every finished request. Uses the route pattern, not the raw URL, to keep few labels.
  app.use((req, res, next) => {
    res.on('finish', () => {
      httpRequests.inc({ method: req.method, route: req.route?.path || 'other', status: res.statusCode });
      if (env.LOG_LEVEL === 'debug') console.log(req.method, req.path, res.statusCode);
    });
    next();
  });

  // ---- Web page ----
  app.get('/', (req, res) => {
    const dark = env.THEME === 'dark';
    const title = env.APP_TITLE || 'Cats vs Dogs';
    const dbLoaded = Boolean(env.DB_USER && env.DB_PASSWORD); // only yes/no, never the value
    res.send(`<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>${title}</title><style>
body{font-family:sans-serif;text-align:center;margin:0;background:${dark ? '#111827' : '#f9fafb'};color:${dark ? '#f9fafb' : '#111827'}}
.banner{background:${release.color};color:#fff;padding:18px;font-size:26px;font-weight:bold}
button{font-size:22px;padding:16px 28px;margin:12px;cursor:pointer}
.info{font-size:14px;line-height:1.7}</style></head>
<body>
  <div class="banner">${release.text}</div>
  <h1>${title}</h1>
  <button onclick="vote('cat')">🐱 Cat: <b id="cat">${counts.cat}</b></button>
  <button onclick="vote('dog')">🐶 Dog: <b id="dog">${counts.dog}</b></button>
  <p class="info">Image version: ${env.APP_VERSION || 'dev'}<br>
  Served by Pod: <span id="pod">${os.hostname()}</span> (each Pod keeps its own counts)<br>
  Theme: ${dark ? 'dark' : 'light'}<br>
  DB credentials loaded: ${dbLoaded ? 'yes' : 'no'}<br>
  Sharon Mathew | 2547247</p>
  <script>
    async function vote(animal) {
      const r = await (await fetch('/vote/' + animal, { method: 'POST' })).json();
      cat.textContent = r.votes.cat; dog.textContent = r.votes.dog; pod.textContent = r.pod;
    }
  </script>
</body></html>`);
  });

  app.post('/vote/:animal', (req, res) => {
    const { animal } = req.params;
    if (!ANIMALS.includes(animal)) return res.status(400).json({ error: 'vote for cat or dog' });
    counts[animal] += 1;
    history.push({ animal, at: Date.now() });
    votes.inc({ animal });
    res.json({ votes: counts, pod: os.hostname() });
  });

  // Used by the Kubernetes readiness and liveness probes.
  app.get('/healthz', (req, res) => res.json({ status: 'ok', version: env.APP_VERSION || 'dev', pod: os.hostname() }));

  // Scraped by Prometheus.
  app.get('/metrics', async (req, res) => {
    res.set('Content-Type', register.contentType);
    res.send(await register.metrics());
  });

  // ---- Admin routes (lab use only: they have no login) ----
  // Called by the CronJob: forget vote history older than maxAgeSeconds. Totals are kept.
  app.post('/admin/cleanup', (req, res) => {
    const maxAge = Number(req.query.maxAgeSeconds ?? 60);
    if (!(maxAge >= 0)) return res.status(400).json({ error: 'maxAgeSeconds must be 0 or more' });
    const before = history.length;
    history = history.filter((v) => Date.now() - v.at < maxAge * 1000);
    res.json({ pod: os.hostname(), removed: before - history.length, kept: history.length });
  });

  // Simulates high CPU for Q2b. It runs in a separate thread so the web server can still answer.
  app.get('/admin/burn', (req, res) => {
    const seconds = Math.min(Math.max(Number(req.query.seconds) || 60, 1), 300);
    if (burning) return res.status(409).json({ error: 'already burning', pod: os.hostname() });
    burning = true;
    const worker = new Worker(`const end = Date.now() + ${seconds * 1000}; while (Date.now() < end) Math.sqrt(Math.random());`, { eval: true });
    worker.on('exit', () => { burning = false; });
    res.json({ burningSeconds: seconds, pod: os.hostname() });
  });

  return app;
}

module.exports = { createApp };
