const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 3000;

function parseLiveLogs() {
    try {
        const filePath = path.join(__dirname, 'public', 'live_feed.json');
        if (!fs.existsSync(filePath)) return { total: 0, blocked: 0, allowed: 0, events: [] };
        
        const lines = fs.readFileSync(filePath, 'utf-8').trim().split('\n').filter(Boolean);
        let blocked = 0, allowed = 0;
        let events = [];
        
        lines.forEach(line => {
            const ev = JSON.parse(line);
            if (ev.verdict === 'BLOCKED') blocked++;
            else allowed++;
            events.unshift(ev); // Show latest events first
        });
        
        return { total: lines.length, blocked, allowed, events: events.slice(0, 5) };
    } catch (e) {
        return { total: 0, blocked: 0, allowed: 0, events: [] };
    }
}

const server = http.createServer((req, res) => {
    if (req.url === '/' || req.url === '/index.html') {
        const stats = parseLiveLogs();
        res.writeHead(200, { 'Content-Type': 'text/html' });
        res.end(`
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <title>ROOTX Operational Grid Chassis</title>
                <style>
                    body { background: #070b12; color: #e2e8f0; font-family: monospace; padding: 30px; margin: 0; }
                    .chassis-box { max-width: 900px; margin: 0 auto; }
                    h1 { color: #ffffff; text-shadow: 0 0 10px #00ffcc; border-bottom: 2px solid #1e293b; padding-bottom: 10px; }
                    .grid-container { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin: 25px 0; }
                    .card { background: #0f172a; border: 1px solid #1e293b; border-radius: 6px; padding: 20px; text-align: center; }
                    .card h3 { margin: 0 0 10px 0; color: #94a3b8; }
                    .card .metric { font-size: 2rem; font-weight: bold; }
                    .status-total { color: #38bdf8; }
                    .status-blocked { color: #ef4444; }
                    .status-allowed { color: #22c55e; }
                    .feed-box { background: #0b1329; border: 1px solid #1e293b; border-radius: 6px; padding: 20px; }
                    .feed-item { border-bottom: 1px solid #1e293b; padding: 10px 0; display: flex; justify-content: space-between; }
                    .tag-blocked { color: #ef4444; font-weight: bold; }
                    .tag-allowed { color: #22c55e; font-weight: bold; }
                </style>
            </head>
            <body>
                <div class="chassis-box">
                    <h1>ROOTX ENTERPRISE OPERATIONS CHASSIS</h1>
                    <div class="grid-container">
                        <div class="card"><h3>TOTAL TRANSACTIONS</h3><div class="metric status-total">${stats.total}</div></div>
                        <div class="card"><h3>THREATS BLOCKED</h3><div class="metric status-blocked">${stats.blocked}</div></div>
                        <div class="card"><h3>ALLOWED INGRESS</h3><div class="metric status-allowed">${stats.allowed}</div></div>
                    </div>
                    <h2>LIVE INCIDENT INTELLIGENCE FEED</h2>
                    <div class="feed-box">
                        ${stats.events.length === 0 ? '<p style="color:#64748b;">No events recorded in this cycle.</p>' : stats.events.map(ev => `
                            <div class="feed-item">
                                <span>[${ev.timestamp}] Gate: ${ev.gate_id} - Reason: ${ev.reason}</span>
                                <span class="${ev.verdict === 'BLOCKED' ? 'tag-blocked' : 'tag-allowed'}">[${ev.verdict}]</span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            </body>
            </html>
        `);
    } else if (req.url === '/seo_meta.json') {
        const filePath = path.join(__dirname, 'public', 'seo_meta.json');
        fs.readFile(filePath, (err, data) => {
            if (err) {
                res.writeHead(404, { 'Content-Type': 'text/plain' });
                res.end('Configuration Matrix Offline');
            } else {
                res.writeHead(200, { 'Content-Type': 'application/json' });
                res.end(data);
            }
        });
    } else {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('Route Boundary Exceeded');
    }
});

server.listen(PORT, '0.0.0.0', () => {
    console.log(`Layer 2 Dashboard active on port ${PORT}...`);
});
