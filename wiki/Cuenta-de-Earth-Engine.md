*[English version](Earth-Engine-account)*

# Cómo crear tu cuenta de Google Earth Engine

Paso a paso: de la cuenta de Google a tu primer script, en unos 10–15 minutos.

**Google Earth Engine** (GEE) es una plataforma de Google para analizar en la nube imágenes de satélite y otros datos
geoespaciales (Landsat, Sentinel, MODIS, modelos de elevación, clima…). Para usarla necesitas **una cuenta de Google** y
**un proyecto de Google Cloud registrado en Earth Engine**.

> **¿Hace falta para usar MonitorEO?** No: sin cuenta propia, MonitorEO calcula con su cuenta compartida, y la
> [app de Earth Engine](App-de-Earth-Engine) se usa en el navegador sin cuenta. Con la tuya, los cálculos cuentan en la
> cuota de tu proyecto, puedes exportar a Google Drive y sigues calculando cuando gastes tus research EECUs de la
> cuenta compartida o si no responde un rato ([Conceptos](Conceptos#eecu-y-research-eecus)). También la necesitas para escribir tus propios
> scripts de Earth Engine, y para cualquier uso que no sea no comercial (ver abajo).

## 1. Antes de empezar

### Qué necesitas

- **Una cuenta de Google.** Sirve una de Gmail o una cuenta de Google creada con tu correo institucional (en
  https://accounts.google.com/signup → «Usar mi dirección de correo electrónico actual»). Si trabajas en una
  administración pública, Google exige la cuenta institucional de Google de tu organismo.
- **Un navegador actualizado.** Chrome funciona mejor con el editor de código de Earth Engine.

### Uso no comercial y uso comercial

Al registrarte, Google te pregunta qué uso vas a hacer:

| Uso | Para qué | Precio |
|---|---|---|
| **No comercial** | Docencia, aprendizaje e investigación (TFG, TFM, tesis, artículos…), ONG, uso personal sin ánimo de lucro | Gratuito |
| **Comercial** | Trabajos remunerados para empresas, consultoría, venta de productos y servicios | De pago |

Esta guía registra un proyecto **no comercial**, el de la investigación y la docencia. Según las
[condiciones de Google](https://earthengine.google.com/noncommercial/):

- **Las empresas** necesitan en general un proyecto comercial (*Paid usage*).
- **Una administración pública** solo puede usar Earth Engine gratis para investigación académica (artículos, tesis,
  informes), salvo las de países menos desarrollados y los gobiernos indígenas: la gestión operativa (seguimiento
  continuado, herramientas o productos para la gestión) y las pruebas internas necesitan un proyecto comercial.
- **El trabajo por encargo** o remunerado para administraciones o empresas tampoco es uso no comercial.

Google revisa cada caso. **La cuenta compartida de MonitorEO** es de un proyecto no comercial, así que vale para los
mismos usos: para la gestión operativa de una administración, el trabajo por encargo o el de una empresa, usa tu propio
proyecto comercial.

### Dos conceptos que vas a ver

- **Proyecto de Google Cloud**: el «contenedor» al que se asocian tu acceso a Earth Engine, tu cuota de cálculo y tus
  datos.
- **ID del proyecto** (*Project ID*): su nombre único, por ejemplo `ee-nombreapellido`. Lo usarás en tu código y en
  MonitorEO, y no se puede cambiar después.

## 2. Registro paso a paso

Las pantallas suelen salir en inglés y Google las cambia de vez en cuando: si ves algo ligeramente distinto, busca la
opción equivalente.

1. **Entra en la página de registro.** Abre https://code.earthengine.google.com/register e inicia sesión con tu cuenta
   de Google. Si tienes varias cuentas abiertas en el navegador, comprueba arriba a la derecha que estás en la
   correcta, o usa una ventana de incógnito.
2. **Elige el uso no comercial.** Cuando te pregunte cómo vas a usar Earth Engine, elige **Unpaid usage**
   (*Noncommercial*) y, como tipo de proyecto, el académico o de investigación (por ejemplo, **Academia & Research**).
3. **Crea tu proyecto de Google Cloud.** Elige **Create a new Google Cloud Project** y escribe un ID de proyecto: de 6
   a 30 caracteres, solo minúsculas, números y guiones, empezando por una letra (por ejemplo, `ee-nombreapellido`).
   Acepta los términos del servicio y continúa. (También puedes crearlo antes en la consola de Google Cloud,
   https://console.cloud.google.com/earth-engine, con **Create a Cloud project**, y elegirlo aquí.)

   > **Apunta el ID de tu proyecto**: lo necesitarás en el código (`ee.Initialize(project='…')`) y en MonitorEO.

   Algunas cuentas institucionales no permiten crear proyectos: si sale un error de permisos, pide al administrador de
   Google de tu organismo que te deje crearlos o que cree el proyecto; para tu uso personal o como estudiante, vale
   una cuenta personal de Google.
4. **Confirma el registro.** Revisa el resumen y pulsa **Confirm**. Se activa sola la Earth Engine API en tu proyecto,
   y el acceso queda habilitado al momento.
5. **Completa el cuestionario de verificación.** Google pide a todos los proyectos no comerciales un breve
   cuestionario (tipo de institución, uso previsto…). Si no te sale al terminar el registro, rellénalo en
   https://console.cloud.google.com/earth-engine/configuration. La verificación se renueva una vez al año: cuando
   toque, Google te avisará para que la confirmes de nuevo.
6. **Deja el nivel de cuota Community.** Si te pregunta por el nivel de cuota, elige **Community** (el que viene por
   defecto): es gratuito, no necesita tarjeta y da 150 EECU-horas de cálculo al mes, suficiente para empezar. Si más
   adelante necesitas más, puedes pasar a **Contributor** (1000 EECU-horas al mes), que pide asociar una cuenta de
   facturación aunque Google no cobra el uso no comercial ([Conceptos](Conceptos#eecu-y-research-eecus)).
7. **Comprueba que todo funciona.**
   - **En el Code Editor (JavaScript).** Abre https://code.earthengine.google.com, pulsa el icono de tu perfil (arriba
     a la derecha) → **Change Cloud Project** y elige tu proyecto. Pega este código en un script nuevo y pulsa **Run**:

     ```javascript
     // Prueba rápida: modelo digital de elevaciones SRTM
     var dem = ee.Image('USGS/SRTMGL1_003');
     Map.setCenter(-3.31, 37.05, 11);   // Sierra Nevada (Granada)
     Map.addLayer(dem, {min: 1000, max: 3400}, 'Elevación (m)');
     print('¡Earth Engine funciona!');
     ```

     Si ves el mapa de elevaciones y el mensaje en la consola, ya está.
   - **Desde Python.** Instala la librería con `pip install earthengine-api` (ya viene con MonitorEO) y ejecuta:

     ```python
     import ee
     ee.Authenticate()                            # solo la primera vez: se abre el navegador
     ee.Initialize(project='tu-id-de-proyecto')   # el ID que apuntaste en el paso 3
     print(ee.String('¡Earth Engine funciona!').getInfo())
     ```

     `ee.Authenticate()` guarda tus credenciales en el ordenador; después basta con `ee.Initialize(project='…')` al
     principio de cada script.

## 3. Tu proyecto en MonitorEO

En cada herramienta se da el **identificador del proyecto** (p. ej. `mi-proyecto-ee`), no su nombre visible. Si ya
usas el editor de código de Earth Engine, ya tienes un proyecto: es el que aparece arriba a la derecha.

Las credenciales se guardan una vez por ordenador (en `~/.config/earthengine/credentials`) y valen para todas las
herramientas:

- **QGIS**: pulsa **Authenticate…**, que abre el navegador para iniciar sesión, y elige tu proyecto en el menú de
  **Projects…** (o escribe el ID en **Project**) ([QGIS](QGIS)).
- **Asistente de IA**: en la configuración, **Use my Google account** y elige tu proyecto en la lista **Your
  project (optional)** (o **Another project… (write it)** y escribe el ID) ([Asistente](Asistente)).
- **Python y R**: `mo.init('tu-id-de-proyecto')` o `mo_init("tu-id-de-proyecto")`, tras `earthengine authenticate` en una terminal con el entorno de MonitorEO
  ([Python](Python#instalación));
  `mo.own_projects()` y `mo_projects()` listan tus proyectos ([Python](Python), [R](R)).
- **Línea de comandos y MCP**: `--project tu-id-de-proyecto` o la variable de entorno `EE_PROJECT`; `monitoreo
  projects` y la herramienta `own_projects` del MCP listan tus proyectos
  ([Línea de comandos](Línea-de-comandos), [MCP](MCP#paso-5-conectar-con-tu-cuenta-de-google-y-comprobar)).
- **App de Earth Engine**: no la necesita; calcula siempre con el proyecto de MonitorEO.

**La lista de tus proyectos.** Tras iniciar sesión, MonitorEO lista los proyectos de Google Cloud de tu cuenta
registrados en Earth Engine, para elegir uno. Google no deja que el inicio de sesión de Earth Engine liste todos tus
proyectos de Google Cloud (su cliente OAuth no tiene la API Resource Manager), así que MonitorEO lista los que
encuentra: el de `EE_PROJECT` o `earthengine set_project`, los de la CLI de Google Cloud, el `ee-<usuario>` que crea el
registro de Earth Engine, los de BigQuery y, si uno de ellos tiene activada la API Resource Manager, todos; de cada
uno pregunta a Earth Engine si está registrado, sin calcular nada. Si no está el tuyo, escríbelo; para registrar uno:
https://code.earthengine.google.com/register.

## 4. Problemas frecuentes

| Problema | Qué hacer |
|---|---|
| No me deja crear un proyecto (error de permisos) | Tu cuenta institucional tiene restricciones: pide permiso al administrador de Google de tu organismo o, si es para tu uso personal o como estudiante, usa una cuenta personal. |
| «Not signed up for Earth Engine or project is not registered» | Registra el proyecto en `https://code.earthengine.google.com/register?project=TU-ID`. |
| En Python, `ee.Initialize()` da error de proyecto | Indica siempre tu proyecto: `ee.Initialize(project='tu-id-de-proyecto')`. |
| El Code Editor usa otro proyecto | Icono de perfil → **Change Cloud Project** → elige el tuyo. |
| A final de mes todo va muy lento | Has agotado la cuota mensual y Earth Engine ha puesto el proyecto en modo restringido: calcula más despacio; la cuota se renueva el día 1 de cada mes ([Conceptos](Conceptos#eecu-y-research-eecus)). |

Más problemas de MonitorEO en [Problemas frecuentes](Problemas-frecuentes).

## Enlaces útiles

- Registro en Earth Engine: https://code.earthengine.google.com/register
- Code Editor: https://code.earthengine.google.com
- Configuración del proyecto: https://console.cloud.google.com/earth-engine/configuration
- Guía oficial de acceso: https://developers.google.com/earth-engine/guides/access

*Guía elaborada a partir de la documentación oficial de Google Earth Engine, consultada en noviembre de 2026. Google
puede cambiar el proceso: si algo no coincide, manda la documentación oficial.*
