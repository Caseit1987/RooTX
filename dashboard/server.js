const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 3000;

const server = http.createServer((req, res) => {
    if (req.url === '/' || req.url === '/index.html') {
        res.writeHead(200, { 'Content-Type': 'text/html' });
        res.end(`
            <!DOCTYPE html>
            <html lang="en">
            <head>
                <meta charset="UTF-8">
                <title>ROOTX Chassis Control Center</title>
                <meta name="description" content="Deterministic Layer Zero Security Management Console">
                <style>
                    body { background: #0a0f1d; color: #00ffcc; font-family: 'Courier New', monospace; padding: 30px; }
                    .chassis-box { background: #111a30; border: 2px solid #00ffcc; border-radius: 6px; padding: 25px; box-shadow: 0 0 15px rgba(0,255,204,0.2); max-width: 700px; margin: 0 auto; }
                    h1 { text-align: center; letter-spacing: 3px; color: #ffffff; text-shadow: 0 0 8px #00ffcc; margin-top: 0; }
                    .metric-line { display: flex; justify-content: space-between; border-bottom: 1px dashed #1e2d50; padding: 10px 0; font-size: 1.1rem; }
                    .status-active { color: #33ff66; font-weight: bold; text-shadow: 0 0 5px #33ff66; }
                </style>
            </head>
            <body>
                <div class="chassis-box">
                    <h1>ROOTX ENTERPRISE GATEWAY CHASSIS</h1>
                    <hr style="border-color:#00ffcc; margin-bottom: 20px;">
                    <div class="metric-line"><span>[+] CORE VALIDATION ENGINE:</span><span class="status-active">ONLINE (DETERMINISTIC)</span></div>
                    <div class="metric-line"><span>[+] INPUT FUZZER PIPELINE:</span><span class="status-active">ENGAGED</span></div>
                    <div class="metric-line"><span>[+] LOG TELEMETRY PORT:</span><span>9550 [STIX 2.1]</span></div>
                    <div class="metric-line"><span>[+] LATENCY THRESHOLD:</span><span>&lt; 0.15ms</span></div>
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

server.listen(PORT, 'localhost', () => {
    console.log(`Layer 2 Dashboard running at http://localhost:${PORT}/`);
});
