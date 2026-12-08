// Creates one synthetic finding through the API and writes targets.json for lighthouserc.cjs
const fs = require('fs');
const path = require('path');

const seed = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'setup', '.seed.json'), 'utf8'));
const BASE = process.env.DD_BASE_URL || 'http://localhost:8080';

(async () => {
  const resp = await fetch(`${BASE}/api/v2/findings/`, {
    method: 'POST',
    headers: { Authorization: `Token ${seed.users.staff.token}`, 'Content-Type': 'application/json' },
    body: JSON.stringify({
      test: seed.products.ra_on.test, title: `LIGHTHOUSE TARGET ${Date.now()}`, severity: 'High',
      numerical_severity: 'S1', description: 'Synthetic finding for Lighthouse', active: true,
      verified: false, found_by: [seed.test_type_id],
    }),
  });
  if (resp.status !== 201) throw new Error(`create failed: ${resp.status} ${await resp.text()}`);
  const f = await resp.json();
  fs.writeFileSync(path.join(__dirname, 'targets.json'), JSON.stringify({ test: seed.products.ra_on.test, finding: f.id }, null, 2));
  console.log(`targets.json -> test ${seed.products.ra_on.test}, finding ${f.id}`);
})();
