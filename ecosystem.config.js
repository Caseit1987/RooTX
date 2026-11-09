// PM2 ecosystem file for the ROOTX chassis.
// Start both layers with one command, from the repo root:
//   pm2 start ecosystem.config.js
// Names match the live PM2 apps (rootx-layer1-telemetry, rootx-layer2-dashboard).
// Delete the hand-started apps first if they are already running, or PM2 will
// refuse the duplicate name:
//   pm2 delete rootx-layer1-telemetry rootx-layer2-dashboard
// Paths are resolved from this file's location (__dirname), so the file works
// wherever the repo is cloned — no phone-specific paths.
const path = require("path");

module.exports = {
  apps: [
    {
      name: "rootx-layer1-telemetry",
      script: path.join(__dirname, "ingestion", "webhook.py"),
      interpreter: "python3",
      cwd: __dirname,
      autorestart: true,
      watch: false,
    },
    {
      name: "rootx-layer2-dashboard",
      script: path.join(__dirname, "dashboard", "server.js"),
      cwd: __dirname,
      autorestart: true,
      watch: false,
    },
  ],
};
