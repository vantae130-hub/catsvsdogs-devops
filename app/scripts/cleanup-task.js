// Scheduled task (Kubernetes CronJob): delete old vote history from every Pod.
const dns = require('dns').promises;

const HOST = process.env.PODS_HOST || 'catsvsdogs-headless';
const PORT = process.env.PODS_PORT || 3000;
const MAX_AGE = process.env.MAX_AGE_SECONDS || 60;

async function main() {
  const ips = await dns.resolve4(HOST);
  let total = 0;
  for (const ip of ips) {
    const res = await fetch(`http://${ip}:${PORT}/admin/cleanup?maxAgeSeconds=${MAX_AGE}`, { method: 'POST' });
    if (!res.ok) throw new Error(`${ip} returned ${res.status}`);
    const r = await res.json();
    console.log(`[cleanup] ${r.pod}: removed ${r.removed}, kept ${r.kept}`);
    total += r.removed;
  }
  console.log(`[cleanup] ${new Date().toISOString()} cleaned ${total} stale vote(s) from ${ips.length} Pod(s)`);
}

main().catch((err) => { console.error('[cleanup] failed:', err.message); process.exit(1); });
