# Azahar Cloud Sync Next

Nueva aplicación independiente de la versión Python/Qt. Windows x64, macOS Apple Silicon y macOS Intel. Interfaz HTML/CSS original de la propuesta aprobada dentro de Electron. Sin Python instalado.

## Abrir la aplicación

Descomprime el ZIP de tu sistema y abre la aplicación. Coloca tus credenciales OAuth de escritorio en credentials/credentials-mac.json o credentials/credentials-windows.json, o selecciónalas cuando pulses Conectar Drive. Habilita Google Drive API en el proyecto de Google Cloud y añade tu cuenta como usuario de prueba si sigue en modo pruebas.

Google abre el navegador del sistema. Solo se solicita drive.file. La aplicación crea su propia carpeta **Azahar Cloud Sync Next** y sus archivos: no utiliza Google Picker para adoptar las carpetas antiguas. La carpeta azahar anterior y los guardados de Inazuma no se modifican. Esta versión no migra automáticamente aquella biblioteca.

Añade tu ROM desde «Añadir juego», confirma el título, la región y la carátula. El identificador se lee de la cabecera NCCH/NCSD. CIA y formatos cifrados/comprimidos no se convierten automáticamente.

Al jugar, se verifica la ROM, se recupera el avance de Drive y se abre Azahar en una ventana separada. Guarda desde el juego y cierra Azahar para subir la partida. Cloud Sync debe permanecer abierto. Si la subida falla, queda una copia pendiente en este equipo. Desde la ficha puedes importar una partida local, recuperar una sesión interrumpida y consultar/restaurar el historial. Liberar espacio elimina solo la ROM local.

Azahar se detecta en /Applications en Mac o se descarga del repositorio oficial si falta; también puede elegirse desde Ajustes. Se comprueba el SHA-256 publicado por GitHub. Las actualizaciones conservan la instalación anterior. Si hay varias carpetas de datos de Azahar, elige la correcta desde Ajustes. Se respaldan las partidas locales antes de reemplazarlas. Los save states y extdata no se sincronizan en esta primera versión; se sincroniza el guardado nativo del juego.

## Descargas (alpha 2)

Las ROM y Azahar se descargan sin límite de duración total mientras llegan datos. Se espera hasta 30 segundos para conectar y hasta 2 minutos sin progreso antes de reintentar. Se conservan los fragmentos en archivos .part para reanudar, también después de cerrar y volver a abrir la app. Cada descarga se verifica antes de sustituir la copia local. La pantalla indica la etapa, los MB y el porcentaje cuando se conoce el tamaño.

## Directorios

Código: AzaharCloudSyncNext/ (en la rama next del repositorio). Datos Mac: ~/Library/Application Support/AzaharCloudSyncNext/. Datos Windows: %APPDATA%/AzaharCloudSyncNext/. Google cifra los tokens mediante el llavero nativo del sistema. Las credenciales OAuth y los tokens no forman parte del código distribuido.

Drive: Azahar Cloud Sync Next/games/{title-id}/rom/game.cci, metadata.json, cover.png y saves/versions/ (ZIPs y registros inmutables). Cada versión incluye los padres del grafo; dos avances concurrentes se conservan y requieren una elección explícita.

Puedes revisar la interfaz sin Google desde **Ajustes → Ver biblioteca de ejemplo**. Esta vista no accede a Drive ni modifica partidas. «Salir de la demostración» vuelve a tu biblioteca real.

## Desarrollo y comprobaciones

Node 22 o superior. npm ci; node scripts/prepare.cjs; npm test; npm start. npm run demo abre los mismos componentes con seis juegos de ejemplo y sin acceso a Drive. npm run smoke arranca Electron, verifica filtros, estantería horizontal, ficha y carátulas de almacenamiento, y guarda una captura en la carpeta Demo/verification. npm run dist genera el paquete nativo del equipo.

GitHub Actions ejecuta las pruebas y arranca el paquete final en Windows y ambos tipos de Mac. La autorización con una cuenta real y una sesión real de Azahar requieren validación en el equipo del usuario. Estos controles automáticos no equivalen a haber probado una partida real.

Los paquetes Mac tienen firma ad hoc de desarrollo, sin certificado Developer ID ni notarización de Apple. Windows no lleva firma comercial. La aprobación inicial del sistema no equivale a una validación de la cuenta Google ni de una partida real.
