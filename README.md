<p align="center">
  <img src="AzaharCloudSyncNext/renderer/assets/logo.png" alt="Icono de Azahar Cloud Sync Next" width="96">
</p>

# Azahar Cloud Sync Next

**Tu biblioteca de Nintendo 3DS y tus partidas, entre Windows y macOS.**

Aplicación de escritorio que organiza tus juegos en Google Drive, conserva las ROM que quieras en cada equipo y prepara la partida antes de abrir **Azahar**. Cuando guardas dentro del juego y cierras el emulador, Cloud Sync crea una copia del avance y la sube a Drive.

La interfaz utiliza **Electron, HTML, CSS y JavaScript**, con una biblioteca horizontal de carátulas. Los paquetes publicados incluyen el entorno de ejecución: **no necesitas instalar Python ni Node.js para usarlos**.

> **Versión de referencia: [alpha 2 · build 8](https://github.com/CarlosMireles/AzaharCloudSync/releases/tag/next-v1.0.0-alpha.2-build.8).** Es una versión de pruebas. Los controles automáticos de lógica y arranque no sustituyen la validación con tu cuenta de Google y una sesión real de Azahar.

## Inicio de sesión incorporado: código posterior a la build 8

La rama `main` prepara los futuros paquetes para **Conectar con Google sin seleccionar JSON**. Cada usuario autoriza su cuenta y utiliza su propio Drive. La sesión se puede desconectar desde Ajustes; se bloquea si quedan partidas o sesiones pendientes. El perfil local conserva su vínculo con la misma cuenta para impedir mezclas.

**La build 8 descargable todavía no incluye estos cambios.** No se ha publicado una nueva release ni completado la configuración/verificación de producción de Google. El desarrollador debe incorporar ambos clientes de escritorio al compilar y validar el acceso con cuentas reales. Consulta la [guía de producción](AzaharCloudSyncNext/docs/GOOGLE_PRODUCTION.md) y el [borrador de privacidad](AzaharCloudSyncNext/docs/PRIVACY_DRAFT.md).

Las instalaciones existentes conservan su cliente OAuth y su biblioteca: no se trasladan automáticamente a otro proyecto de Google Cloud.

## Descargas

Descarga el ZIP correspondiente a tu equipo desde la release de referencia:

| Sistema | Paquete |
| --- | --- |
| Windows de 64 bits, x64 | [Descargar para Windows](https://github.com/CarlosMireles/AzaharCloudSync/releases/download/next-v1.0.0-alpha.2-build.8/AzaharCloudSyncNext-win-x64-1.0.0-alpha.2.zip) |
| Mac con Apple Silicon, arm64 | [Descargar para Mac Apple Silicon](https://github.com/CarlosMireles/AzaharCloudSync/releases/download/next-v1.0.0-alpha.2-build.8/AzaharCloudSyncNext-mac-arm64-1.0.0-alpha.2.zip) |
| Mac con procesador Intel, x64 | [Descargar para Mac Intel](https://github.com/CarlosMireles/AzaharCloudSync/releases/download/next-v1.0.0-alpha.2-build.8/AzaharCloudSyncNext-mac-x64-1.0.0-alpha.2.zip) |

La release incluye [SHA256SUMS.txt](https://github.com/CarlosMireles/AzaharCloudSync/releases/download/next-v1.0.0-alpha.2-build.8/SHA256SUMS.txt) para comprobar la integridad de los paquetes. Los enlaces **Source code** de GitHub contienen el código, no la aplicación lista para abrir.

Los paquetes Windows no tienen firma comercial. Los de macOS tienen firma de desarrollo *ad hoc*, sin certificado Developer ID ni notarización de Apple; el sistema puede mostrar un aviso al abrirlos.

## Qué puedes hacer

- **Organizar la biblioteca** con carátulas, fichas y los filtros **Todos / Descargados / En la nube**.
- **Añadir un juego** desde tu archivo local, consultar el catálogo de títulos y carátulas y confirmar su edición y región.
- **Identificar cada juego por su Title ID**, leído de la ROM, sin deducirlo de su nombre o de la portada.
- **Guardar la ROM en Drive** y conservar una copia local hasta que decidas liberar espacio.
- **Preparar la partida y abrir Azahar** en su propia ventana, con sus funciones habituales.
- **Sincronizar el guardado nativo** al cerrar Azahar y conservar versiones anteriores para restaurarlas.
- **Importar una partida local** o recuperar una sesión o subida pendiente desde la ficha del juego.
- **Detectar o descargar Azahar** desde su repositorio oficial y gestionar sus actualizaciones mediante copias separadas.
- **Revisar el diseño sin Google** desde **Ajustes → Ver biblioteca de ejemplo**. Esta vista no accede a Drive ni modifica partidas reales.

## Primer inicio de la build 8 publicada

1. **Descomprime el ZIP completo.** Abre `Azahar Cloud Sync Next.exe` en Windows o `Azahar Cloud Sync Next.app` en Mac. En Windows, conserva los recursos y DLL junto al ejecutable; no copies únicamente el EXE.
2. **Prepara Google Cloud una vez:** habilita Google Drive API y crea un cliente OAuth de tipo **Aplicación de escritorio**. Para usar ambos sistemas, utiliza sus clientes de escritorio dentro del mismo proyecto de Google Cloud. Si la aplicación está en pruebas, añade las cuentas que vayan a utilizarla como usuarios de prueba.
3. **Añade tus credenciales.** Puedes seleccionarlas cuando pulses **Conectar Drive**, o colocar el JSON junto a la aplicación en `credentials/credentials-windows.json` o `credentials/credentials-mac.json`, según el sistema.
4. **Inicia sesión en el navegador.** La app solicita el permiso `drive.file` y crea su biblioteca **Azahar Cloud Sync Next**. En el otro equipo, conecta la misma cuenta y utiliza credenciales del mismo proyecto de Google Cloud.
5. **Pulsa Añadir juego**, selecciona tu ROM y confirma título, región y carátula. Marca si quieres conservar una copia en ese equipo.
6. **Prepara Azahar desde Ajustes o pulsa Jugar.** La app intenta localizar una instalación compatible y, si falta, descarga una versión estable oficial. Puedes elegir manualmente el ejecutable y la carpeta de datos cuando uses una instalación personalizada.

Las carpetas `credentials` y `games` del ZIP están **junto a** la aplicación, fuera del paquete `.app` en Mac. La carpeta `games` del ZIP sirve para colocar archivos antes de importarlos: no es la caché gestionada por Cloud Sync.

No se incluyen ROM, firmware, claves de consola ni credenciales OAuth. La aplicación no convierte automáticamente juegos cifrados ni prepara los archivos de sistema que pueda necesitar Azahar.

## Cómo funciona una sesión

1. Cloud Sync comprueba que no haya otra instancia de Azahar utilizando las partidas y revisa los avances pendientes.
2. Descarga y verifica la ROM si no está disponible localmente.
3. Prepara el emulador y recupera la versión de la partida que corresponde continuar. Antes de sustituir un guardado local, crea un respaldo.
4. Abre Azahar en una **ventana independiente**. Cloud Sync permanece abierto durante la sesión.
5. **Guarda desde el propio juego y cierra Azahar.** Cloud Sync copia los archivos de guardado y sube el nuevo avance a Drive.
6. Espera al resultado de la sincronización antes de continuar en otro equipo.

Cerrar el emulador **no obliga al juego a guardar**: debes guardar dentro del juego antes de salir.

Si la subida falla, el ZIP local y el marcador de sincronización pendiente se conservan. Puedes reintentarlo desde la ficha del juego o desde **Ajustes → Sincronizar pendientes**. Si existe una sesión interrumpida, usa **Recuperar sesión pendiente**.

Si dos equipos han creado avances diferentes, la app conserva las versiones y pide una elección desde **Historial**. No decide qué partida mantener únicamente por su fecha. Se recomienda jugar en un solo equipo a la vez; no hay un bloqueo distribuido absoluto entre ordenadores.

### Importar una partida que ya tienes

Abre la ficha del juego y pulsa **Importar partida local**. Selecciona la **carpeta que contiene los archivos reales del guardado**, de ese mismo juego y edición.

Si dispones de un ZIP, descomprímelo primero y selecciona la carpeta que contiene los archivos de la partida, no el ZIP, un script `.bat` ni la carpeta general de todos los juegos. La importación publica un nuevo avance; se aplicará al preparar la siguiente sesión.

Las bibliotecas de versiones anteriores **no se migran automáticamente**. Next utiliza su propia carpeta de Drive y sus propios datos locales.

## Archivos y almacenamiento

### Datos locales de Cloud Sync

| Sistema | Carpeta de datos |
| --- | --- |
| Windows | `%APPDATA%\AzaharCloudSyncNext\` |
| macOS | `~/Library/Application Support/AzaharCloudSyncNext/` |

Puedes abrir esta ubicación desde **Ajustes → Abrir carpeta de datos y registros**.

Dentro de esa carpeta:

| Ruta | Contenido |
| --- | --- |
| `config.json` | Preferencias, cuenta y ubicaciones configuradas. |
| `oauth-client.json` | Copia local de las credenciales de escritorio seleccionadas. |
| `google-token.enc` | Tokens de sesión cifrados mediante Electron `safeStorage` y el almacén nativo del sistema. |
| `library.json` | Caché de la biblioteca de Drive. |
| `games/{title-id}/rom/game.cci` | ROM local gestionada por la aplicación. |
| `games/{title-id}/saves/` | Copias ZIP de partidas descargadas o pendientes de subir. |
| `games/{title-id}/backups/` | Respaldos de guardados locales antes de restaurar otro avance. |
| `games/{title-id}/history.json` | Caché del historial del juego. |
| `games/{title-id}/pending.json` y `session.json` | Seguimiento de una subida pendiente o una sesión interrumpida, cuando corresponda. |
| `emulator/versions/{version}/` | Instalaciones de Azahar gestionadas por Next. |
| `errors.log` | Registro de errores para diagnóstico. |

Los archivos que **Azahar utiliza mientras juegas** están en su carpeta nativa de datos, no en la caché anterior. Next busca la ubicación de guardado por Title ID. Si encuentra varias identidades o ubicaciones, debes elegir la correcta desde Ajustes o desde la ficha del juego. Seleccionar una carpeta en Cloud Sync no cambia la configuración interna de Azahar.

**Liberar espacio** elimina la ROM gestionada en ese equipo. Conserva el juego en Drive, las partidas y los respaldos. No elimina el archivo original que seleccionaste al añadir el juego.

### Biblioteca de Google Drive

La raíz se llama **Azahar Cloud Sync Next**. Su estructura es:

| Ruta dentro de la raíz | Contenido |
| --- | --- |
| `games/{title-id}/metadata.json` | Identidad, título, región y referencias a los archivos del juego. |
| `games/{title-id}/cover.png` | Carátula elegida, cuando está disponible. |
| `games/{title-id}/rom/game.cci` | ROM que descargarán los equipos. |
| `games/{title-id}/saves/versions/*.zip` | Copias de los archivos de guardado. |
| `games/{title-id}/saves/versions/save-{uuid}.json` | Registro de cada avance: fecha, dispositivo, checksum y versiones de las que procede. |

Los avances se publican como archivos independientes. Las referencias entre versiones permiten detectar partidas que han evolucionado por separado y conservar ambas hasta resolver el conflicto.

## Descargas de la alpha 2

Las descargas de ROM y Azahar **no tienen un límite de duración total mientras avanzan**. El control de tiempo distingue entre:

- **Conexión:** hasta 30 segundos para recibir respuesta.
- **Inactividad:** hasta 2 minutos sin recibir nuevos datos antes de interrumpir el intento.

La app realiza hasta dos reintentos automáticos, mantiene los fragmentos `.part` para intentos posteriores y solicita continuar desde el punto recibido cuando el servidor lo admite. Si el servidor devuelve el archivo completo, reinicia el fragmento en lugar de concatenar datos incorrectos.

La pantalla muestra la etapa, los MB y el porcentaje cuando se conoce el tamaño. Antes de sustituir un archivo local, se comprueba su integridad. La ROM también se valida con su SHA-256 y su Title ID; el paquete de Azahar se comprueba contra el SHA-256 publicado por su release oficial.

## Límites de esta versión

- Se importan juegos base `.cci`, `.3ds` y `.cxi` con cabecera NCSD/NCCH válida. La copia gestionada se almacena como `game.cci`; el archivo de origen se conserva.
- No se importan automáticamente CIA, formatos comprimidos, actualizaciones ni DLC.
- Se sincroniza el **guardado nativo del juego base**. No se sincronizan *save states*, extdata, NAND completa, claves, firmware, mods, controles ni configuración gráfica.
- Un juego que utiliza datos adicionales fuera de su carpeta de guardado necesita una adaptación específica.
- Se necesita conexión para preparar una sesión con la versión de Drive. El inicio de una sesión completamente sin conexión no está implementado.
- El catálogo ayuda a localizar título y carátula, pero debes confirmar la edición y región. La portada no determina la identidad del juego.
- Azahar se ejecuta por separado: no se integra su ventana dentro de Cloud Sync.
- Los cambios de cuenta, las instalaciones personalizadas y las bibliotecas antiguas requieren revisión; no se mezclan automáticamente.

## Desarrollo

El código activo está en la **rama [`main`](https://github.com/CarlosMireles/AzaharCloudSync/tree/main)**, dentro de [`AzaharCloudSyncNext/`](https://github.com/CarlosMireles/AzaharCloudSync/tree/main/AzaharCloudSyncNext). Los archivos Python/Qt que quedan en la raíz corresponden al desarrollo anterior; no son el punto de entrada de Next.

Para trabajar en la versión actual, usa Node.js 22 y npm:

```bash
git clone --branch main https://github.com/CarlosMireles/AzaharCloudSync.git
cd AzaharCloudSync/AzaharCloudSyncNext
npm ci
node scripts/prepare.cjs
npm start
```

La preparación copia las fuentes locales y recupera las carátulas de referencia con sus checksums. No descarga ROM. El acceso al repositorio requiere una cuenta autorizada si permanece privado.

| Comando | Función |
| --- | --- |
| `npm run demo` | Abre la biblioteca de ejemplo sin acceso a Drive. |
| `npm test` | Ejecuta las pruebas de lógica, archivos, OAuth simulado y transferencias. |
| `npm run smoke` | Comprueba el arranque y los componentes principales de la interfaz con datos de ejemplo. |
| `npm run dist` | Prepara OAuth incorporado y genera el paquete nativo. Requiere `ACS_OAUTH_WINDOWS_JSON` y `ACS_OAUTH_MAC_JSON`, del mismo proyecto. |
| `node scripts/package.cjs` | Organiza los nuevos ZIP con la aplicación, `games` y el LEEME, sin carpeta de credenciales. Se ejecuta después de compilar. |

### Organización del código

Todas estas rutas son relativas a `AzaharCloudSyncNext/`:

| Ruta | Responsabilidad |
| --- | --- |
| `renderer/` | Interfaz HTML/CSS/JavaScript, catálogo y recursos visuales. |
| `src/main.cjs` / `src/preload.cjs` | Ventana de Electron y puente de operaciones con aislamiento de contexto. |
| `src/service.cjs` | Biblioteca, preparación de sesiones, importación, historial y sincronización. |
| `src/google.cjs` | OAuth de escritorio y operaciones de Google Drive. |
| `src/download.cjs` | Descargas con control de inactividad, reanudación, progreso y verificación. |
| `src/files.cjs` | Identificación de ROM, ZIP, restauración con respaldo y relaciones entre avances. |
| `src/emulator.cjs` | Detección, instalación, actualización y seguimiento de Azahar. |
| `scripts/` | Preparación de recursos, empaquetado y comprobación del ejecutable. |
| `test/` | Pruebas automáticas. |

### Validación y distribución

La build 8 superó **31 pruebas automáticas**, además del arranque del paquete con una biblioteca de ejemplo y con un primer inicio vacío, en Windows x64, macOS Apple Silicon y macOS Intel. Entre las comprobaciones están las descargas lentas, los cortes de conexión, la reanudación, la conservación de archivos anteriores y el CSS de la propuesta visual.

El [workflow de Next](https://github.com/CarlosMireles/AzaharCloudSync/blob/main/.github/workflows/next-build.yml) ejecuta las pruebas en `main` y, al lanzarlo manualmente, genera paquetes por sistema con OAuth incorporado y verifica la firma de desarrollo de Mac. Publicar una nueva prerelease requiere una ejecución manual explícita y declarar validada la configuración de producción. Las pruebas utilizan archivos y servicios de prueba; **no certifican por sí solas una sesión real con Google y Azahar**.

Para actualizar la app, cierra la anterior y extrae el paquete nuevo completo. Los datos se mantienen en la carpeta local de Next, separada del ejecutable. No borres esa carpeta si quieres conservar configuración, ROM, respaldos o avances pendientes.

Si necesitas diagnosticar un fallo, comprueba la versión en Ajustes y consulta `errors.log`. Al comunicar un problema, indica el sistema, la versión y la etapa mostrada; no adjuntes credenciales OAuth, tokens ni ROM.

## Créditos

- [Azahar](https://github.com/azahar-emu/azahar): emulador que se descarga desde su repositorio oficial, con su propia licencia.
- [Electron](https://github.com/electron/electron): entorno de la aplicación de escritorio.
- [libretro-thumbnails](https://github.com/libretro-thumbnails/Nintendo_-_Nintendo_3DS): catálogo de referencia y carátulas.
- [Fontsource](https://github.com/fontsource/fontsource): fuentes DM Sans y Nunito Sans incluidas localmente con sus licencias.

Proyecto independiente, sin afiliación con Nintendo ni con el equipo de Azahar. Los nombres, marcas y carátulas pertenecen a sus respectivos titulares.
