# Modo oscuro (MonitorEO Campo 0.5.1)

Estado: hecho en el antiguo repositorio de la app (`kampax/monitoreo-campo`, rama `modo-oscuro`, 2026-11-29) y llevado
a `monitoreo-obsnev/monitoreo` en el PR #232 (MonitorEO v0.3.98). Este documento explica qué cambia.

## Qué hace

En **Ajustes → Apariencia → Tema** se elige:

- **Automático (el del teléfono)**, el valor por defecto: claro u oscuro según el ajuste del sistema, y cambia en
  cuanto cambia el teléfono (también con el modo oscuro programado al anochecer).
- **Claro** u **Oscuro**: fijo, sea cual sea el del teléfono.

La elección se guarda en el teléfono (`localStorage`, clave `campo.theme`: `"auto"`, `"light"` o `"dark"`) y se
conserva al cambiar de idioma y al actualizar la app.

Al cambiar de tema cambian:

- los colores de la página;
- los controles y las ventanas emergentes de Leaflet;
- los ejes de los gráficos, también los que ya están dibujados;
- las barras del sistema (estado y navegación) en Android, y en el iPhone la barra de estado, el fondo y los diálogos
  nativos.

El mapa base (las teselas) no cambia.

## Por qué hacía falta código nativo

`style.css` ya traía colores oscuros dentro de `@media (prefers-color-scheme: dark)`, pero en Android nunca se
activaban. El tema nativo de la actividad es claro (`Theme.Material.Light.NoActionBar`), y con `targetSdk` 33 o más el
WebView le dice a la página `prefers-color-scheme: light` aunque el teléfono esté en oscuro. Por eso la página pregunta
a Android si el teléfono está en modo oscuro (`Android.systemDark()`). En el iPhone (WKWebView) y en el navegador,
`prefers-color-scheme` sí sigue al sistema.

## Archivos

| Archivo | Cambio |
|---|---|
| `app/src/main/assets/www/theme.js` | **Nuevo.** Lee el modo, decide claro u oscuro y pone `<html data-theme="light\|dark">`. Escucha los cambios del sistema y lanza el evento `campotheme` (`{mode, dark}`). Expone `window.CampoTheme` (`mode()`, `set(m)`, `apply()`, `isDark()`) y `window.campoSystemTheme()`, la función a la que llama Android |
| `index.html` | `theme.js` y `<meta name="theme-color">` en `<head>` (antes de dibujar la página, para que no destelle en blanco). Tarjeta **Apariencia** en Ajustes con el `<select id="theme-mode">` |
| `style.css` | Los colores oscuros pasan de `@media (prefers-color-scheme: dark)` a `:root[data-theme="dark"]`, con `color-scheme` para los controles nativos (listas desplegables, barras de desplazamiento). Reglas para Leaflet y para el aviso flotante en oscuro |
| `app.js` | Sección *Appearance*: une el selector con `CampoTheme`, llama a `native('setTheme', {mode, dark})` y vuelve a colorear los gráficos ya dibujados (`Chart.instances`, en `config.options`). `chartFor` toma de las variables CSS los colores de las marcas y de la cuadrícula |
| `en.js` | Seis textos en inglés: Apariencia, Tema, Automático (el del teléfono), Claro, Oscuro y la nota de la tarjeta |
| `MainActivity.java` | `Bridge.systemDark()`, síncrono (`@JavascriptInterface`). Método `setTheme` del puente → `applyTheme(dark)`, que pone los colores de las barras y el aspecto claro u oscuro de sus iconos (`WindowInsetsController` desde Android 11, `SYSTEM_UI_FLAG_LIGHT_*` antes) y el fondo del WebView. `onConfigurationChanged` avisa a la página (la actividad ya declara `uiMode` en `configChanges`, así que no se reinicia) |
| `ios/Campo/WebViewController.swift` | Método `setTheme` → `overrideUserInterfaceStyle` (`.dark`, `.light` o `.unspecified` en automático, para que `prefers-color-scheme` vuelva a seguir al teléfono) |
| `app/build.gradle` | `versionCode 9`, `versionName '0.5.1'` |
| `README.md`, `INTEGRACION.md` | La versión 0.5.1 y los métodos nuevos del puente |

### Métodos nuevos del puente

| Método | Hilo | Qué hace |
|---|---|---|
| `Android.systemDark()` | síncrono (solo Android) | `true` si el teléfono está en modo oscuro (`uiMode` de la configuración) |
| `setTheme` | UI | `{mode, dark}`. Android colorea las barras con `dark`; iOS fija el estilo de la interfaz con `mode` |

## Cómo se probó

- En el navegador, sirviendo `app/src/main/assets/www`:
  - automático sigue a `prefers-color-scheme`;
  - claro y oscuro se aplican y se guardan;
  - los gráficos ya dibujados cambian de color;
  - los textos en inglés salen y no falta ninguno.
- Android: `gradlew assembleRelease` compila sin errores y produce `MonitorEO-Campo-0.5.1.apk`, firmado con la clave
  de depuración (uso personal: no se instala encima de un APK de las releases, firmado con otra clave). **Falta
  probarlo en un teléfono.**
- iPhone: **no se compiló aquí** (hace falta macOS). Lo compila el workflow *Field app* de `monitoreo`
  (`.github/workflows/campo.yml`).

## Cómo llevarlo a `monitoreo`

Así se trajo en el PR #232, cuando la app se desarrollaba en su propio repositorio. Desde el 2026-12-03 se desarrolla en
`monitoreo`, en `campo/`, y un cambio así es una rama y un PR de `monitoreo` como los demás (`campo/README.md`).

`campo/` era un subárbol (git subtree) de este repositorio, y `campo/sync.py pull` traía los commits de su rama `main`.
Los pasos siguen la metodología del equipo (`monitoreo-change`):

1. **En el repositorio de la app**: unir `modo-oscuro` a `main` y subirla.
2. **En `monitoreo`**:
   - una rama desde `origin/main` (por ejemplo `campo-dark-mode`);
   - el issue `in progress` que anuncia el cambio;
   - `python campo/sync.py pull`, que trae los commits y copia el núcleo de `gee/`.
3. **Comprobar** que en la rama de `monitoreo` están todos los archivos de la tabla de arriba, y `python campo/sync.py
   check`.
4. **Documentación de `monitoreo`**:
   - una entrada en el changelog: *the field app with a dark mode*;
   - la página del wiki `Field-app` (español e inglés), con una línea sobre **Settings → Appearance**, después del
     merge.
5. **El PR a `main`.** Tras el merge, la release adjunta `MonitorEO-Campo-0.5.1.apk` y `.ipa`. Como la versión sube de
   0.5.0 a 0.5.1, el aviso de versión nueva de la app avisa a quien tenga la 0.5.0.

Si la rama se lleva a `monitoreo` antes de unirla a `main` de la app, hay que usar `sync.py pull` con esa rama:
`git subtree pull --prefix campo <repositorio de la app> modo-oscuro`. Después el núcleo se copia con
`python campo/sync.py core`.

### Posibles mejoras

- Oscurecer también el mapa base (por ejemplo con `filter: brightness(.8)` en `.leaflet-tile-pane`, o con teselas
  oscuras de otro proveedor, lo que supone revisar sus condiciones de uso).
- En Android 15, con `targetSdk 35`, la página se dibuja bajo las barras del sistema (de borde a borde) y el color de la
  barra de estado se ignora. Solo cambia el color de los iconos, así que la cabecera debería dejar el espacio de esa
  barra (`env(safe-area-inset-top)`), como ya hace la barra de navegación inferior.
