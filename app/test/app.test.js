const request = require('supertest');
const { createApp } = require('../src/app');
const release = require('../src/release');

let app;
beforeEach(() => { app = createApp({ APP_VERSION: 'test' }); });

test('home page shows the release banner and both animals', async () => {
  const res = await request(app).get('/');
  expect(res.status).toBe(200);
  expect(res.text).toContain(release.text);
  expect(res.text).toContain('Cat:');
  expect(res.text).toContain('Dog:');
});

test('title and theme come from the configuration', async () => {
  const res = await request(createApp({ APP_TITLE: 'Pet Poll', THEME: 'dark' })).get('/');
  expect(res.text).toContain('Pet Poll');
  expect(res.text).toContain('Theme: dark');
});

test('credentials are reported as loaded but never shown', async () => {
  const res = await request(createApp({ DB_USER: 'u', DB_PASSWORD: 'hidden-value' })).get('/');
  expect(res.text).toContain('DB credentials loaded: yes');
  expect(res.text).not.toContain('hidden-value');
});

test('voting increases the count', async () => {
  await request(app).post('/vote/cat');
  const res = await request(app).post('/vote/cat');
  expect(res.body.votes).toEqual({ cat: 2, dog: 0 });
});

test('voting for another animal is rejected', async () => {
  expect((await request(app).post('/vote/fish')).status).toBe(400);
});

test('healthz reports ok and the version', async () => {
  const res = await request(app).get('/healthz');
  expect(res.body).toMatchObject({ status: 'ok', version: 'test' });
});

test('metrics include requests and votes', async () => {
  await request(app).post('/vote/dog');
  const res = await request(app).get('/metrics');
  expect(res.text).toContain('votes_total{animal="dog"} 1');
  expect(res.text).toContain('http_requests_total{method="POST",route="/vote/:animal",status="200"} 1');
});

test('cleanup removes old vote history', async () => {
  await request(app).post('/vote/dog');
  expect((await request(app).post('/admin/cleanup?maxAgeSeconds=0')).body.removed).toBe(1);
});
