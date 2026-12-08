const path = require('node:path');
const { atomic, exists, readJSON } = require('./files.cjs');

// Desktop clients are public application identifiers, never user sessions.
function desktopClient(data) {
  const c = data?.installed;
  if (!c || typeof c.client_id !== 'string' ||
      !/^[a-zA-Z0-9_-]+\.apps\.googleusercontent\.com$/.test(c.client_id) ||
      typeof c.project_id !== 'string' || !/^[a-zA-Z0-9_-]+$/.test(c.project_id) ||
      typeof c.client_secret !== 'string' || !c.client_secret.trim()) {
    throw Error('Configuración OAuth de escritorio inválida. Contacta con el desarrollador.');
  }
  // Only these application fields may enter a distributed package.
  return { installed: { client_id: c.client_id, project_id: c.project_id, client_secret: c.client_secret } };
}

async function ensureOAuthClient({ root, bundledPath, legacyPath }) {
  const local = path.join(root, 'oauth-client.json');
  // Preserve the client/project that owns an existing library and its tokens.
  if (await exists(local)) return 'existing';
  if (bundledPath && await exists(bundledPath)) {
    await atomic(local, desktopClient(await readJSON(bundledPath)));
    return 'bundled';
  }
  if (legacyPath && await exists(legacyPath)) {
    const data = await readJSON(legacyPath);
    require('./google.cjs').credentials(data);
    await atomic(local, data);
    return 'legacy';
  }
  throw Error('Esta compilación no incluye la conexión con Google. Descarga un paquete configurado por el desarrollador. No necesitas crear un proyecto de Google Cloud.');
}

module.exports = { desktopClient, ensureOAuthClient };
