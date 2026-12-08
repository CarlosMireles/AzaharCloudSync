# Privacidad de Azahar Cloud Sync Next — borrador para revisión

**No publicar sin completar el responsable, el contacto, el dominio y la fecha, revisar la distribución final y comprobar las obligaciones aplicables al responsable. No constituye una verificación de Google.**

Responsable: [COMPLETAR IDENTIDAD DEL RESPONSABLE].
Contacto de privacidad y soporte: [COMPLETAR CORREO PÚBLICO].
Página del proyecto: [COMPLETAR URL DEL DOMINIO VERIFICADO].
Última actualización: [COMPLETAR FECHA].

## Datos y finalidad

Azahar Cloud Sync Next es una aplicación de escritorio para organizar juegos y sincronizar partidas entre dispositivos mediante la cuenta de Google que el usuario autoriza. Consulta el correo y el identificador de usuario devueltos por Google Drive para mostrar la cuenta y evitar mezclar bibliotecas.

Con el permiso `drive.file`, crea y gestiona archivos de su biblioteca: imágenes de juego seleccionadas por el usuario, partidas, carátulas, títulos, identificadores del juego e historial. El historial contiene fechas, nombre del dispositivo, sumas de integridad y relaciones entre avances para detectar conflictos y recuperar partidas.

## Almacenamiento y proveedores

Los juegos y las partidas se transfieren directamente entre la aplicación del usuario y su Google Drive. No se envían a un servidor de almacenamiento del desarrollador. Se conservan copias locales de los juegos descargados, la biblioteca, los respaldos y los avances pendientes.

Los tokens que permiten mantener la sesión se almacenan cifrados con Electron `safeStorage` y el almacén nativo del sistema. La aplicación no solicita ni almacena la contraseña de Google. La configuración OAuth incorporada identifica a la aplicación y es distinta de esos tokens personales.

La aplicación consulta servicios de GitHub para obtener versiones de Azahar y su catálogo de carátulas. Esos proveedores reciben los datos de conexión necesarios para atender las solicitudes, incluida la dirección IP. Google procesa la autorización y las transferencias a Drive conforme a sus políticas. El código de esta entrega no incorpora publicidad ni analítica de uso, ni envía registros de diagnóstico automáticamente al desarrollador.

## Control, conservación y eliminación

Los archivos de Drive se conservan hasta que el usuario los elimina. El historial mantiene varias partidas y consume espacio en su cuenta. **Liberar espacio** elimina únicamente la ROM local gestionada por la aplicación.

**Desconectar** elimina los tokens guardados en ese equipo, pero mantiene el vínculo de la cuenta y los archivos locales para poder recuperar la biblioteca con la misma cuenta. Si existen partidas pendientes, la aplicación pide sincronizarlas o recuperarlas antes de desconectar. Esta acción no revoca los permisos de otros dispositivos.

El usuario puede retirar los permisos desde las conexiones de su cuenta de Google. Para eliminar sus datos, puede gestionar los archivos de la biblioteca en Drive y los datos locales de la aplicación por separado. Debe recuperar los avances pendientes antes de borrar los datos locales. Para consultas o solicitudes sobre el tratamiento de datos, utiliza el contacto indicado al principio.

## Uso de datos de Google

Los datos obtenidos mediante las API de Google se utilizan únicamente para las funciones de biblioteca, sincronización y recuperación descritas. No se venden ni se usan para publicidad o entrenamiento de modelos. El uso y la transferencia de datos recibidos mediante las API de Google estarán sujetos a la [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), incluidos los requisitos de Limited Use cuando sean aplicables.

Antes de publicar, completar los aspectos que correspondan a la operación real del responsable: fundamento del tratamiento, destinatarios y transferencias, ejercicio de derechos, conservación y canal de reclamaciones. Las prácticas publicadas deben coincidir con la versión que se distribuya.
