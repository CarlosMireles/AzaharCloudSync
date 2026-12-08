# Azahar Cloud Sync Next

Tu biblioteca y tus partidas entre Windows y macOS, en tu propio Google Drive.

## Empezar

1. Extrae el ZIP completo. En Windows conserva todos los archivos y carpetas junto al ejecutable. En Mac abre la aplicación incluida.
2. Abre **Azahar Cloud Sync Next** y pulsa **Conectar con Google**.
3. En el navegador, selecciona tu cuenta y acepta el permiso para los archivos que gestiona la aplicación. Vuelve a la app. No necesitas crear un proyecto de Google Cloud ni seleccionar un JSON.
4. Pulsa **Añadir juego**, selecciona tu ROM y confirma título, región y carátula. La carpeta `games` junto a la aplicación es opcional: puedes colocar archivos ahí antes de importarlos.
5. Pulsa **Jugar**. La app recupera el juego y la partida, y prepara Azahar si hace falta. Azahar se abre en una ventana independiente.
6. Guarda desde el propio juego y cierra Azahar. Mantén Cloud Sync abierto y espera a que termine de subir la partida antes de continuar en otro equipo.

En el otro ordenador, utiliza la misma cuenta de Google. La app recuperará tu biblioteca. Los archivos ocupan espacio en esa cuenta de Drive.

## Tus partidas

- **Importar partida local:** descomprime el ZIP si lo tienes y selecciona la carpeta exacta que contiene los archivos del guardado de ese juego y edición. No selecciones un BAT.
- **Historial:** permite consultar y recuperar avances. Si dos dispositivos tienen avances diferentes, elige el que quieras continuar.
- **Sincronizar pendientes / Recuperar sesión pendiente:** permiten recuperar una subida fallida o una sesión interrumpida. No borres los datos locales mientras quede un avance pendiente.
- **Liberar espacio:** elimina la ROM gestionada en este ordenador; conserva las partidas, los respaldos y los archivos de Drive.

Juega en un solo equipo a la vez. Se sincroniza el guardado nativo del juego base; no los save states, extdata, actualizaciones ni DLC.

## Cuenta y desconexión

Cada persona usa su propia cuenta de Google y su propia biblioteca. Desde **Ajustes → Desconectar** puedes eliminar la sesión guardada en este equipo. Los archivos se conservan. Se bloquea la desconexión mientras exista una partida o sesión pendiente.

Para recuperar esta biblioteca, vuelve a conectar la misma cuenta. El perfil local queda vinculado a ella: para usar una persona diferente en el mismo ordenador, utiliza otro usuario del sistema. Desconectar no revoca los permisos en otros dispositivos; eso se gestiona desde las conexiones de tu cuenta de Google.

## Si hay un problema

Consulta la etapa que aparece en el error y abre **Ajustes → Abrir carpeta de datos y registros** para localizar `errors.log`. No compartas ROM, tokens ni archivos personales de sesión en un informe público.

Si aparece «Esta compilación no incluye la conexión con Google», el paquete no ha sido configurado correctamente por su desarrollador; solicita un paquete corregido. No necesitas configurarlo tú.

Los paquetes de desarrollo no tienen firma comercial de Windows ni notarización de Apple. No se incluyen juegos, firmware ni claves. La aplicación es independiente de Nintendo y del equipo de Azahar.
