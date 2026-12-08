# Distribución con inicio de sesión Google incorporado

## Estado

El código posterior a la build 8 incorpora la configuración OAuth en los paquetes, conserva el proyecto de las instalaciones existentes y permite desconectar la sesión local. La release build 8 no se modifica y todavía utiliza su configuración anterior. Este documento no certifica que Google haya aprobado la aplicación ni que se hayan compilado nuevos paquetes.

El usuario final no necesita un proyecto en Google Cloud, un JSON ni una carpeta `credentials`. Abre la app, pulsa **Conectar con Google**, elige su cuenta y autoriza `drive.file`. La app crea o recupera la biblioteca en el Drive de esa cuenta. Windows y Mac deben usar clientes del mismo proyecto para reconocer la misma biblioteca.

## Configuración que hace el desarrollador una vez

1. Prepara un proyecto de **producción** separado del proyecto de pruebas, como indica Google. Habilita Google Drive API. No necesitas un servidor de la app ni una cuenta de servicio.
2. En Google Auth Platform configura la audiencia **Externa**. Define el nombre, icono, correo de soporte y contacto del desarrollador. Usa **Azahar Cloud Sync Next** de forma coherente.
3. Publica una página pública que explique la app y enlace a su política de privacidad. Completa y revisa `PRIVACY_DRAFT.md` antes de publicarla. Usa un dominio cuya propiedad puedas verificar y aloja la política en el mismo dominio que la página principal.
4. Configura únicamente `https://www.googleapis.com/auth/drive.file` como permiso de Drive. Es no sensible; no equivale al permiso de acceso completo `drive` y no necesita esa verificación de permisos restringidos. Completa la verificación de marca que corresponda para mostrar nombre e icono. No se garantiza una aprobación ni un plazo.
5. Crea dos clientes de tipo **Aplicación de escritorio**, uno para Windows y otro para Mac, dentro de ese mismo proyecto. El callback de la app utiliza una IP de bucle local con puerto temporal y PKCE. No crees un cliente web ni una cuenta de servicio para estos paquetes.
6. Mientras pruebas, añade las cuentas externas a los usuarios de prueba. Tras validar el flujo, configura la audiencia para producción y completa la publicación/verificación correspondiente. En modo Testing los refresh tokens de este permiso caducan normalmente a los siete días: no es el estado final deseado.

## Incorporar los clientes en GitHub Actions

En el repositorio: **Settings → Secrets and variables → Actions → New repository secret**.

| Nombre | Valor |
| --- | --- |
| `ACS_OAUTH_WINDOWS_JSON` | Contenido completo del JSON descargado del cliente de escritorio Windows. |
| `ACS_OAUTH_MAC_JSON` | Contenido completo del JSON descargado del cliente de escritorio Mac. |

No uses tokens de usuario, `google-token.enc`, claves de cuenta de servicio ni archivos de configuración de tu biblioteca. No pegues esos datos en issues ni commits. Los clientes de escritorio son clientes públicos: el identificador y el `client_secret` de escritorio se podrán extraer del ejecutable; guardar los JSON como secretos de compilación evita volcarlos por accidente en el código o los registros, pero no los vuelve secretos en el dispositivo. La protección de la sesión depende de PKCE y de los tokens personales cifrados.

El script `scripts/prepare-oauth.cjs` exige ambos JSON, verifica que pertenecen al mismo proyecto y escribe exclusivamente los campos de identificación de la app en `build/oauth-client.json`. Electron Builder lo incorpora como recurso de la aplicación antes de firmar el paquete de Mac. El archivo generado está ignorado por Git. No se distribuye una carpeta de credenciales para que el usuario la rellene.

Para compilar localmente, define esas dos variables de entorno en tu terminal sin pegarlas en scripts versionados y ejecuta:

```bash
npm ci
node scripts/prepare.cjs
npm run dist
node scripts/package.cjs
```

`npm run dist` prepara OAuth primero y falla si falta configuración. Compila en el sistema y arquitectura de destino.

## Compilar y validar sin publicar una release

En **Actions → Next desktop validation and packages → Run workflow**, selecciona `main` y deja `publish` desmarcado. Se generan artefactos para Windows x64, Mac arm64 y Mac Intel. La comprobación de arranque exige que el recurso OAuth exista y sea válido, sin iniciar sesión con una cuenta real durante CI.

Los pushes a `main` ejecutan pruebas, sin crear releases. El workflow de Python anterior queda disponible solo como compilación manual y no publica releases automáticamente.

Antes de habilitar una distribución pública, valida con esos paquetes:

- Primer inicio en una cuenta nueva: no aparece selector de JSON ni configuración OAuth manual.
- Autorización en el navegador, cancelación y reintento; sin credenciales de otro usuario incluidas en el ZIP.
- Un usuario A crea su biblioteca y otro usuario B crea una diferente en otro perfil de sistema. B no ve la biblioteca de A.
- La misma cuenta recupera su biblioteca al usar Windows y Mac con los clientes del mismo proyecto.
- Añadir ROM, importar un guardado, jugar, guardar dentro del juego, cerrar Azahar y confirmar la subida real.
- Desconectar elimina la sesión del equipo, conserva archivos y permite volver a la misma cuenta. Se bloquea mientras hay una sesión o subida pendiente, incluso si el juego no está en la caché.
- Elegir otra cuenta en el mismo perfil local no reemplaza los tokens anteriores ni escribe en la biblioteca ajena. Esta versión vincula cada perfil local a una cuenta; cambiar de persona requiere otro usuario del sistema. La gestión de varios perfiles dentro de la app queda fuera de esta entrega.
- Volver a abrir la app y renovar acceso; recuperación tras revocar el permiso desde Google; red interrumpida y guardados pendientes.

Solo después de la validación real y de completar Google Cloud, crea la variable de repositorio **`ACS_PUBLIC_OAUTH_READY=true`**. Es una declaración manual del responsable, no una comprobación automática de Google. Permite ejecutar el workflow con `publish=true` para crear una **nueva prerelease**; no sustituye la build 8. La firma comercial de Windows y la notarización de Mac siguen siendo tareas independientes pendientes.

## Bibliotecas existentes y proyecto de producción

El permiso `drive.file` y las propiedades privadas de los archivos están ligados a la aplicación. Un proyecto nuevo no adquiere automáticamente acceso a los archivos que creó otro proyecto.

Por eso la app **prioriza el `oauth-client.json` existente** sobre el recurso incorporado al actualizar. Tus tokens, carpetas, copias y partidas se mantienen vinculados al proyecto anterior. No borres ese archivo para cambiar al proyecto de producción: podría dejar tu biblioteca fuera del alcance del nuevo cliente o crear otra biblioteca.

Los usuarios nuevos utilizan el cliente de producción incorporado. Para adoptar una biblioteca antigua desde otro proyecto habrá que diseñar y validar una migración independiente con respaldo. Esta entrega no migra ni mueve tus partidas de Drive.

## Desconexión y eliminación

**Desconectar** cierra la sesión exclusivamente en este equipo. Conserva el correo y el identificador de cuenta como vínculo de la biblioteca local para impedir mezclar personas, además de las ROM y los respaldos. No elimina archivos de Drive ni revoca otras sesiones.

Para retirar el permiso globalmente, el usuario puede gestionarlo en las conexiones de su cuenta de Google. Revocarlo puede afectar a otros dispositivos. Los archivos de Drive y los datos locales se eliminan por separado y por decisión del usuario, después de recuperar los avances pendientes.

## Referencias oficiales

- [OAuth para aplicaciones de escritorio y PKCE](https://developers.google.com/identity/protocols/oauth2/native-app)
- [Permisos de Drive y drive.file](https://developers.google.com/workspace/drive/api/guides/api-specific-auth)
- [Preparación de producción](https://developers.google.com/identity/protocols/oauth2/production-readiness/policy-compliance)
- [Verificación de marca, dominio y privacidad](https://developers.google.com/identity/protocols/oauth2/production-readiness/brand-verification)
- [Caducidad de refresh tokens](https://developers.google.com/identity/protocols/oauth2#expiration)
