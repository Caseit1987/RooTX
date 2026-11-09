// ROOTX dashboard — real server (replaces the 1-line stub)
// Node standard library only. No dependencies to install.
// Listens on 0.0.0.0:3000 (PORT / HOST env vars override).
//
// What it does, honestly:
// - Reads dashboard/public/live_feed.json on EVERY request and renders
//   live counts from it. Refresh the page (it also auto-refreshes every
//   10s) and the numbers move when the feed moves.
// - TOTAL TRANSACTIONS = entries with type "TRANSACTION_INGEST" and
//   verdict "ALLOWED". A blocked payload never becomes a transaction,
//   so the block pass does not move this number.
// - BLOCKED = entries with verdict "BLOCKED" (any type).
// - FEED ENTRIES = parsed JSON lines in the feed file.
//
// What it does NOT claim:
// - No gate-latency number. Latency is not measured by this dashboard,
//   so none is shown. Do not quote 0.15ms or 0.0154ms from this page.
// - No STIX claim. The feed is flat JSON lines, not STIX 2.1 bundles,
//   and this page says so. The "STIX 2.1 Ready" label on the old static
//   page was hardcoded and has been removed.
// - Entry ids in the feed are epoch seconds, so two events in the same
//   second share an id. That is a feed issue, not fixed here; the counts
//   above count entries, not unique ids.
//
// Install on the phone (Termux, from ~/downloads/sherlock):
//   cp dashboard/server.js dashboard/server.js.stub-bak
//   cp <this file> dashboard/server.js
//   pm2 delete rootx-layer2-dashboard   # the stopped loop; ignore "not found" if already gone
//   pm2 start dashboard/server.js --name rootx-layer2-dashboard
//   pm2 status
//   curl -s http://localhost:3000/ | grep -i "TOTAL TRANSACTIONS"
// Then re-run the clean pass and refresh the page: TOTAL should go up by 1.
// A block pass should leave TOTAL unchanged.

'use strict';

const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = Number(process.env.PORT || 3000);
const HOST = process.env.HOST || '0.0.0.0';
const FEED_PATH = path.join(__dirname, 'public', 'live_feed.json');

function readFeed() {
  let raw;
  try {
    raw = fs.readFileSync(FEED_PATH, 'utf8');
  } catch (err) {
    return { entries: [], totalLines: 0, badLines: 0, missing: true, error: String((err && err.code) || err) };
  }
  const lines = raw.split('\n').filter((line) => line.trim() !== '');
  const entries = [];
  let badLines = 0;
  for (const line of lines) {
    try {
      entries.push(JSON.parse(line));
    } catch (_e) {
      badLines += 1;
    }
  }
  return { entries, totalLines: lines.length, badLines, missing: false, error: null };
}

function summarize(feed) {
  let totalTransactions = 0;
  let blocked = 0;
  for (const entry of feed.entries) {
    if (!entry || typeof entry !== 'object') continue;
    if (entry.type === 'TRANSACTION_INGEST' && entry.verdict === 'ALLOWED') totalTransactions += 1;
    if (entry.verdict === 'BLOCKED') blocked += 1;
  }
  const last = feed.entries.length ? feed.entries[feed.entries.length - 1] : null;
  return {
    totalTransactions,
    blocked,
    feedEntries: feed.entries.length,
    totalLines: feed.totalLines,
    badLines: feed.badLines,
    missing: feed.missing,
    lastTimestamp: last && last.timestamp ? String(last.timestamp) : null,
  };
}

function esc(value) {
  return String(value == null ? '' : value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderPage(feed, summary) {
  const rows = feed.entries.slice(-10).reverse().map((entry) => {
    const e = entry && typeof entry === 'object' ? entry : {};
    return '<tr><td>' + esc(e.timestamp) + '</td><td>' + esc(e.type) + '</td><td>' +
      esc(e.verdict) + '</td><td>' + esc(e.reason) + '</td><td>' + esc(e.id) + '</td></tr>';
  }).join('\n');
  const feedNote = summary.missing
    ? '<p>Feed file not found: ' + esc(FEED_PATH) + ' (' + esc(feed.error) + '). Counts are 0 until the feed exists.</p>'
    : '<p>Feed file: ' + esc(FEED_PATH) + ' — ' + summary.feedEntries + ' parsed entries, ' +
      summary.badLines + ' unparseable lines.</p>';
  return '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n' +
    '<meta http-equiv="refresh" content="10">\n' +
    '<title>ROOTX Chassis Control Center</title>\n' +
    '<meta name="description" content="ROOTX Operational Gateway Chassis — live feed counts">\n</head>\n' +
    '<body style="background:#0f141c; color:#e2e8f0; font-family:monospace; padding:20px;">\n' +
    '<h1>ROOTX Operational Gateway Chassis</h1>\n' +
    '<hr style="border-color:#2a3649;">\n' +
    '<div style="background:#1a2333; padding:15px; border-radius:4px; border:1px solid #2a3649;">\n' +
    '<h3>SYSTEM METRICS — LIVE FROM FEED</h3>\n' +
    '<p>TOTAL TRANSACTIONS: ' + summary.totalTransactions + '</p>\n' +
    '<p>Blocked: ' + summary.blocked + '</p>\n' +
    '<p>Feed entries: ' + summary.feedEntries + '</p>\n' +
    '<p>Last entry: ' + esc(summary.lastTimestamp || 'none yet') + '</p>\n' +
    '<p>Page rendered: ' + esc(new Date().toISOString()) + ' (auto-refreshes every 10s)</p>\n' +
    '<p>Gate latency: not measured by this dashboard.</p>\n' +
    '<p>Feed format: JSON lines. Not STIX 2.1.</p>\n' +
    '</div>\n' +
    '<h3>Recent feed entries (newest first, last 10)</h3>\n' + feedNote + '\n' +
    '<table border="1" cellpadding="5" style="border-collapse:collapse; border-color:#2a3649;">\n' +
    '<tr><th>timestamp</th><th>type</th><th>verdict</th><th>reason</th><th>id</th></tr>\n' +
    (rows || '<tr><td colspan="5">no entries yet</td></tr>') + '\n</table>\n' +
    '<p><a href="/live_feed.json" style="color:#7fb3ff;">Raw feed (live_feed.json)</a> &nbsp; ' +
    '<a href="/status" style="color:#7fb3ff;">Status JSON</a></p>\n' +
    '</body>\n</html>\n';
}

const server = http.createServer((req, res) => {
  const url = (req.url || '/').split('?')[0];
  if (req.method === 'GET' && url === '/status') {
    const feed = readFeed();
    const summary = summarize(feed);
    const body = JSON.stringify({
      status: 'ok',
      total_transactions: summary.totalTransactions,
      blocked: summary.blocked,
      feed_entries: summary.feedEntries,
      total_lines: summary.totalLines,
      unparseable_lines: summary.badLines,
      feed_missing: summary.missing,
      last_entry_timestamp: summary.lastTimestamp,
      server_time: new Date().toISOString(),
    });
    res.writeHead(200, { 'Content-Type': 'application/json' });
    res.end(body + '\n');
    return;
  }
  if (req.method === 'GET' && url === '/live_feed.json') {
    fs.readFile(FEED_PATH, (err, data) => {
      if (err) {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('live_feed.json not found\n');
        return;
      }
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(data);
    });
    return;
  }
  if (req.method === 'GET' && url === '/') {
    const feed = readFeed();
    const summary = summarize(feed);
    res.writeHead(200, { 'Content-Type': 'text/html' });
    res.end(renderPage(feed, summary));
    return;
  }
  res.writeHead(404, { 'Content-Type': 'text/plain' });
  res.end('not found\n');
});

server.on('error', (err) => {
  if (err && err.code === 'EADDRINUSE') {
    console.error('Port ' + PORT + ' is already in use. Stop the old dashboard process first ' +
      '(ps aux | grep "dashboard/server.js"), then start this one. Not starting.');
  } else {
    console.error('Dashboard server error:', err);
  }
  process.exit(1);
});

server.listen(PORT, HOST, () => {
  console.log('ROOTX dashboard listening on http://' + HOST + ':' + PORT + ' (feed: ' + FEED_PATH + ')');
});
