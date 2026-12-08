const fs = require('node:fs/promises');
const path = require('node:path');
const { desktopClient } = require('../src/oauth-config.cjs');

async function prepareOAuth(env = process.env, platform = process.platform, cwd = process.cwd()) {
  const target = path.join(cwd, 'build', 'oauth-client.json');
  // Never reuse a previous build's client after a missing/invalid configuration.
  await fs.rm(target, { force: true });
  const inputs = [env.ACS_OAUTH_WINDOWS_JSON, env.ACS_OAUTH_MAC_JSON];
  if (inputs.some(x => !x)) throw Error('Faltan ACS_OAUTH_WINDOWS_JSON y ACS_OAUTH_MAC_JSON. Configura ambos clientes de escritorio antes de compilar para usuarios.');
  let clients;
  try { clients = inputs.map(x => desktopClient(JSON.parse(x))); }
  catch { throw Error('Los clientes OAuth no son JSON válidos de aplicaciones de escritorio.'); }
  if (clients[0].installed.project_id !== clients[1].installed.project_id) {
    throw Error('Windows y macOS deben usar clientes del mismo proyecto de Google Cloud.');
  }
  if (!['darwin', 'win32'].includes(platform)) throw Error('Compila el paquete público en Windows o macOS.');
  await fs.mkdir(path.dirname(target), { recursive: true });
  await fs.writeFile(target, JSON.stringify(clients[platform === 'darwin' ? 1 : 0], null, 2) + '\n', { mode: 0o600 });
  return target;
}
if (require.main === module) prepareOAuth().then(() => console.log('Configuración OAuth de escritorio incorporada.')).catch(e => { console.error(e.message); process.exitCode = 1; });
module.exports = { prepareOAuth };
