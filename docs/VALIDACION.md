# Validación y comprobaciones pendientes

Comprobado en entorno Linux de desarrollo:
- Historial de guardados, restauración con respaldo, divergencias, sincronización
  con transporte simulado y fallos de subida (pruebas heredadas y ampliadas).
- Lectura binaria Program ID NCSD/NCCH; rechazo de archivos inválidos/DLC.
- Selección de assets Windows x64 y macOS universal y rechazo de Windows ARM.
- Rechazo de rutas ZIP peligrosas y enlaces fuera de la extracción.
- Portabilidad de nombres y bloqueo de rutas reservadas Windows.
- Comandos de lanzamiento de Windows y macOS y limpieza del entorno Qt.
- Construcción de ventana Qt y callbacks en el hilo principal, sin pantalla.
- Inspección real de ocho versiones de Inazuma y verificación de sus 16 copias.

Pendiente de ejecutar en los equipos del usuario:
- Compilación .exe, .app arm64 y .app Intel.
- OAuth, selector Google Picker y acceso de los dos clientes al mismo proyecto.
- Descarga/extracción real de cada paquete oficial, primera configuración de
  Azahar, permisos del sistema y primer arranque con la ROM.
- Detección efectiva de la carpeta de partida de la edición concreta de Inazuma.
- Guardar/cerrar en Windows y continuar en Mac, y el recorrido inverso.
- Corte de red al cerrar, reinicio de Cloud Sync y reintento de pendientes.
- Actualización y retorno a la versión anterior en cada sistema.

No se ha ejecutado Azahar, no se ha iniciado sesión como el usuario desde el
código nativo, no se ha modificado una partida local del usuario, y no se han
compilado ejecutables nativos en este entorno Linux.
