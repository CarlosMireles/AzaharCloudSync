const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { desktopClient, ensureOAuthClient } = require('../src/oauth-config.cjs');
const { prepareOAuth } = require('../scripts/prepare-oauth.cjs');
const F = require('../src/files.cjs');
const client = (name = 'windows', project = 'test-project') => ({ installed: {
  client_id: name + '.apps.googleusercontent.com', project_id: project, client_secret: 'test-desktop-client'
}});
async function tmp(t) {
  const p = await fs.mkdtemp(path.join(os.tmpdir(), 'acs-oauth-config-'));
  t.after(() => fs.rm(p, { recursive: true, force: true }));
  return p;
}
test('el paquete incorpora solo identificadores de aplicación, nunca tokens personales', () => {
  const data = client();
  data.access_token = 'must-not-distribute';
  data.installed.refresh_token = 'must-not-distribute';
  assert.deepEqual(desktopClient(data), client());
  assert.throws(() => desktopClient({ web: data.installed }));
  assert.throws(() => desktopClient({ type: 'service_account', private_key: 'x' }));
});
test('primer inicio usa OAuth incorporado sin selector ni configuración manual', async t => {
  const root = await tmp(t), bundle = path.join(root, 'resources', 'oauth-client.json');
  await F.atomic(bundle, client());
  assert.equal(await ensureOAuthClient({ root, bundledPath: bundle }), 'bundled');
  assert.deepEqual(await F.readJSON(path.join(root, 'oauth-client.json')), client());
});
test('actualizar no sustituye el proyecto OAuth de una biblioteca existente', async t => {
  const root = await tmp(t), bundle = path.join(root, 'bundle.json');
  await F.atomic(path.join(root, 'oauth-client.json'), client('old', 'old-project'));
  await F.atomic(bundle, client('new', 'new-project'));
  assert.equal(await ensureOAuthClient({ root, bundledPath: bundle }), 'existing');
  assert.equal((await F.readJSON(path.join(root, 'oauth-client.json'))).installed.project_id, 'old-project');
});
test('sin configuración no pide al usuario crear Google Cloud ni selecciona un JSON', async t => {
  await assert.rejects(ensureOAuthClient({ root: await tmp(t) }), /compilación no incluye/);
});
test('Windows y ambos Mac incorporan el cliente correcto del mismo proyecto', async t => {
  const cwd = await tmp(t), env = { ACS_OAUTH_WINDOWS_JSON: JSON.stringify(client('windows')), ACS_OAUTH_MAC_JSON: JSON.stringify(client('mac')) };
  for (const [platform, expected] of [['win32', 'windows'], ['darwin', 'mac']]) {
    const file = await prepareOAuth(env, platform, cwd);
    assert.equal((await F.readJSON(file)).installed.client_id, expected + '.apps.googleusercontent.com');
  }
});
test('un build sin clientes o con proyectos distintos falla y elimina residuos de otro build', async t => {
  const cwd = await tmp(t), target = path.join(cwd, 'build', 'oauth-client.json');
  await F.atomic(target, client('stale'));
  await assert.rejects(prepareOAuth({}, 'win32', cwd), /Faltan/);
  assert.equal(await F.exists(target), false);
  await assert.rejects(prepareOAuth({ACS_OAUTH_WINDOWS_JSON: JSON.stringify(client('windows')), ACS_OAUTH_MAC_JSON: JSON.stringify(client('mac', 'different-project'))}, 'darwin', cwd), /mismo proyecto/);
  assert.equal(await F.exists(target), false);
});
