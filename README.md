# Azahar Cloud Sync 0.4.0 — versión de desarrollo

Aplicación nativa Python + Qt (PySide6), compatible por código con Windows x64 y
macOS Intel/Apple Silicon. Abre Azahar completo en su propia ventana, prepara el
guardado antes de jugar y sincroniza los archivos al cerrarse el emulador.
No se incrusta Azahar. La web anterior sigue siendo un prototipo independiente.

## Estado de esta entrega

Incluye código fuente, logo, pruebas, compiladores locales y un workflow de GitHub
Actions. **Este ZIP no contiene .exe ni .app compilados**. Las pruebas se han
realizado en Linux con dobles del transporte y de los procesos y una prueba Qt
sin pantalla. Falta validar OAuth, instalación y una sesión real en Windows y
macOS con la ROM de Carlos. No se incluyen ROM, firmware, claves de consola ni
credenciales OAuth. La firma de Windows y la notarización de macOS no están
configuradas; no se promete una distribución pública sin avisos del sistema.

## Preparación personal (importante para Carlos)

1. Lee `docs/MIGRACION.md`. Las ocho versiones de Inazuma ya se han copiado a la
   estructura nueva y a un respaldo, manteniendo la carpeta original.
2. Coloca los JSON OAuth de escritorio del mismo proyecto en `credentials/`:
   `credentials-windows.json` y/o `credentials-mac.json`.
3. Antes del primer inicio de sesión, abre Ajustes → Importar configuración de
   migración → `configuracion-migracion-carlos.json`.
4. Conecta Google. Se usará `drive.file`. El selector de Google debe autorizar los
   archivos migrados. Una carpeta no concede automáticamente acceso recursivo:
   selecciona los archivos solicitados. Si falta acceso, la app se detiene antes
   de escribir y no crea otra biblioteca paralela.
5. Actualiza la biblioteca y abre Inazuma → Vincular mi ROM. La app lee el Title
   ID del archivo. Confirma la misma edición y región antes de aplicar la partida.
6. Pulsa Jugar. Si falta Azahar se descarga la última versión estable oficial.
   Completa la configuración inicial del emulador si la solicita. Guarda desde
   el juego antes de cerrar Azahar. Espera al mensaje de sincronización.

Para un usuario nuevo sin migración, conectar Google crea una biblioteca propia.
No mezcles la configuración personal de Carlos con otra cuenta.

## Compilar ejecutables sin Python para el usuario final

El equipo que **compila** necesita Python 3.12 de python.org. La persona que
recibe el resultado solo necesita extraer el ZIP y abrir la app. Cada sistema
compila su propio ejecutable; PyInstaller no hace compilación cruzada.

Windows (PowerShell, desde la carpeta extraída):

```powershell
.\Build-Windows.ps1
```

macOS (Terminal, desde la carpeta extraída):

```bash
bash Build-Mac.command
```

Resultado: `release/AzaharCloudSync-Windows-x64.zip` o
`release/AzaharCloudSync-macOS-{arm64|x86_64}.zip`. Hay que compilar en un Mac de
cada arquitectura para las dos variantes, o usar el workflow incluido. Este
workflow se entrega sin ejecutar ni publicar repositorios. No subas los JSON
personales a un repositorio público.

La distribución contiene el ejecutable/.app y carpetas `games/` y `credentials/`.
Los JSON pueden colocarse en la carpeta `credentials/` junto a la aplicación tras
extraerla. Mantén todo el directorio del ejecutable Windows; no copies solo el EXE.
En macOS coloca también `credentials/` junto a `AzaharCloudSync.app`.

## Ejecutar desde código

```bash
python -m venv .venv
# Usa el python de .venv/Scripts en Windows, .venv/bin en Mac.
python -m pip install -r requirements.txt
python app.py
```

Ejecuta los dos últimos comandos con el intérprete del entorno virtual.

## Funciones implementadas

- Inicio de sesión Google OAuth con PKCE y bucle local; tokens en Credential
  Manager/Keychain. No hay contraseñas ni tokens en config.json ni Drive.
- Biblioteca por juego y ROM en Drive; caché local hasta liberar espacio.
- Filtros Todos / Descargados / En la nube; sin favoritos ni búsqueda de biblioteca.
- Catálogo público de libretro para elegir título, región y carátula. La identidad
  viene del Program ID de la ROM, nunca de la portada o del nombre del archivo.
- Importa imágenes base NCSD/NCCH `.cci`, `.3ds` y `.cxi`; `.3ds` se copia como
  `.cci`. No elimina cifrado. CIA, compresión, DLC y actualizaciones necesitan
  prepararse con Azahar y no se importan automáticamente en esta versión.
- Descarga oficial de Azahar por sistema, selección explícita de asset,
  comprobación SHA-256 publicada por GitHub, instalación por versiones y retorno
  a la versión previa. No modifica la versión activa durante una sesión.
- Azahar en ventana independiente, seguimiento de proceso; en Mac usa `open -W`
  para esperar a la aplicación real. Limpia el entorno Qt del ejecutable empaquetado.
- Guardados nativos, versiones inmutables verificadas, respaldo previo a sustituir
  la partida, detección de divergencias y elección explícita desde Historial.
- Cierre anómalo: conserva los archivos existentes y las versiones pendientes.
  Sin red, conserva los ZIP locales y pending.json; se reintenta desde la ficha.
- Liberar espacio borra exclusivamente la ROM gestionada en este equipo.

## Rutas y límites

Datos de Cloud Sync: `%LOCALAPPDATA%/AzaharCloudSync` en Windows y
`~/Library/Application Support/AzaharCloudSync` en macOS. El emulador se instala
en `emulator/installations/{version}`. Las ROM se conservan en `games/{id}/rom`.
La caché de versiones y los respaldos están en `sync/{cuenta}/{biblioteca}/{id}`.

Se respeta la carpeta **nativa** de datos de Azahar: `%APPDATA%/Azahar` o
`~/Library/Application Support/Azahar` (y XDG si ya existe en Mac). Se detecta
`user/` portátil si existe junto al emulador. No se inventa una opción CLI
`--user-dir`: el código oficial revisado no la ofrece. Para una instalación
personalizada, selecciona su carpeta real en Ajustes; esto no reconfigura Azahar.

Se detecta la carpeta SDMC por Title ID y, si no existe, se utiliza la identidad
por defecto de ceros. Si hay varias identidades o ubicaciones se detiene y pide
seleccionar la correcta. Para dudas, abre el juego en Azahar y usa su opción de
abrir ubicación de guardado, luego selecciona esa carpeta en Cloud Sync.

Esta versión sincroniza el guardado nativo de la aplicación base. No sincroniza
estados rápidos, extdata, DLC, actualizaciones, NAND completa, firmware, claves,
mods, controles o ajustes gráficos. Los juegos que guardan datos adicionales
requieren un perfil de guardado específico antes de usarlos.

Juega en un solo equipo a la vez. No hay un bloqueo distribuido absoluto entre
ordenadores: las ramas de historial evitan sobrescribir avances simultáneos y
requieren elegir en Historial. Cloud Sync necesita conexión para preparar cada
sesión; continuar sin conexión al inicio no está implementado. El fallo de red al
cerrar sí queda pendiente. Mantén Cloud Sync abierto durante toda la sesión.

Los archivos `library.json` y `latest.json` no se usan como punteros mutables en
Drive. Los heads del grafo de ZIP verificables son la autoridad para evitar
perder una subida concurrente. La biblioteca local es solo una caché.

## Pruebas

```bash
python -m pip install -r requirements-build.txt
python -m pytest -q
```

Ver `docs/VALIDACION.md`. Estas pruebas no equivalen a certificar una sesión real
con Azahar en los dos sistemas.

Proyecto independiente; no está afiliado a Azahar ni a Nintendo. Azahar se
obtiene de su repositorio oficial y conserva su propia licencia. La interfaz
usa PySide6 (LGPL/GPL/comercial según Qt); no se está incorporando el código del
emulador a esta aplicación. Carátulas: repositorio libretro-thumbnails.
