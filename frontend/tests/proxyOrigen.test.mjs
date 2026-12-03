import assert from 'node:assert/strict';
import { createServer as createHttpServer } from 'node:http';
import { once } from 'node:events';
import test from 'node:test';
import { createServer, loadConfigFromFile } from 'vite';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));

test('el proxy API conserva Host y Origin para la frontera de origen del backend', async () => {
  const backend = createHttpServer((request, response) => {
    response.setHeader('Content-Type', 'application/json');
    response.end(JSON.stringify({ host: request.headers.host, origin: request.headers.origin ?? null }));
  });
  backend.listen(0, '127.0.0.1');
  await once(backend, 'listening');
  let vite;
  try {
    const loaded = await loadConfigFromFile({ command: 'serve', mode: 'test' }, `${root}vite.config.ts`);
    assert(loaded);
    const proxyConfig = loaded.config.server.proxy['/api'];
    assert.equal(typeof proxyConfig, 'object');
    vite = await createServer({
      ...loaded.config,
      configFile: false,
      root,
      logLevel: 'silent',
      server: {
        ...loaded.config.server,
        host: '127.0.0.1',
        port: 0,
        watch: null,
        hmr: false,
        proxy: { '/api': { ...proxyConfig, target: `http://127.0.0.1:${backend.address().port}` } },
      },
    });
    await vite.listen();
    const host = `127.0.0.1:${vite.httpServer.address().port}`;
    for (const origin of [`http://${host}`, 'https://externo.invalid', null]) {
      const response = await fetch(`http://${host}/api/comprobar-cabeceras`, {
        method: 'POST', headers: origin ? { Origin: origin } : {},
      });
      assert.equal(response.status, 200);
      const headers = await response.json();
      assert.equal(headers.host, host, 'Host debe ser el que ve el navegador');
      assert.equal(headers.origin, origin, 'el proxy no debe inventar ni reemplazar Origin');
    }
  } finally {
    await vite?.close();
    backend.closeAllConnections();
    await new Promise((resolve, reject) => backend.close(error => error ? reject(error) : resolve()));
  }
});
