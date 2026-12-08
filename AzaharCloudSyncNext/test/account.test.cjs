const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const os = require('node:os');
const path = require('node:path');
const { Service } = require('../src/service.cjs');
const { Google } = require('../src/google.cjs');
const emulator = require('../src/emulator.cjs');
const F = require('../src/files.cjs');
async function setup(t) {
  const root = await fs.mkdtemp(path.join(os.tmpdir(), 'acs-account-'));
  t.after(() => fs.rm(root, { recursive: true, force: true }));
  const oldClosed = emulator.closed; emulator.closed = async () => {};
  t.after(() => { emulator.closed = oldClosed; });
  let token = { access_token: 'old-token' }, writes = 0;
  const vault = { load: async () => token, save: async x => { token = x; writes++; }, clear: async () => { token = null; } };
  const s = new Service(root, vault, () => {}); await s.init();
  s.config.account = 'account-a'; s.config.email = 'a@example.test'; s.config.driveRoot = 'root-a';
  return { s, token: () => token, writes: () => writes };
}
function authorizeAs(t, account, failRoot = false) {
  const methods = { authorize: Google.prototype.authorize, json: Google.prototype.json, rootFolder: Google.prototype.rootFolder };
  t.after(() => Object.assign(Google.prototype, methods));
  Google.prototype.authorize = async function () { this.tokens = { access_token: 'candidate-token' }; await this.vault.save(this.tokens); };
  Google.prototype.json = async () => ({ user: { permissionId: account, emailAddress: 'a@example.test' } });
  Google.prototype.rootFolder = async function (config) { if (failRoot) throw Error('offline'); assert.equal(config.driveRoot, 'root-a'); return 'root-a'; };
}
test('desconectar elimina la sesión y conserva biblioteca, ROM, respaldos y vínculo de cuenta', async t => {
  const { s, token } = await setup(t);
  for (const dir of ['rom', 'backups']) { const p = path.join(s.root, 'games', 'game', dir, 'keep'); await fs.mkdir(path.dirname(p), {recursive:true}); await fs.writeFile(p, 'keep'); }
  const state = await s.disconnect();
  assert.equal(token(), null); assert.equal(state.connected, false);
  assert.equal(s.config.account, 'account-a'); assert.equal(s.config.driveRoot, 'root-a');
  assert.equal(await F.exists(path.join(s.root, 'games', 'game', 'rom', 'keep')), true);
  assert.equal(await F.exists(path.join(s.root, 'games', 'game', 'backups', 'keep')), true);
  s.google.json = async () => { throw Error('No debe consultar Drive desconectado'); };
  assert.equal((await s.refresh()).connected, false);
});
for (const marker of ['pending.json', 'session.json']) test('no desconecta con '+marker+' aunque el juego no esté en caché', async t => {
  const { s, token } = await setup(t);
  await F.atomic(path.join(s.root, 'games', 'not-cached', marker), { file: 'keep.zip' });
  await assert.rejects(s.disconnect(), /pendiente/);
  assert.equal(token().access_token, 'old-token');
  assert.equal(await F.exists(path.join(s.root, 'games', 'not-cached', marker)), true);
});
test('elegir otra cuenta no sustituye tokens ni crea una biblioteca en su Drive', async t => {
  const { s, token, writes } = await setup(t); authorizeAs(t, 'account-b');
  Google.prototype.rootFolder = async () => { throw Error('No debe crear carpetas'); };
  await assert.rejects(s.connect(), /misma cuenta/);
  assert.equal(token().access_token, 'old-token'); assert.equal(writes(), 0);
  assert.equal(s.config.driveRoot, 'root-a');
});
test('fallo antes de validar la biblioteca conserva la sesión anterior', async t => {
  const { s, token, writes } = await setup(t); authorizeAs(t, 'account-a', true);
  await assert.rejects(s.connect(), /offline/);
  assert.equal(token().access_token, 'old-token'); assert.equal(writes(), 0);
});
test('reconectar la misma cuenta reutiliza su biblioteca y publica los tokens validados', async t => {
  const { s, token, writes } = await setup(t); s.config.disconnected = true;
  authorizeAs(t, 'account-a'); s.refresh = () => s.current();
  const state = await s.connect();
  assert.equal(state.connected, true); assert.equal(s.config.driveRoot, 'root-a');
  assert.equal(token().access_token, 'candidate-token'); assert.equal(writes(), 1);
});

test('cancelar OAuth conserva la cuenta anterior y sus tokens', async t => {
  const { s, token, writes } = await setup(t); authorizeAs(t, 'account-a');
  Google.prototype.authorize = async () => { throw Error('Inicio de sesión cancelado.'); };
  await assert.rejects(s.connect(), /cancelado/);
  assert.equal(token().access_token, 'old-token'); assert.equal(writes(), 0);
  assert.equal(s.config.account, 'account-a');
});
