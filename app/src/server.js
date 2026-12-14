// Entry point: starts the web server.
const { createApp } = require('./app');

const PORT = process.env.PORT || 3000;
const server = createApp().listen(PORT, () =>
  console.log(`Cats vs Dogs ${process.env.APP_VERSION || 'dev'} listening on ${PORT}`));

// Kubernetes sends SIGTERM before stopping a Pod: finish open requests, then exit.
process.on('SIGTERM', () => {
  server.close(() => process.exit(0));
  server.closeIdleConnections();
});
