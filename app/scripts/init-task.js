// One-time task (Kubernetes Job): check every Pod and warm it up with a first page load.
// The headless Service name returns the IP address of every ready Pod.
const dns = require('dns').promises;

const HOST = process.env.PODS_HOST || 'catsvsdogs-headless';
const PORT = process.env.PODS_PORT || 3000;

async function main() {
  const ips = await dns.resolve4(HOST);
  console.log(`[init] found ${ips.length} Pod(s) behind ${HOST}`);
  for (const ip of ips) {
    const health = await (await fetch(`http://${ip}:${PORT}/healthz`)).json();
    const start = Date.now();
    const page = await fetch(`http://${ip}:${PORT}/`);
    if (!page.ok) throw new Error(`${health.pod} returned ${page.status}`);
    console.log(`[init] ${health.pod} ${health.version} healthy, page warmed in ${Date.now() - start} ms`);
  }
  console.log('[init] done');
}

// A non-zero exit code tells Kubernetes the Job failed, so it retries (backoffLimit).
main().catch((err) => { console.error('[init] failed:', err.message); process.exit(1); });
