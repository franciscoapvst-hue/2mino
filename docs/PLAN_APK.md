# Empaquetar 2mino como APK (Android)

Cómo llegar de la web actual a un `.apk`/`.aab` publicable en Google Play.

---

## Qué se eligió y por qué

2mino es una SPA que ya funciona bien en móvil. Para llevarla a Android hay
tres caminos:

| Opción | Qué es | Veredicto |
|---|---|---|
| **TWA** (Trusted Web Activity) | Chrome corre el sitio a pantalla completa, sin barra de direcciones. Es la vía **oficial de Google** para publicar una PWA en Play | ✅ **elegida** |
| Capacitor | WebView propio + puente a APIs nativas | Solo si hiciera falta algo nativo (notificaciones push, compras in-app) |
| Cordova | Lo mismo pero legacy | ❌ |

**Por qué TWA:** no duplica código ni build. La app publicada es el mismo
sitio; cada deploy actualiza el APK sin resubir nada a Play. Para un juego
que ya es 100% web y en tiempo real, cualquier otra cosa es mantener dos
productos.

**Su límite, para tenerlo claro:** el TWA no da nada nativo. Sin push
notifications, sin compras in-app de Play, sin acceso a archivos. El día que
haga falta alguna de esas, se migra a Capacitor — y el manifest y los iconos
de acá se reusan igual.

---

## Lo que ya está hecho

- ✅ `public/manifest.webmanifest` — nombre, colores, `display: standalone`,
  `scope` y `start_url`. Bubblewrap lee de acá casi toda la configuración.
- ✅ Iconos 192, 512 y **maskable** 512 (`scripts/generar-iconos.mjs`, misma
  ficha del favicon). El maskable va a sangre y con la ficha encogida al 78%:
  Android recorta con la forma de cada launcher —círculo, squircle— y sin esa
  zona segura le come los bordes.
- ✅ `<link rel="manifest">` en `index.html`.
- ✅ HTTPS con certificado válido (Caddy).

Con eso, **la web ya es instalable** desde Chrome ("Añadir a pantalla de
inicio") aunque nunca se compile el APK.

---

## Lo que falta, y quién lo hace

### 1. Herramientas (en tu máquina — no están instaladas)

```bash
# JDK 17 y Android SDK
# Lo más simple: instalar Android Studio, que trae ambos.
# Después:
npm install -g @bubblewrap/cli
```

Bubblewrap pide `JAVA_HOME` y `ANDROID_HOME` la primera vez y se los guarda.

### 2. Decidir el nombre de paquete

Es **permanente**: una vez publicado en Play no se puede cambiar sin crear
una app nueva. Convención de dominio invertido:

```
online.2mino.app
```

### 3. Generar el proyecto

```bash
bubblewrap init --manifest https://2mino.online/manifest.webmanifest
bubblewrap build
```

El `build` produce `app-release-signed.apk` y el `.aab` para Play.

### 4. La clave de firma (esto lo haces tú, no yo)

Bubblewrap crea o pide un **keystore** con contraseña. Esa clave:

- Es lo único que prueba que una actualización viene de vos. **Si se pierde,
  no se puede volver a actualizar la app en Play** — hay que publicar una
  nueva con otro nombre de paquete.
- Guardala con respaldo, fuera del repo. `.gitignore` ya cubre `*.keystore`
  si la dejás en la raíz, pero mejor que ni ande cerca.

No manejo contraseñas de firma: ese paso es tuyo.

### 5. Digital Asset Links — el paso que más se olvida

Sin esto el TWA abre **con la barra de direcciones de Chrome a la vista**, y
se ve como un navegador disfrazado en vez de una app.

Bubblewrap imprime el contenido de `assetlinks.json` al terminar el build
(lleva el SHA-256 de tu certificado). Hay que publicarlo en:

```
https://2mino.online/.well-known/assetlinks.json
```

Como el frontend se sirve estático, alcanza con dejarlo en
`public/.well-known/assetlinks.json` y deployar. **Verificar después del
deploy** que responde 200 y con `Content-Type: application/json`.

> ⚠️ Si usás **Play App Signing** (lo normal y recomendado), el SHA-256 que
> va en `assetlinks.json` es el de **Play**, no el de tu keystore local. Sale
> de Play Console → Configuración → Integridad de la app. Confundirlos es la
> causa #1 de "el TWA muestra la barra del navegador".

---

## Estado real del entorno (probado el 2026-08-12)

Se instaló Bubblewrap y se corrió contra esta máquina. Lo que se encontró:

| | |
|---|---|
| Bubblewrap CLI | ✅ instalado (`npm i -g @bubblewrap/cli`) |
| Android SDK | ✅ completo en `%LOCALAPPDATA%\Android\Sdk` — `cmdline-tools/latest`, `build-tools/36.0.0`, platforms android-35 y android-37.0 |
| JDK 17 | ❌ **no está** |
| Manifest en producción | ✅ `200 application/manifest+json` |

### El bloqueo: Bubblewrap exige JDK 17

`bubblewrap doctor` rechaza el JDK 25 que Android Studio trae en `jbr`:

```
ERROR Unsupported jdk version. Please download "OpenJDK 17(LTS)"
```

Y no hay ningún otro JDK instalado en el sistema.

**La salida más simple es dejar que Bubblewrap instale el suyo.** En el primer
uso pregunta *"Do you want Bubblewrap to install the JDK (recommended)?"* — con
responder **Y** lo descarga y lo configura solo. No hay que instalar nada a
mano.

> Si `doctor` también se queja del `androidSdkPath`, es un efecto secundario
> del JDK inválido: el SDK de esta máquina está completo. Volver a correr
> `bubblewrap doctor` una vez resuelto el JDK.

### Por qué estos comandos los corres tú

Bubblewrap es **interactivo de punta a punta**: pregunta por el JDK, después
por dominio, nombre, id de paquete, colores e iconos, y al final por la
contraseña del keystore. En una terminal sin entrada estándar falla con
`ERR_USE_AFTER_CLOSE: readline was closed`, así que no se puede automatizar.

## Los comandos

```bash
bubblewrap init --manifest https://2mino.online/manifest.webmanifest
```

Casi todo lo toma del manifest; alcanza con aceptar lo que propone. Las
respuestas que importan:

| Pregunta | Respuesta |
|---|---|
| ¿Instalar el JDK? | **Y** — resuelve el bloqueo de arriba |
| Domain | `2mino.online` |
| Application name | `2mino — Dominó dominicano online` |
| Short name | `2mino` |
| Application ID | `online.2mino.app` — **permanente**, no se cambia después de publicar |
| Display mode | `standalone` |
| Theme / status bar color | `#0a0f0d` |
| Icon URL | `https://2mino.online/icon-512.png` |
| Maskable icon URL | `https://2mino.online/icon-maskable-512.png` |
| Signing key | crear uno nuevo, con una contraseña **tuya** |

```bash
bubblewrap build      # genera el .apk (para probar) y el .aab (para Play)
bubblewrap install    # opcional: lo instala en un teléfono conectado por USB
```

### Después del build: assetlinks.json

Bubblewrap imprime su contenido al terminar. Va en
`public/.well-known/assetlinks.json`, se deploya, y se verifica que responda
200 en `https://2mino.online/.well-known/assetlinks.json`.

Sin eso el TWA abre **con la barra de Chrome a la vista**. Y lo de más arriba:
si usas Play App Signing, el SHA-256 es el de **Play**, no el de tu keystore
local.

---

## Alternativa sin instalar nada: PWABuilder

Si no querés instalar Android Studio para probar:

1. Entrar a <https://www.pwabuilder.com>
2. Pegar `https://2mino.online`
3. Descargar el paquete de Android

Genera el mismo TWA por detrás y te da el `assetlinks.json`. Sirve perfecto
para una primera prueba en tu teléfono; para publicar en serio conviene igual
tener Bubblewrap local, porque el build queda versionado y repetible.

---

## Antes de subir a Play

- [ ] **Cuenta de desarrollador** — pago único de US$25.
- [ ] **Política de privacidad accesible** — ya existe (`/privacidad`), y es
      requisito duro.
- [ ] **Clasificación de contenido** — el cuestionario de Play. Ojo con la
      sección de juego: 2mino **no** tiene apuestas ni premios en dinero, y
      responderlo mal sube la clasificación de edad sin motivo.
- [ ] **Capturas y ficha** — mínimo 2 capturas por formato, ícono 512 (ya
      está) y un gráfico destacado de 1024×500.
- [ ] **Probar el APK firmado en un teléfono real** antes de subir: instalar
      por USB y confirmar que **no** aparece la barra de Chrome (si aparece,
      es `assetlinks.json`).

---

## Un detalle específico de este juego

El TWA **no funciona sin conexión**: si el teléfono no tiene datos, muestra
la pantalla de error de Chrome. Para 2mino eso es casi correcto —es
multijugador en tiempo real, sin conexión no hay partida— pero la pantalla de
error de Chrome es fea y desconcierta.

Si en algún momento molesta, la solución es un **service worker** que cachee
el cascarón de la app y muestre una pantalla propia de "sin conexión". No es
requisito del TWA y hoy no existe; se agrega cuando haga falta.

**Cuidado si se agrega:** un service worker que cachee respuestas de `/api/`
rompería el juego —mostraría estados de partida viejos— y también los WS. Solo
debe cachear el cascarón estático (HTML, JS, CSS, iconos), nunca la API.
