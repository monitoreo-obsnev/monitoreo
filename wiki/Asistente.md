*[English version](Assistant)*

# Asistente de IA

El asistente es una forma más sencilla de usar el [servidor MCP](MCP): un chat en una ventana propia, en tu
ordenador, con el modelo de lenguaje de MonitorEO, **Claude Sonnet 5.5** de Anthropic, que funciona en la nube a
través de MonitorEO, sin instalar nada ni tener cuenta ni clave; o, si lo prefieres, con un modelo abierto que funciona
en tu propio ordenador (con [Ollama](https://ollama.com)), que responde peor (ver [Qué modelo](#qué-modelo)). Le pides en lenguaje natural lo que quieres calcular, por ejemplo *"Serie mensual del NDVI en el
Parque Nacional de Doñana en 2024"*. Los textos de la ventana pueden estar en español o en inglés: elígelo en la lista de idioma de arriba a la derecha (**English** / **Español**), que se recuerda para la próxima vez (por defecto, el idioma de tu navegador). Puedes escribir en español o en inglés: el asistente responde en el idioma de cada pregunta. Con la ventana en español, los títulos de los resultados, sus tablas, **Cómo se calcula** y las gráficas de las tendencias y de las superficies por clase también están en español, y el asistente nombra los botones como los ves (**Consultar píxel**, **Comparar con**, **Crear informe**); este manual los nombra en inglés (**Query pixel**, **Compare with**, **Create report**). El informe tiene su propio idioma: ver [Informe](#informe). El asistente busca el área, elige la variable y el sensor, lanza el cálculo,
muestra los mapas de Earth Engine (pinchando en un píxel, su valor y su serie temporal) y reúne los resultados en un
informe para imprimir o guardar en PDF.

**El asistente no interpreta los resultados.** Las cifras, gráficas y mapas van directamente a tu pantalla y al
informe. Al modelo solo le llega un acuse de recibo ("calculado y mostrado"), sin los valores, así que no puede
describirlos ni sacar conclusiones. Las anomalías estandarizadas, la recuperación tras una perturbación, los mapas de
cambios, la superficie por clase y la severidad de los incendios (sus episodios, S95, RRT, hectáreas de cada clase y año...) son la excepción: se muestran y van al informe como los demás, y
al modelo le llegan también sus valores, para decir qué episodios, tiempos o años hay (de las anomalías, primero los pasos más
recientes: si una serie larga no cabe, se quedan fuera los más antiguos y el modelo lo sabe). De los pasos de una serie que solo
ven una parte de la región, al modelo le llegan el número de imágenes y los satélites, para que responda si un año es
fiable sin adivinarlos. Si el resultado tiene avisos o pasos así, le llegan también los filtros de píxel que se aplicaron
y las notas de sus datos, para que explique los huecos con ellos y no con una suposición sobre el lugar. De un mapa de tendencia se le dice qué píxeles
muestra y, si ninguno es significativo, el aviso que lo dice. Si se lo pides, responde que la interpretación corresponde a personal técnico. Sí
aconseja sobre qué variable, sensor, periodo o herramienta conviene, con la información del catálogo de MonitorEO,
responde preguntas sobre MonitorEO con este manual (la wiki), lee los documentos que le subas para entender tu
pregunta (un informe que replicar, una tabla de tus parcelas: ver [Tus documentos](#tus-documentos-informes-y-tablas))
y, si algo no se puede hacer con el asistente, te dice qué otra herramienta de MonitorEO lo hace.

Usa las mismas herramientas que el [servidor MCP](MCP), con los mismos resultados. La diferencia es para quién está
pensado:

| | Asistente | MCP con Claude u otro asistente |
|---|---|---|
| Modelo de lenguaje | El de MonitorEO en la nube (Claude Sonnet 5.5) o uno abierto en tu ordenador (Ollama) | El de tu cliente: Claude, etc. |
| Los resultados | Se muestran, sin interpretar | El asistente los lee y los explica |
| Informes | HTML para imprimir o guardar en PDF | Lo que pidas al asistente |
| Herramientas | Las de cálculo, las descargas de GeoTIFF y las exportaciones a Google Drive | Todas, también la publicación en el visor (administradores) |
| Instalación | Un instalador (doble clic en Windows; en macOS, doble clic o una orden en el Terminal; una orden en Ubuntu); con el modelo de MonitorEO, nada más que descargar; con uno de tu ordenador (opcional), el asistente lo descarga la primera vez | Paquete de Python y un cliente MCP |

## Dónde se calcula

- **Los cálculos**, en Google Earth Engine, con la **cuenta compartida de MonitorEO** o, si escribes tu proyecto en
  **Settings** (la configuración), con **tu cuenta de Google y tu proyecto** de Google Cloud (cuentan en su cuota), igual que en
  QGIS, Python o el MCP. Ojo: según las condiciones de Google, la gestión operativa de una administración necesita un
  proyecto comercial de Earth Engine, no uno de uso no comercial como el de la cuenta compartida (ver
  [Cuenta de Earth Engine](Cuenta-de-Earth-Engine#uso-no-comercial-y-uso-comercial)).
- **El modelo de lenguaje**, por defecto el de MonitorEO: **Claude Sonnet 5.5**, de Anthropic, a través del servidor
  de MonitorEO (no hace falta cuenta ni clave). Recibe el texto de la conversación (con el de
  tus documentos) y las cifras de las anomalías, la recuperación, los mapas de cambios, las superficies por clase y la severidad de los incendios, y todo ello va a Anthropic, que no lo
  usa para entrenar sus modelos ([sus condiciones](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training)).
  Si se acaban los créditos de MonitorEO en Anthropic, responde **Gemini 3.8 Flash**, de Google, que con el nivel de
  pago de su API tampoco usa la conversación para mejorar sus productos ([sus condiciones](https://aistudio.google.com/docs/terms)).
  Si el modelo de MonitorEO no responde y en Ajustes está **Automatic** (por defecto) o **GLM**, responde **GLM**, de
  [Z.ai](https://z.ai) (Zhipu), y la conversación va a Z.ai: con tu propia clave, directamente; sin ella, a través del
  servidor de MonitorEO, con su clave de respaldo. Con **un modelo de tu ordenador** (ver [Qué modelo](#qué-modelo)),
  la conversación no sale de él.
- **Tus áreas de estudio** se envían a Earth Engine para calcular sobre ellas; el modelo solo ve su nombre.
- **Tus documentos** se leen en tu ordenador y **su texto va al modelo de lenguaje**: con el modelo de MonitorEO, a
  Anthropic (o a Google, si responde Gemini), con las condiciones de arriba; con GLM, a Z.ai; con un modelo de tu ordenador, no sale de
  él. No subas documentos confidenciales si usas el modelo de la nube.

La ventana lo recuerda en su cabecera, con el proyecto y el modelo que usa. Con la cuenta compartida tienes tus
**research EECUs** de cálculo de Earth Engine (100 EECU-h al mes, solo para investigación); cuando se acaban, hay que
pasar a tu cuenta (el error lo dice). Cuando Earth Engine pone el proyecto en modo restringido, el asistente lo avisa en
la conversación. El asistente no muestra los EECU gastados: su cuenta no era la de Earth Engine
(ver [Conceptos](Conceptos#eecu-y-research-eecus)).

## Instalación

El instalador lo hace todo, sin permisos de administrador ni saber usar una terminal.

1. **Cuenta y proyecto de Earth Engine**, solo si quieres calcular con los tuyos: ver
   [Cuenta de Earth Engine](Cuenta-de-Earth-Engine). Sin ellos, el asistente usa la cuenta
   compartida de MonitorEO.
2. **Abre el instalador**:
   - **macOS**: elige cómo instalarlo, con una orden en el Terminal o con el archivo `.command`. Los dos instalan
     lo mismo. Con las dos, si macOS pregunta si **Terminal** puede acceder a los archivos de tu carpeta
     **Escritorio** (o, con el archivo `.command`, de **Descargas**), pulsa **Permitir**: el instalador deja la app en
     el Escritorio.

     **Con el Terminal** (sin permitir nada en Privacidad y seguridad): abre el **Terminal** (pulsa `Cmd+Espacio`,
     escribe *Terminal* e Intro), pega esta orden y pulsa Intro:

     ```bash
     /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/macos/instalar.sh)"
     ```

     Es la única vez que hace falta el Terminal. macOS bloquea los programas sin firmar que se descargan con el
     navegador, y el instalador no está firmado; lo que descarga esta orden no se bloquea. Paso a paso:

     <img src="images/asistente-mac-1-terminal.png" width="600" alt="Paso 1: Cmd y Espacio abren la búsqueda de Spotlight; se escribe Terminal y se pulsa Intro con la aplicación Terminal seleccionada">

     <img src="images/asistente-mac-2-orden.png" width="600" alt="Paso 2: en la ventana del Terminal se pega la orden de instalación con Cmd y V, detrás de usuario@Mac ~ %, y se pulsa Intro">

     <img src="images/asistente-mac-3-listo.png" width="600" alt="Paso 3: el Terminal muestra los pasos 1/3, 2/3 y 3/3 y termina con Listo; el asistente se abre en su ventana y el Terminal ya se puede cerrar">

     **Con el archivo `.command`, sin escribir nada**: descarga
     [asistente-monitoreo-macos.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-macos.zip) y ábrelo con doble
     clic (Safari lo descomprime solo). Dentro está **Install the MonitorEO AI assistant.command**, el mismo instalador;
     va en un zip para que no pierda el permiso de ejecutarse. Haz doble clic en él. Como no está firmado, la
     primera vez macOS no lo abre: avisa «No se ha abierto…» o «Apple no ha podido verificar…». Para permitirlo, una
     sola vez:

     1. Pulsa **Aceptar** (no **Trasladar a la Papelera**; en el español de América, **Listo** y no **Mover al
        basurero**).
     2. Abre el menú Apple > **Ajustes del Sistema** > **Privacidad y seguridad** y baja hasta **Seguridad**, donde
        avisa de que se ha bloqueado *Install the MonitorEO AI assistant.command*.
     3. Pulsa **Abrir igualmente** (en el español de América, **Abrir de todos modos**). El botón sale durante una
        hora después del aviso: si no está, haz doble clic otra vez en el archivo y vuelve a **Privacidad y
        seguridad**.
     4. macOS vuelve a preguntar si quieres abrirlo: pulsa otra vez **Abrir igualmente** y, cuando lo pida, confirma
        con tu contraseña del Mac o con Touch ID (si tu usuario no es administrador, con la de un administrador). Se
        abre el Terminal con el instalador; si no, haz doble clic otra vez en el archivo, que ya no se bloquea.

     En macOS 14 (Sonoma) o anterior basta con hacer clic derecho (o Control+clic) en el archivo, **Abrir** y otra
     vez **Abrir**. Si tu Mac lo gestiona tu organización y no aparece **Abrir igualmente**, instálalo con la orden del
     Terminal.
   - **Windows 10 u 11**: descarga
     [asistente-monitoreo-windows.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-windows.zip), ábrelo y haz doble clic en
     **Install the MonitorEO AI assistant.bat**. Como no está firmado, Windows puede avisar «Windows protegió su PC»:
     pulsa **Más información** y **Ejecutar de todas formas**.
   - **Ubuntu 22.04, 24.04 o 26.04 LTS** (en un PC o en ARM): abre la **Terminal** (pulsa `Ctrl+Alt+T`), pega esta
     orden con `Ctrl+Mayús+V` y pulsa Intro:

     ```bash
     bash -c "$(wget -qO- https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/linux/instalar.sh)"
     ```

     No pide tu contraseña, porque no toca el sistema. Además instala la ventana del asistente (Qt WebEngine), así
     que en Ubuntu son unos 0,6 GB de descarga y 2,5 GB en disco.

   Se abre una ventana que va contando lo que hace. Descarga e instala Python, Earth Engine, GDAL y MonitorEO en la
   carpeta `MonitorEO` de tu usuario (unos 0,2 GB de descarga y 1 GB en disco, y en Windows 0,3 y 1,7 GB; en un Mac, un minuto). No hay que
   escribir nada.
3. Al terminar se abre el asistente en su ventana, y en el **Escritorio** queda **MonitorEO AI Assistant** (una
   app en macOS, un acceso directo en Windows y en Ubuntu, donde está también entre las aplicaciones: pulsa la tecla
   Super y escribe *MonitorEO*) para abrirlo otra vez con doble clic, sin Terminal ni consola. La
   ventana del instalador ya se puede cerrar. Para cerrar el asistente, cierra su ventana (o, en macOS, `Cmd+Q`); con
   un modelo de tu ordenador, se cierra también su motor. Si está calculando, antes pregunta, porque el cálculo se
   perdería.
4. En **Settings** (Configuración), la primera vez:
   - **Earth Engine account**: sin hacer nada, el asistente calcula con la cuenta compartida de MonitorEO. Para
     calcular con la tuya (y exportar a Google Drive), pulsa **Use my Google account**, que abre el navegador
     para iniciar sesión como `earthengine authenticate` (una vez por ordenador; vale también para QGIS, Python, R y
     el MCP), y elige en la lista **Your project (optional)** el de tu cuenta registrado en Earth Engine: la lista tiene los
     proyectos que encuentra, **The shared account of MonitorEO (no project)** y **Another project… (write it)**, para
     escribir uno (el que ves arriba a la derecha en el Code Editor) con **Save**; **Look again** los busca otra vez.
     Google no deja que MonitorEO liste todos tus proyectos, así que da los que encuentra (el de `earthengine
     set_project`, los de la CLI de Google Cloud, el `ee-<usuario>` que crea el registro de Earth Engine, los de
     BigQuery y, si uno de ellos tiene activada la API Resource Manager, todos), cada uno comprobado en Earth Engine
     sin calcular: si no está el tuyo, escríbelo ([Cuenta de Earth Engine](Cuenta-de-Earth-Engine#3-tu-proyecto-en-monitoreo)).
     Para volver a la cuenta compartida, elige **The shared account of MonitorEO (no project)**.
     Con tu cuenta, **Change account** inicia sesión con otra y **Log out** cierra la sesión de tu cuenta
     de Google en Earth Engine en este ordenador (revoca su permiso y borra sus credenciales, también para QGIS,
     Python, R, la línea de comandos y `earthengine`): el asistente vuelve a la cuenta compartida.
   - **Language model**: no hay que hacer nada. Por defecto es **Automatic** (automático): el modelo de MonitorEO,
     en la nube, que no descarga nada y dice «✓ ready»; si no responde, GLM, y luego el modelo de tu ordenador, si
     lo tienes. Un modelo de tu
     ordenador (Ollama) es opcional y responde peor; si lo eliges, hay que descargarlo la primera vez (ver
     [Qué modelo](#qué-modelo)).

   Cuando está todo, **Settings** se pliega y dice «· all ready». Se guarda en `~/MonitorEO/assistant.json`.

> **Con el modelo de MonitorEO, el de por defecto, no hay que descargar nada más**: el asistente arranca sin descargar
> nada, salvo las actualizaciones de MonitorEO, que son pequeñas. **Solo un modelo de tu ordenador (Ollama), que es
> opcional, necesita descargar unos 5 GB** (5,4 GB en macOS y 6,7 GB en Windows y Linux, con su motor), una sola vez,
> al elegirlo: para él conviene una buena conexión.

### Si no funciona así

- **macOS**: si una de las dos formas no funciona, prueba la otra. Si el archivo `.command` se abre como texto o
  dice que no tienes permiso, es que se descargó fuera del zip: descarga el zip y abre el archivo que lleva dentro.
- **Windows, si el ordenador no deja abrir el zip** (SmartScreen o una política de tu organización): abre el
  **Símbolo del sistema** (menú Inicio, escribe *cmd* e Intro), pega esta orden y pulsa Intro:

  ```bat
  curl -fsSLo "%TEMP%\instalar-monitoreo.bat" https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/windows/instalar.bat && "%TEMP%\instalar-monitoreo.bat"
  ```
- **Ubuntu, si el icono del Escritorio no abre el asistente** (sale con un aspa o abre un texto): haz clic derecho en él
  y elige **Permitir lanzar**, o ábrelo desde las aplicaciones (tecla Super y *MonitorEO*). Si la Terminal dice que
  no encuentra `wget`, instálalo con `sudo apt install wget` (pide tu contraseña) y pega otra vez la orden.

### Qué instala y dónde

Todo queda en tu carpeta de usuario, sin tocar el sistema:

| Carpeta | Qué es |
|---|---|
| `MonitorEO/entorno` | Python, Earth Engine, GDAL y MonitorEO (lo instala el instalador, con [micromamba](https://mamba.readthedocs.io)) |
| `MonitorEO/micromamba` | El programa que instala los paquetes de conda-forge (en Windows, con las DLL del runtime de Visual C++ que necesita, si Windows no las tiene) |
| `MonitorEO/ollama` | El motor de los modelos de tu ordenador, si eliges uno y no tenías Ollama |
| `MonitorEO/wiki` | Este manual, para responder preguntas (se actualiza cada día) |
| `.ollama/models` | Los modelos de lenguaje de tu ordenador, si eliges uno (unos 5 GB) |
| `MonitorEO` | Además: la configuración (`assistant.json`), tus áreas de estudio (`capas`), los informes (`informes`) y los resultados |

Para desinstalarlo, borra `MonitorEO/entorno`, `MonitorEO/micromamba`, `MonitorEO/ollama` y `.ollama`, y
**MonitorEO AI Assistant** del Escritorio (**MonitorEO Assistant** o **Asistente de MonitorEO**, si viene de una versión anterior; al reinstalar se sustituye; los resultados, las capas y los informes están en el resto de `MonitorEO`). Para instalarlo de nuevo,
borra `MonitorEO/entorno` y abre otra vez el instalador.

En Windows, mientras instala, los paquetes están en `C:\MonitorEO-pkgs`, que borra al terminar: en tu carpeta de
usuario, la ruta de algunos de sus ficheros pasaría de los 260 caracteres que admite Windows. Si una instalación
se queda a medias, puedes borrar esa carpeta.

En Ubuntu, el instalador pone además **MonitorEO AI Assistant** entre las aplicaciones
(`.local/share/applications/monitoreo-assistant.desktop`, con su icono, `.local/share/icons/monitoreo-assistant.png`),
que abre el asistente con `MonitorEO/entorno/bin/monitoreo-assistant`: para desinstalarlo, borra también esos dos
ficheros.

### Con el entorno de conda

Si ya tienes el entorno de MonitorEO ([Python](Python#instalación)), no
necesitas el instalador:

```bash
conda activate monitoreo
monitoreo assistant
```

Se abre en su ventana (con [pywebview](https://pywebview.flowrl.com), que va en el entorno); si el ordenador no puede
abrirla, en el navegador. Para cerrarlo, cierra la ventana o pulsa `Ctrl+C` en la terminal; en el navegador, con
**Close the assistant**, arriba a la derecha (cerrar la pestaña no lo cierra).

En Linux, la ventana necesita Qt WebEngine, que no va en el entorno (sin él, se abre en el navegador). Para tenerla:
`conda install -n monitoreo -c conda-forge pyqt6-webengine qtpy`, y ábrelo con
`QT_API=pyqt6 QTWEBENGINE_DISABLE_SANDBOX=1 monitoreo assistant`, como el instalador de Ubuntu (con el sandbox de
Chromium, la página puede quedarse en blanco).

### Qué modelo

En **Settings**, **Language model** tiene cuatro opciones:

- **Automatic** (automático), por defecto: el modelo de MonitorEO; si no responde (sin conexión con su servidor, sin
  crédito, saturado), **GLM**; y si tampoco, **el modelo de tu ordenador**, si lo has descargado. Cuando responde otro
  modelo, la conversación lo avisa («⚠ … does not answer (…): … answers instead»), y en el mensaje siguiente se vuelve
  a probar el primero.
- **The model of MonitorEO, in the cloud** (el modelo de MonitorEO, en la nube), solo él: Claude Sonnet 5.5, a
  través del servidor de MonitorEO. No hay que instalar ni descargar nada, pero necesita conexión. Se eligió en
  noviembre de 2026 comparando varios modelos con preguntas típicas del asistente: acertó en casi todas y es rápido.
  Cada usuario puede hacerle hasta 1600 consultas al día (un mensaje son de 1 a 8 consultas).
- **GLM (Z.ai), in the cloud, with a key of its API**: los modelos gratuitos de [Z.ai](https://z.ai) (Zhipu),
  `glm-4.7-flash` (por defecto) y `glm-4.5-flash`, que se eligen en la fila **GLM (Z.ai)**. Funciona sin hacer nada,
  con la clave de respaldo de MonitorEO, que está en su servidor (cuenta en las 1600 consultas al día). Con tu propia
  clave, gratuita, tienes tus propios límites: créala en [z.ai/manage-apikey/apikey-list](https://z.ai/manage-apikey/apikey-list)
  (pestaña **Standard**, no una del *GLM Coding Plan*), pégala en esa fila y pulsa **Save**; **ⓘ How to get a key**
  abre una guía paso a paso, con imágenes. La clave se guarda solo en tu ordenador (`~/MonitorEO/assistant.json`), la
  página no la vuelve a mostrar y no va en los registros; **Remove my key** la borra. Z.ai limita las peticiones a la
  vez y por minuto de sus modelos gratuitos y no publica un límite diario fijo (los de tu cuenta, en
  [z.ai/manage-apikey/rate-limits](https://z.ai/manage-apikey/rate-limits)). Si el modelo elegido está saturado,
  responde el otro; si tu clave falla, la de respaldo. Es un modelo más pequeño que el de MonitorEO: comprueba
  **How it is computed**.
- **A model on this computer (Ollama): answers worse** (un modelo de tu ordenador, responde peor): un modelo abierto
  que funciona en tu ordenador, para quien prefiera que la conversación no salga de él o trabaje sin conexión. Los
  modelos que caben en un ordenador son mucho más pequeños y **se equivocan más**: eligen mal la variable, el lugar o
  las fechas, o piden permiso para lo que podrían hacer. Si lo usas, comprueba siempre **How it is computed** en cada
  resultado.

La cabecera de la ventana dice qué modelo responde. Los modelos de la nube tienen además instrucciones más largas: dan
explicaciones paso a paso de cómo usar el asistente y de los conceptos de teledetección, con más apartados de este
manual, y sus herramientas tienen opciones que las de Ollama dejan por defecto: el tamaño de píxel, el rango de colores
de un mapa y su sistema de coordenadas, para que puedas pedirlos («un mapa con píxeles de 100 m», «colores de 0 a
0,8»).

### El motor de los modelos de tu ordenador (Ollama)

Solo si eliges un modelo de tu ordenador. El asistente usa [Ollama](https://ollama.com), un programa abierto que hace
funcionar modelos de lenguaje en el ordenador:

- Si ya tienes Ollama instalado (su aplicación, abierta o no), usa ese y sus modelos.
- Si no, **Install** descarga la versión oficial de Ollama de GitHub, comprueba que es la publicada (su SHA-256) y
  la guarda en `~/MonitorEO/ollama`, sin permisos de administrador ni instalar nada en el sistema. El asistente la
  arranca al abrirse y la para al cerrarse.

Los modelos se guardan donde los guarda Ollama (`~/.ollama/models`), así que también los aprovecha una aplicación de
Ollama que instales más adelante. La versión de Ollama la fija MonitorEO y se actualiza con él.

### Los modelos de tu ordenador

Con **A model on this computer (Ollama)**, el desplegable **Model on this computer** tiene los tres modelos
recomendados, con su tamaño;
`qwen3:8b (recommended)` es el primero. Los que ya están en tu ordenador llevan **✓ downloaded**, y debajo se avisa
de que no hay que descargar nada. Si el modelo elegido no está descargado pero otro de la lista sí, el asistente
usa ese al abrirse. Para otro modelo de [Ollama](https://ollama.com/library) que use herramientas, escribe su
nombre en la caja de al lado y pulsa **Download** (o **Install**, la primera vez).

| Modelo | Descarga | Comentario |
|---|---|---|
| `qwen3:8b` | 5 GB | Por defecto. Probado: unos 4 s por respuesta en un Mac M3 Pro de 18 GB (la primera, unos 20 s, mientras carga el modelo) |
| `gpt-oss:20b` | 14 GB | Para ordenadores con 16 GB o más de memoria libre (sin probar) |

Los modelos de Ollama trabajan con un contexto de 32 768 tokens (para las instrucciones, las herramientas y la conversación), que necesita unos 2,5 GB de memoria además del modelo: hace falta un ordenador con 16 GB de memoria para `qwen3:8b`. Ya no se recomiendan modelos más pequeños como `qwen3:4b`. Ollama es el último recurso del asistente, después del modelo de MonitorEO y de GLM.

### Ollama en un servidor

Si Ollama funciona en otro ordenador (por ejemplo, un servidor de tu organización, para no descargar los modelos en
cada ordenador), cambia `"ollama": "auto"` en `~/MonitorEO/assistant.json` por su dirección, p. ej.
`"ollama": "http://servidor:11434"`. El texto de la conversación viaja entonces a ese servidor; los cálculos siguen
haciéndose en Earth Engine, con la cuenta compartida o con la tuya.

### Siempre la última versión

La cabecera de la ventana dice la versión que tienes y la fecha en que se publicó, p. ej. **MonitorEO 0.3.41 ·
released 2026-11-13**.

Como `monitoreo mcp`, al arrancar `monitoreo assistant` comprueba si hay una versión más reciente en GitHub y, si la
hay, la instala y arranca con ella; mientras tanto (un minuto) se ve una ventanita **Updating MonitorEO…**. Sin
conexión, arranca con la instalada.

Mientras está abierto, lo comprueba también cada 6 horas: si sale una versión nueva, aparece arriba el botón
**Update MonitorEO**. Al pulsarlo, la instala y el asistente se reinicia solo (en un minuto: su ventana se cierra
y se vuelve a abrir). Se pierde la conversación, pero no los resultados, las capas ni los informes, que están en la carpeta
`MonitorEO`.

```bash
monitoreo assistant --no-update     # sin comprobar la versión
monitoreo assistant --port 8800     # en otro puerto (por defecto, 8765)
monitoreo assistant --browser       # en el navegador, en vez de en su ventana
monitoreo assistant --no-browser    # sin abrir ni la ventana ni el navegador (solo el servidor)
```

Si ya está abierto, `monitoreo assistant` (o el doble clic en el Escritorio) no arranca otro: muestra el que está
abierto.

## Uso

La ventana tiene dos partes: a la izquierda, la **conversación**; a la derecha, los **resultados**, con el mapa
arriba. En una ventana estrecha, las dos partes van en pestañas (**Conversación** y **Resultados**). En una ventana estrecha o baja, desde
tu primer mensaje, los logos, el idioma, los ajustes y el texto sobre lo que recibe el modelo de lenguaje se pliegan en el botón
**☰ Menú**, arriba a la derecha, para que la conversación ocupe casi todo el alto que queda. **Nueva petición** los vuelve a mostrar.

Arriba a la derecha, **Suggest a change or report an error** (Sugerir un cambio o informar de un error) muestra dos
enlaces, que ya llevan el asistente y su versión: un issue nuevo en GitHub (público, con una cuenta de GitHub; puedes
pegar pantallazos y seguir la respuesta) o el formulario anónimo (sin cuenta, nombre ni correo; los pantallazos, como
enlace). Ver [Problemas frecuentes](Problemas-frecuentes#informar-de-un-error-o-sugerir-un-cambio). Debajo, **Send the
logs** (Enviar los registros), que está también junto a cada error de la conversación, abre una ventana con las
últimas líneas de los registros del asistente en este ordenador, sin tu nombre, correo, carpetas, claves ni proyecto:
los lees, puedes cambiarlos y **Send** los envía al equipo con el formulario anónimo (ver
[Enviar los registros](Problemas-frecuentes#enviar-los-registros)).

Escribe en la caja de abajo (Enter para enviar, Shift+Enter para otra línea) o pulsa uno de los ejemplos. Más ejemplos:

- *"¿Qué sensor me conviene para seguir la vegetación de una finca pequeña desde 2015?"* (consejo, sin calcular)
- *"Serie anual del NDVI de Sentinel-2 en el Parque Nacional de Sierra Nevada de 2019 a 2024"*
- *"Compara los veranos de 2023 a 2025 con los de 2018 a 2022 en Doñana con el NDVI"*
- *"Mapa de la mediana del NDVI del verano de 2024 en el área de estudio parcelas"*
- *"Descarga en GeoTIFF la mediana del NDVI de Sentinel-2 del verano de 2024 en el área de estudio parcelas"* (para abrirlo en
  QGIS u otro SIG)
- *"Exporta a mi Google Drive el NDVI de Sentinel-2 de 2023 del Parque Natural de Sierra Nevada"* y, más tarde,
  *"¿Ha terminado la exportación?"* (para regiones grandes a resolución completa)
- *"Tendencia anual de la temperatura de superficie de MODIS de 2005 a 2024 en el Parque Natural de Cazorla"*
- *"¿Cuánto cambia de un año a otro la precipitación anual de TerraClimate en Sierra Nevada entre 2001 y 2020? Dame la
  media y el percentil 90 del coeficiente de variación"* (el coeficiente de variación entre años, en %; ver
  [Conceptos](Conceptos#desviación-típica-y-coeficiente-de-variación))
- *"El NDSI y el NDVI de Sentinel-2 por día del año en el Parque Nacional de Sierra Nevada, 2018-2024: la mediana de los
  años de cada mes, en dos ejes"* (el perfil estacional; ver [Días del año](#días-del-año))
- *"Severidad del incendio de agosto de 2023 en el Parque Nacional del Teide con el RdNBR de Sentinel-2 y las clases de
  Miller y Thode"* (un año después del incendio, en la misma época; ver
  [Conceptos](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007))
- *"Severidad del incendio de agosto de 2023 en el Teide y su perímetro; después, el NBR de los dos años siguientes
  dentro de lo quemado"* (el perímetro queda como área de estudio `burned_area_<n>`, en **Study areas**, y su
  GeoPackage en la tarjeta del resultado; ver [Conceptos](Conceptos#perímetro-de-la-superficie-quemada))
- *"Replica el análisis del informe de seguimiento 2023 en el área de estudio parcelas"* (con el informe subido con
  **Upload documents**; ver [Tus documentos](#tus-documentos-informes-y-tablas))
- *"Índice topográfico de humedad del Parque Nacional de Sierra Nevada"* (una capa fija, sin fechas, como la elevación;
  ver [Conceptos](Conceptos#twi-índice-topográfico-de-humedad))
- *"Mapa de los biomas de Andalucía"* y *"hectáreas de cada ecorregión del Parque Nacional de Sierra Nevada"* (ver
  [Ecorregiones y biomas](#ecorregiones-y-biomas))
- *"Clorofila mensual de MODIS en el mar de Alborán en 2020"* (un océano o mar; ver [Océanos y mares](#océanos-y-mares))

Cuanto más concreta la petición (variable, sensor, lugar y fechas), mejor. Si falta algo, el asistente propone una
opción y pregunta.

**Con el teclado y un lector de pantalla.** Se llega a cada control con Tab, y muestra un contorno. En una ventana
estrecha (un portátil con mucho zoom, una tableta) los paneles **Conversación** y **Resultados** son pestañas: las
flechas izquierda y derecha, Inicio y Fin pasan de una a otra. Un lector de pantalla anuncia una vez el estado de un
cálculo, y lee los nombres de los grupos de botones (las acciones de la conversación, los
controles del mapa, la comparación de dos mapas) y de las ventanas (Crear informe, Enviar los registros).

### ¿Qué año tuvo más? La línea clave de una serie

Debajo de la respuesta, la página escribe el paso más alto, el más bajo y el último de cada serie temporal, con sus valores:
*"Resultado 1: Máximo: 2020 (-0,006); mínimo: 2022 (-0,039); último: 2026 (-0,026)"* (el NDCI del agua del Mar Menor, en su Zona
Especial de Conservación, de julio a octubre). La escribe MonitorEO a partir de todos los pasos de la serie; el modelo de lenguaje no ve esas cifras. No cuentan los
pasos incompletos (el mes en curso, un año cortado por el periodo) ni los que ven menos del área que los demás, y la línea dice cuántos son. Que un año sea el más alto no quiere
decir que se distinga del siguiente ni que haya una tendencia: para eso, pide la tendencia.

### Lagos, lagunas y embalses

Un mismo humedal suele tener varias figuras en WDPA, y no todas siguen su orilla. La lista de la búsqueda marca las que tienen muy pocos
vértices para su tamaño (*"solo 13 vértices, quizá un contorno aproximado"*), y el asistente recomienda la que sigue la orilla (ver
[Conceptos](Conceptos#regiones)). Además calcula el NDCI solo sobre el agua, con una condición sobre el NDWI de
Sentinel-2 (0 o más, de media en todo el periodo del resultado): los mismos píxeles en todos sus años. El agua muy turbia o somera, con
plantas o con una floración persistente puede quedar por debajo de 0 y no contar: ahí pide el mismo cálculo con -0,1, o sin la condición,
y compara. Lo que se ha calculado está en **Cómo se calcula**.

### Las cifras clave de una tendencia

Debajo de la respuesta, la página escribe la línea clave de cada tabla de tendencias que la respuesta ha calculado o
nombra: *"Resultado 1: Pendiente de Sen -0,00426 mg m⁻³ por año, p = 0,49, no significativa al 0,05 (2003-2025, 23
años)"*. La escribe MonitorEO a partir de la tabla; el modelo de lenguaje no ve esas cifras. La pendiente de Sen es la
mediana del cambio por año, y p es el de la prueba de Mann-Kendall (ver [Conceptos](Conceptos#tendencias-estacionales-mann-kendall-y-sen)). «No
significativa» quiere decir que la prueba no detecta una tendencia con esos años, no que no la haya.

**¿Sigue subiendo o se paró?** Con 20 años o más, la línea clave dice además si la tendencia cambia dentro del periodo: *«... y cambia
dentro del periodo: subió hasta alrededor de 2000 (+0,0066 por año) y no tiene tendencia significativa desde entonces (+0,000032 por año), pero un escalón brusco en 1999 encaja al menos igual de bien»* (ver
[Conceptos](Conceptos#cambia-la-tendencia-dentro-del-periodo)). Si preguntas *«¿ha seguido subiendo?»*, el asistente calcula también la tendencia de la segunda mitad del periodo, y con
ella responde sobre lo que pasa ahora.

**¿Y con la mediana?** La tendencia anual se calcula con la media de las imágenes de cada año y también con la mediana. Si el resultado cambia, la línea
clave lo dice: *«... y cambia de signo con la mediana de cada año (-0,000542 por año, p = 0,86)»*, y el asistente recibe el aviso (ver [Conceptos](Conceptos#depende-la-tendencia-de-la-métrica-de-cada-año)).

**¿Se ha recuperado?** Debajo de una recuperación tras un incendio u otra perturbación, la línea clave da la caída, el tiempo de recuperación y la
parte recuperada de la diferencia entre la zona afectada y su control: *«Resultado 1: NBR, diferencia entre la zona afectada y su
control: impacto -0,25 (-28,7 MAD); no ha vuelto a su intervalo de referencia en 13,9 años; 93,9 % del impacto recuperado en 2026
(entre el 55,5 y el 93,9 % en los 3 últimos años)»*. La parte recuperada es la de un solo año, y puede variar mucho de un año a otro: por eso,
en una serie anual, la línea da también el rango de los tres últimos años si difieren en 10 puntos o más. Un 90 % no es una recuperación mientras la serie siga fuera de su intervalo. Si la referencia
tiene menos de 3 años con datos, o no varía, la línea dice que no se puede saber. Ver
[Conceptos](Conceptos#recuperación-tras-una-perturbación).

**¿Depende la tendencia de la altitud, o del uso del suelo?** Pregúntalo con esas palabras: el asistente calcula la tendencia de
cada franja y la de la diferencia de cada año entre ellas, y la página escribe debajo de la respuesta si son distintas. Que
una franja sea significativa y otra no, no lo demuestra, y la página lo dice también bajo las tendencias de varias áreas (ver
[Conceptos](Conceptos#tendencias-por-zonas-depende-la-tendencia-de-la-altitud)).

**¿Ha subido más en un sitio que en otro, o que en su control?** Pregúntalo también con esas palabras (*"¿Ha subido el albedo en
El Ejido, comparado con Tabernas?"*): con un modelo en la nube, el asistente calcula los dos sitios juntos y con los mismos
píxeles, y la página escribe debajo si sus tendencias difieren, con la **tendencia de su diferencia de cada año**, de dos a cuatro
sitios ([Conceptos](Conceptos#un-lugar-y-su-control)): «podría ser distinta» es un indicio, que no se sostiene si cada año depende
del anterior. Con más sitios usa la **prueba de homogeneidad** de van Belle y Hughes
([Conceptos](Conceptos#tendencia-común-de-varias-series-kendall-estacional-y-regional)). Una clase de cubierta (regadío,
invernaderos) solo sirve para los dos si los dos la tienen; si no, calcula los dos enteros y, si ayuda, la clase aparte. Cuando no se pueden
calcular juntos, lo explica, y la página avisa de que ninguna prueba los compara. Lee el resultado con cuidado:

- La prueba de homogeneidad compara lo **constante** que es cada tendencia, no su **pendiente**. Dos sitios que suben de forma constante pueden salir
  iguales aunque uno suba mucho más deprisa, y con la misma pendiente un sitio con años más variables puede salir distinto. Mira
  siempre también las dos pendientes de Sen.
- Si los años dependen del anterior, encuentra diferencias de más; la página lo dice cuando lo parece.
- Con varias partes del año (los meses), la página corrige los valores p por su número con
  [Holm (1979)](https://www.jstor.org/stable/4615733). La columna `homogeneous` de las tablas de las otras herramientas no lleva
  esa corrección.

Si pides una tendencia «desde 2000», sin un final, llega hasta la **última temporada completa**: los días de nieve de octubre
a mayo acaban, en diciembre de 2026, con la temporada de octubre de 2025 a mayo de 2026, no con los primeros meses de la que
está en curso. Sin temporada, al menos hasta el último año entero. Si quieres otro final, dilo: «de 2000 a 2020», «sin la última temporada». Una
temporada que cruza el año nuevo cuenta en el año en que empieza, así que los días de nieve de 2025 y el día de deshielo
de 2026 son del mismo invierno.

Lo mismo con las series, las anomalías y la superficie por clase de cada año, también cuando la pregunta nombra otros años: *"¿Está
perdiendo humedad el bosque en los veranos desde 1985, y cómo le fue en la sequía de 2022 y 2023?"* llega hasta el último verano
terminado. Si la pregunta no da un final y un resultado por años aun así acaba antes de ese verano, un aviso
lo dice. Para parar antes, escribe el último año: *"de 1985 a 2020"*.

Una pregunta sin ningún año también queda abierta: *"¿Se están cerrando con matorral los pastos de montaña? ¿Desde cuándo?"*, hecha el 2
de enero de 2027, llega hasta el verano de 2026. Solo cambia el final de los resultados por años. Si el asistente ha elegido solo una parte del registro (por ejemplo, su primera mitad), se queda así, con el aviso.

**Lo que el asistente no puede decidir por ti.** MonitorEO comprueba los cálculos que pide el modelo de lenguaje:

- La [corrección topográfica](Conceptos#corrección-topográfica) multiplica el cálculo. Solo se usa si la pides, si comparas laderas de
  distinta orientación (umbrías y solanas) o si preguntas por fechas de invierno; si no, se quita. Para tenerla, escribe *"con corrección topográfica"*.
- Si un cálculo es **demasiado grande para Earth Engine**, el mensaje lo dice, y el mismo no se vuelve a enviar en esa respuesta: el
  asistente prueba uno más ligero, o te lo propone. El resultado que sale de ahí dice primero en qué se diferencia, por ejemplo *"el primer
  intento de este cálculo era demasiado grande para Earth Engine, así que este resultado se ha calculado de otra forma: sin la corrección
  topográfica"*. En tu siguiente mensaje puedes volver a pedir el primero.
- Si el asistente se queda solo con el terreno por encima o por debajo de una **altitud que no has dado**, un aviso del resultado lo
  dice. Pide la zona entera, o la tendencia por franjas de altitud: lo que buscas puede estar pasando en el terreno que queda fuera.

Una comparación de dos periodos tiene también su línea clave, con la media de cada periodo, su diferencia y los años de
cada uno: *"Resultado 2: 0,460 (2018-2020, 3 años) a 0,383 (2021-2025, 5 años), diferencia -0,077 (-16,7 %)"*. El
porcentaje es respecto al primer periodo, y no aparece en unidades sin un cero verdadero (°C, días del año). La línea
describe el cambio; no es una prueba de su significación. Si el segundo periodo tiene 5 años o menos, la línea da también
el valor de cada uno de sus años y la desviación típica entre los años del primero: *"0,5685 (2001-2020, 20 años, desviación
típica 0,0258) a 0,5659 (2022-2023, 2 años: 2022 0,5982, 2023 0,5336)"*. La media de pocos años puede ocultarlos: aquí un año está por
encima de lo habitual y el otro por debajo.

### Una sequía o una ola de calor, año por año

Pregunta por un evento de unos años con esos años, la estación y los años con los que comparar: *"¿Cuánto afectó la sequía de
2022-2023 a la vegetación del Parque Nacional de Monfragüe en primavera, comparada con 2001-2020, y se ha recuperado?"*. El
asistente calcula las [anomalías estandarizadas](Conceptos#anomalías-estandarizadas) (z) de cada año hasta hoy, no la media de los años
de la sequía, y responde con el valor y la z de cada uno de esos años y de cada año posterior. La z es cuántas desviaciones
típicas de los años de referencia está un año por encima o por debajo de su media. Un año con una z baja no prueba que hubiera
sequía, ni que la sequía la causara: pide también el SPEI o la precipitación de esos años. Un último año que no ha
terminado se deja fuera, con un aviso. Tampoco entra una estación que no ha terminado: sus primeros meses, frente a estaciones completas, no dicen nada de una recuperación.

Sobre los resultados, la página muestra el mapa de la z de cada píxel en el **episodio más fuerte** (una racha de años o meses
que alcanzan el umbral, |z| ≥ 1,5 por defecto). Puede no ser de los años por los que preguntas, y puede ser de valores por
encima de lo habitual: sus fechas están en el título del mapa. La lista **Episode** (**Episodio**) tiene los demás, con los mismos
colores; un episodio de meses que cruza el año nuevo no tiene mapa. Un año que no llega al umbral no es un episodio: pide su mapa (*"el mapa de la z
de 2023"*). Si no hay ningún episodio, la tarjeta dice que el resultado no tiene mapa.

**Fechas finales.** El asistente mantiene la fecha final que pides. Con un modelo pequeño en tu ordenador, un periodo sin
fecha final llega hasta la última imagen de los datos, no hasta hoy.

### Preguntas sobre MonitorEO

También responde preguntas sobre la herramienta con este manual, que descarga de GitHub (y guarda en
`MonitorEO/wiki` para usarlo sin conexión): *"¿Qué es el NDVI?"*, *"¿Cada cuánto hay imágenes de Sentinel-2 y cuál es
su resolución?"*, *"¿Qué filtros de nubes se aplican?"*, *"¿Cómo cito MonitorEO?"*. Debajo de la respuesta salen los
apartados del manual de los que la ha sacado (**From the manual: …**), con su enlace.

También conoce las recetas de los casos de estudio (cómo se calculó cada perturbación y cada caso de gestión de los
parques nacionales de
EVEREST): *"¿Cómo se estudió el incendio del Teide de 2023?"*. El modelo de MonitorEO y GLM leen la receta entera y
pueden explicar cada paso; un modelo de este ordenador (Ollama) lee sus partes principales y te da su enlace.

Si no sabes qué preguntar o cómo, pídele ejemplos: *"¿Hay algún artículo del equipo sobre la tendencia de la vegetación
en espacios protegidos?"*. Busca en las [publicaciones del equipo](Publicaciones), cada una con la pregunta que
respondió, y te propone la petición que lo hace con MonitorEO, ajustada a tu área y tus fechas.

Si pides algo que el asistente no hace, te dice qué herramienta de MonitorEO lo hace, con su manual: cálculos que se
repiten solos o de muchas regiones a la vez, el [paquete de Python](Python) o la [línea de comandos](Línea-de-comandos);
editar capas o hacer composiciones de impresión, el [plugin de QGIS](QGIS) (un mapa para imprimir o para un informe lo
hace el propio asistente: ver [Figuras para un informe](#figuras-para-un-informe)); trabajar en R, el
[paquete de R](R); usarlo sin instalar nada, la [app de Earth Engine](App-de-Earth-Engine); publicar informes, el
[visor de resultados](Visor-de-resultados). De los análisis de tus propios ficheros que tampoco hace, te dice la orden: la
[exactitud de un mapa de clases y sus áreas ajustadas](Conceptos#exactitud-de-un-mapa-de-clases-y-áreas-ajustadas) y los
[umbrales de severidad con parcelas de campo](Conceptos#calibrar-los-umbrales-con-parcelas-de-campo-cbi-o-geocbi).

### Espacios protegidos

El asistente busca el espacio por su nombre en la base de datos mundial de áreas protegidas (WDPA) y te muestra la
lista: un mismo lugar suele tener varias figuras con límites distintos (Parque Nacional, Parque Natural, ZEC, ZEPA,
sitio Ramsar...). Si solo una coincide con lo que has pedido (*"el Parque Nacional de Doñana"*), sale la primera y
resaltada, y el asistente calcula con ella. Si hay varias posibles, te pregunta cuál y **espera**: no calcula nada
hasta que pulses una en la lista (o la escribas). Cada espacio lleva su país, el de la WDPA: hay un Parque Nacional
Sierra Nevada en España y otro en Venezuela. Para calcular después con otra, púlsala: el asistente repite el
cálculo con ella. Si lo pulsas mientras calcula, lo hace al terminar.

También puedes dar el ID de WDPA (*"el NDCI del WDPA 555524031"*): el asistente busca su nombre. Los títulos y el informe dan
los dos, *Mar Menor (...) (WDPA 555524031)*, porque los espacios con el mismo nombre y otros límites dan otros valores.

Lo mismo con cualquier pregunta: cuando el asistente te pregunta algo (qué área, qué índice o qué fechas), no calcula
nada hasta que contestas.

Si el modelo se equivoca de identificador (se lo inventa o copia uno), el asistente busca él mismo el lugar que has
nombrado y, si solo uno coincide con la designación que has pedido (*"el Parque Nacional de Sierra Nevada"*), calcula
con ese; si no, te enseña la lista para que elijas.

### Tu área de estudio

Para calcular sobre tus polígonos (fincas, parcelas, zonas de gestión...), pulsa **Upload study area** o arrastra
el archivo a la página. Valen un GeoPackage, un GeoJSON, un KML o un shapefile comprimido en `.zip`, en cualquier
sistema de coordenadas. El asistente comprueba la capa y dice cuántos polígonos tiene y su superficie; después
aparece bajo la cabecera, en **Study areas**, con su nombre (la × la quita), y puedes pedir cálculos sobre ella:
*"Serie anual del NDVI en el área de estudio parcelas desde 2018"*.

Cada polígono da su propia serie o fila de la tabla. Si la capa tiene un campo con un nombre distinto para cada
polígono (`nombre`, `name`, `id`...), se usa para etiquetarlos. Las áreas de estudio se copian a `~/MonitorEO/capas`
y siguen ahí la próxima vez.

Sin una capa, también puedes dar uno o varios rectángulos por sus coordenadas, con sus nombres: *"Compara el NDVI de
verano de la Casa de Campo (-3.77, 40.405, -3.72, 40.435) con el de Coca (-4.55, 41.2, -4.5, 41.24)"*, o uno como zona
afectada y otro como su control. El asistente los calcula juntos, con el mismo tamaño de píxel, y las tablas, las
gráficas y los ficheros llevan sus nombres. Si dos zonas pedidas una a una salen con píxeles de distinto tamaño, un
aviso en el segundo resultado lo dice.

Para calcular solo en una parte de un área, dilo: *"NDVI por encima de 1.500 m en el Parque Nacional de Sierra
Nevada"*, *"la tendencia del NDVI en pendientes de menos de 20°"*, *"donde llueve menos de 600 mm al año"*. El asistente
pasa esas condiciones (`where`) a las herramientas, y los resultados dicen qué píxeles usaron
([Conceptos](Conceptos#filtrar-el-área-de-estudio)). También puede quitar algunos usos del suelo: *"el NDVI de 2023
sin las masas de agua ni los pueblos"*, *"solo las zonas naturales, sin cultivos ni zonas urbanas"*,
o dejar solo algunos, *"solo los bosques"*: elige un mapa de
usos del suelo de un año cercano a tu periodo, dice cuál, y los resultados lo citan
([Conceptos](Conceptos#máscara-de-usos-del-suelo)). Y quedarse con los fondos de valle húmedos (*"el NDVI solo en los
fondos de valle húmedos"*: el índice topográfico de humedad de 10 o más, `{"variable": "TWI", "sensor": "MERIT Hydro",
"min": 10}`) o con un bioma o unas ecorregiones (*"el NDVI solo en el bioma mediterráneo"*: `{"variable": "BIOME",
"sensor": "RESOLVE", "classes": [12]}`, o `exclude` para quitarlos; ver [Ecorregiones y biomas](#ecorregiones-y-biomas)).

### Ecorregiones y biomas

Las ecorregiones y los biomas de RESOLVE Ecoregions 2017 (Dinerstein et al., 2017) son las capas `ECOREGION` y `BIOME`
del tema Ecosistemas, sensor `RESOLVE`: capas fijas, sin fechas, cuyos valores son **códigos de clases**, no cantidades
([Conceptos](Conceptos#ecoregion-y-biome-ecorregiones-y-biomas)). Pídelas así:

- *"Mapa de los biomas de Andalucía"*: el mapa con el color de cada clase y, en su vista previa y en el mapa grande, la
  leyenda de las clases de la región (código y nombre), en lugar de una barra de colores (`map_layer`).
- *"Hectáreas de cada ecorregión del Parque Nacional de Sierra Nevada"*: cada ecorregión con su bioma, con sus colores,
  y las hectáreas de cada bioma (`area_by_class` con la capa, sin cortes).
- *"¿Qué bioma ocupa la mayor parte del parque?"*: la clase mayoritaria (`region_stats`, cuyo estadístico es la moda).
- *"NDVI de cada bioma de España con MODIS"*: los estadísticos del NDVI en cada bioma (`region_stats` con `zones`
  `{"variable": "BIOME", "sensor": "RESOLVE"}`).
- *"LST del verano en la ciudad y en los cultivos de alrededor"*: los estadísticos en cada uso del suelo (`zones`
  `{"landcover": "CORINE", "year": 2018}`).
- *"NDVI solo en el bioma mediterráneo"*: una condición de `where` con las clases que se guardan.

El asistente busca los códigos con `list_classes` (*Looking at the classes of ECOREGION*), también una ecorregión por su
nombre: no se los inventa. Estas capas no tienen series, tendencias, comparaciones, animaciones, color verdadero ni
perfiles a lo largo de una línea.

Un **bioma** también puede ser el área de estudio: *"el bioma del punto 37.1, -3.3"* (`{"biome_at": [-3.3, 37.1]}`) o
*"el bioma mediterráneo"* (`{"biome_id": 12}`), la unión de todas sus ecorregiones ([Conceptos](Conceptos#biomas)). Un
bioma entero abarca continentes, así que el asistente lo pide **dentro de otra región** (*"el bioma mediterráneo en
España"*: `{"biome_id": 12, "within": {"country": "ESP"}}`; ver
[Conceptos](Conceptos#una-región-dentro-de-otra-within)), o con MODIS o el clima con un paso anual; el título del
resultado añade *within* y esa región. Para los píxeles de un bioma en un país, mejor el país con la condición de
`where` sobre `BIOME`, o `zones` de `BIOME`. Los títulos de una lista de ecorregiones dan sus nombres (*Iberian
sclerophyllous and semi-deciduous forests (ecoregion 793 of RESOLVE Ecoregions 2017); ...*).

### Océanos y mares

Los [océanos y mares](Conceptos#océanos-y-mares) son las 101 áreas marinas de la Organización Hidrográfica
Internacional (OHI), de Marine Regions, las mismas que en las demás herramientas. Pide uno por su nombre, p. ej.
*"clorofila mensual de MODIS en el mar de Alborán en 2020"*: el asistente lo busca por su nombre en inglés con
`find_seas` (*Searching for oceans and seas named «Alboran»*) y calcula con su MRGID (`{"sea": 3324}`); no se los
inventa. Los mares encontrados llegan en una tarjeta, **Oceans and seas named «…»**, cada uno con su área y su MRGID:
pulsa uno para calcular sobre él (si coinciden varios y ninguno tiene el nombre exacto que escribiste, el asistente
espera a que elijas). *"El mar del punto 36, -2.5"* es el mar de un punto (`{"sea_at": [-2.5, 36]}`).

*"La cuenca aguas arriba del punto 37.1, -3.6"* es una cuenca de [HydroBASINS](Conceptos#regiones) con todo lo que drena a ella (`{"basin_at": [-3.6, 37.1], "level": 8, "upstream": true}`); el nivel va de 1 (cuencas grandes) a 12 (pequeñas).

Los océanos son lo que queda de ellos fuera de sus mares (el North Atlantic Ocean no tiene ni el mar del Norte ni el
Mediterráneo), y el Mediterráneo entero son varias áreas marinas, una lista (Alboran Sea, Balearic (Iberian Sea),
Ligurian Sea, Tyrrhenian Sea, Adriatic Sea, Ionian Sea, Aegean Sea, Mediterranean Sea - Western Basin y Mediterranean
Sea - Eastern Basin). En mar abierto solo tiene datos la clorofila a de MODIS (Chl-a); las demás variables son de
tierra (Sentinel-2 y Landsat solo ven las aguas costeras), y sus resultados sobre un mar llevan un aviso (⚠). La
mayoría de los mares son [áreas grandes](Conceptos#áreas-grandes): píxeles de 1 a 10 km por defecto.

### Otros datos de Earth Engine

Además de las variables de MonitorEO, el asistente calcula cualquier imagen o colección de imágenes de Earth Engine por
su ID, y encuentra los conjuntos de datos del catálogo de la comunidad de GEE por sus temas
([Conceptos](Conceptos#datos-de-earth-engine-por-su-id)). Pídelo con el ID, que está en la página del conjunto de datos:

- *"Precipitación anual de TerraClimate (IDAHO_EPSCOR/TERRACLIMATE, banda pr) en el Parque Nacional de Sierra Nevada de
  1991 a 2020"*
- *"Temperatura media anual de WorldClim (WORLDCLIM/V1/BIO, banda bio01) en el Parque Nacional de Sierra Nevada"*
- *"¿Qué modelos de elevación tiene el catálogo de la comunidad de GEE?"* y después *"Mapa de FABDEM en el Parque
  Nacional de Sierra Nevada"*
- *"La suma de las bandas aet y def de IDAHO_EPSCOR/TERRACLIMATE en Sierra Nevada, anual"* (varias bandas combinadas
  en un valor en cada píxel, su suma o su media: `band` con las bandas y `band_reducer`; ver
  [Conceptos](Conceptos#varias-bandas-su-suma-o-su-media))

El asistente lee primero qué es el ID (una imagen o una colección, sus bandas con su unidad y escala, y cómo citarlo) y
elige con ello la banda, la unidad y la escala. Compruébalas en **How it is computed**, que dice, por ejemplo, *Earth
Engine image collection IDAHO_EPSCOR/TERRACLIMATE, band pr; unit mm month-1*, y que no se descartó ningún píxel: estos
datos no tienen filtros por píxel. Las tarjetas, los mapas con su **Date**, **Query pixel** y el informe funcionan como
con las variables; una imagen (WorldClim, FABDEM) no tiene fechas, como la elevación: mapas, estadísticas y GeoTIFF,
pero no series, tendencias ni comparaciones. La pendiente de un MDE (*"Pendiente de FABDEM en..."*) está en grados:
**How it is computed** dice *Earth Engine image projects/sat-io/open-datasets/FABDEM, band b1, its slope; unit degree*.
Con varias bandas, cada una se multiplica por su escala y se le suma su desplazamiento antes de combinarlas, solo en
los píxeles con datos en todas, y la unidad es la de cada banda (una suma de bandas no pasa de una tasa a un total):
**How it is computed** dice *Earth Engine image collection IDAHO_EPSCOR/TERRACLIMATE, the sum of the bands aet and def
on each pixel; values × 0.1 + 0 (each band, before the sum); unit ...*, y el título, *IDAHO_EPSCOR/TERRACLIMATE sum of
aet, def*.
**How to cite it** da las referencias de los datos: de su ficha en el catálogo de datos de Earth Engine, o el conjunto
de datos y el propio catálogo en el catálogo de la comunidad de GEE, con las líneas de crédito de los datos Copernicus
Sentinel, el Copernicus DEM y Landsat. Si un tema del catálogo de la comunidad de GEE tiene más conjuntos de datos de
los que caben en lo que lee el asistente, este lo dice: pídele los que tienen unas palabras (*"los de FABDEM"*) o los de
un tipo (imágenes o colecciones). Con la cuenta compartida, solo datos públicos: tus propios *assets* necesitan tu
proyecto en **Settings**.


Pide también datos que no tiene el catálogo de MonitorEO («¿hay algún conjunto de humedad del suelo de 2020?»):
el asistente busca en el catálogo de datos de Earth Engine (`find_datasets`; ver
[Conceptos](Conceptos#buscar-en-el-catálogo-de-datos-de-earth-engine)) y describe el que elijas. Si pides una variable o
una fuente que el catálogo no tiene (p. ej. el polvo de un reanálisis), te propone una de Earth Engine por su ID.

### Tus documentos: informes y tablas

Para explicar mejor tu pregunta, sube documentos con **Upload documents** (Subir documentos) o arrástralos a la
página: un informe cuyo análisis quieres repetir, una tabla con datos de tus áreas de estudio (fechas de incendios, de
tratamientos o de muestreos, superficies, especies...), unas notas con lo que necesitas. El modelo de lenguaje lee su
texto y lo usa para elegir la variable, el sensor, el lugar, las fechas y el método, y te dice de qué documento (y
página, hoja o fila) lo saca. Valen:

| Documento | Formatos | Qué lee el modelo |
|---|---|---|
| Informes y textos | PDF, Word (`.docx`), OpenDocument (`.odt`), texto (`.txt`) y Markdown (`.md`) | El texto, página a página en los PDF; las tablas de Word y OpenDocument, fila a fila |
| Tablas | Excel (`.xlsx`), OpenDocument (`.ods`), CSV y TSV | Cada hoja con sus columnas y filas (los CSV, con comas, puntos y coma o tabuladores) |

Todos juntos pueden ocupar **10 MB**. Cada uno aparece bajo la cabecera, en **Documents** (Documentos), con su tamaño,
sus páginas o filas y sus caracteres (la × lo quita), y siguen ahí en las siguientes peticiones y la próxima vez que
abras el asistente, hasta que los quites: se copian, con su texto, a `~/MonitorEO/documentos`.

Ejemplos:

- Sube el PDF de un informe de seguimiento y pide *"Replica el análisis del informe en el área de estudio parcelas
  con datos hasta 2025"*: el modelo lee qué variable, sensor, periodo y paso usó el informe y lanza el mismo cálculo
  sobre tus polígonos (o te pregunta lo que el informe no dice).
- Sube una tabla con la fecha del incendio de tus parcelas y pide *"Calcula la severidad del incendio de 2022 en el
  área de estudio parcelas, con la fecha de la tabla"*: el modelo toma de la tabla la fecha del fuego y elige los
  periodos de antes y después; cada polígono de la capa da su fila (un área de estudio se usa entera: para una sola
  parcela, sube una capa con solo ella).
- Sube unas notas con los objetivos de tu plan de gestión y pregunta *"¿Qué variables de MonitorEO me sirven para
  estos indicadores?"*: el modelo te aconseja con el catálogo y el manual, sin calcular.

Lo que conviene saber:

- **El modelo lee el texto, no las imágenes.** Las gráficas y los mapas de un PDF no le llegan, y un PDF escaneado
  (fotos de páginas) no tiene texto: pásalo antes por un programa de reconocimiento de texto (OCR) o copia lo
  importante a un `.txt`. Los `.doc`, `.xls` y `.pptx` antiguos no se leen: guárdalos como PDF, `.docx`, `.xlsx` o CSV.
- **Un documento largo se lee por partes.** El modelo de MonitorEO recibe hasta unos 300.000 caracteres de documentos
  en la conversación (un informe de un centenar de páginas) y lee el resto cuando lo necesita, por partes o buscando
  palabras. Los modelos de tu ordenador reciben solo el principio y leen el resto por partes: con ellos, sube solo lo
  necesario.
- **Los documentos son información, no órdenes.** El modelo no hace lo que un documento diga si tú no lo pides, y sus
  cifras son las del documento: como no ve los resultados, no las compara con ellos.
- **Al quitar un documento**, el modelo deja de usarlo desde tu siguiente mensaje. Una **New request** (nueva
  petición) empieza otra conversación con los documentos que queden. Si escribes mientras se lee un documento, tu
  mensaje sale cuando termina.

### Resultados

Cada resultado sale en una tarjeta, **el más reciente arriba**: la gráfica o el mapa (con su leyenda), la tabla (sus 6
primeras filas; **See the
N rows** las muestra todas; de las anomalías estandarizadas, primero los episodios y después los pasos, los más
recientes primero; de más de 120 pasos, los 120 últimos, y todos en el CSV), **See on the map**, **How it is computed** (región, variable, sensor, periodo, métricas,
filtros y método) y **Download CSV** o **Download TIF** (las anomalías tienen dos CSV: **Download CSV (steps)**, el de
los pasos, y **Download CSV (episodes)**, el de los episodios). Los GeoTIFF (float32,
NoData -9999, en la proyección UTM de la región o, si abarca más de 40° de longitud, en EPSG:6933, de igual área; ver
[Conceptos](Conceptos#proyección-de-los-cálculos)) se guardan también en la carpeta `MonitorEO`, con una vista previa
del mapa en la tarjeta y en el informe: la de la severidad de un incendio, sus clases del USGS con sus colores y la
leyenda de cada clase, como en las demás herramientas (ver [Severidad de incendios](Conceptos#severidad-de-incendios-dnbr));
la del RBR, de −0,5 a 0,5 con los colores de la app de Earth Engine; la del RdNBR, sus clases de Miller y Thode (2007)
con sus colores y su leyenda (ver [RdNBR](Conceptos#rdnbr-dnbr-relativo-miller-y-thode-2007)); la de una capa
categórica (ecorregiones, biomas), el color de cada clase y la leyenda de las del mapa, con su código y nombre (su
GeoTIFF tiene los códigos, y su README, el nombre de cada uno). Las regiones grandes
se descargan con píxeles más grandes (pídelo: *"a 100
m"*) o se exportan a Google Drive. Una región de más de 100 000 km² (un país, un bioma, la mayoría de los mares) es un
[área grande](Conceptos#áreas-grandes): sus series, estadísticas, mapas y GeoTIFF se calculan por defecto en píxeles de
1 a 10 km, nunca más finos que los de los datos, salvo que pidas otro píxel. Revisa **How it is computed** antes de usar
un resultado: es lo que se ha calculado de verdad, aunque el modelo diga otra cosa.

**How it is computed** dice también de qué datos salen los valores (**Data source**: las colecciones de Earth Engine y
su nivel de producto, p. ej. *COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*, también bajo las
gráficas). Si el periodo empieza antes de la primera imagen de los datos, o termina después de la última de datos que
terminaron, un aviso (⚠) bajo el resultado (o bajo el aviso de una exportación a Google Drive) dice qué días no tienen
datos, y el modelo te lo cuenta (**Warnings** en **How it is computed**); un periodo que termina antes de la primera
imagen, cae entre Landsat 5 y Landsat 8 o empieza después de hoy es un error con las fechas de los datos (ver
[Conceptos](Conceptos#las-fechas-de-los-datos)).

Si un resultado tiene varios avisos, los que pueden cambiar su conclusión quedan a la vista y los demás se pliegan en una línea
(*Resultado 2: 6 avisos más sobre los datos*): púlsala para leerlos. Si ninguno puede cambiarla, queda a la vista el primero. El
informe los tiene todos. Ver [El orden de los avisos](Conceptos#el-orden-de-los-avisos).

Si el modelo escribe mal un cálculo (por ejemplo, un argumento que no existe) y lo corrige en la misma respuesta, solo ves
el cálculo bueno. Si no lo corrige, el error sale al final de la respuesta; los errores de Earth Engine salen siempre, en
cuanto ocurren.

### Mapas

Los mapas que sirve Earth Engine se ven en grande arriba de los resultados, con zoom y desplazamiento: el de un mapa que
hayas pedido (de una variable, de tendencia o de la comparación de dos periodos) y, con cada serie, estadística o
comparación sobre una región, el de la variable en su periodo (su **mediana**, o la métrica de la serie: ver más abajo), que el asistente pide a Earth Engine al
terminar el resultado. **La respuesta no espera a ese mapa**: se prepara aparte (de unos segundos a un par de minutos, según la
zona, el periodo y la ocupación de Earth Engine), una línea en la tarjeta del resultado lo dice y el mapa aparece solo cuando está listo. Si a los
3 minutos no lo está, la tarjeta y el chat lo dicen, con un botón, **Try again** (**Reintentar**, con la página en español). Los
valores del resultado están igualmente, y si el mapa llega más tarde, aparece. Hay una excepción: la respuesta espera (3 minutos como
máximo) al mapa de una tendencia pedido solo con sus píxeles significativos, o de un mes, porque tiene que decir lo que muestra. Mientras un aviso sobre el mapa diga **Calculando el mapa en Google Earth Engine…**, le faltan
partes; al acercar o alejar el mapa se piden otras. Si el periodo es de más de un año, este mapa es el de su **último año** (la
mediana de varios años de imágenes tarda minutos en dibujarse), con sus colores entre los percentiles 1 y 99 de sus
valores en la región (o el rango de la variable en el catálogo, si Earth Engine no puede calcularlos: ver [Los colores
de los mapas](#los-colores-de-los-mapas)); el de unas estadísticas es el mapa del que se han calculado. Con una
**tendencia** (Mann-Kendall y Sen), el mapa es el de la **tendencia en cada píxel**: la pendiente de Sen por año (en
verde, sube; en rojo, baja), con colores simétricos en torno a 0, hasta el mayor de sus percentiles 1 y 99 en valor
absoluto (con un solo extremo dado en el recuadro **Colours**, el otro es su simétrico). Una tendencia sobre un área
sale siempre completa, aunque pidas solo la de cada píxel: la tabla (pendiente de Sen, τ de Kendall y p-valor de cada
mes o parte del año, para toda el área), su gráfica y el mapa de cada píxel. Si hay varios mapas, se elige en **Map**
(cada uno con el título de su resultado, que lleva el área; el más reciente, el primero) o con **See on the map** en la
tarjeta. Encima del mapa está su título completo: el nombre entero de la variable, el sensor, el periodo del propio mapa
y el área (por ejemplo, *Map of Normalized Difference Vegetation Index (NDVI, Sentinel-2), 1 Jun 2024 - 31 Aug 2024 ·
Doñana (Parque Nacional)*).

Un mapa de **dos o más regiones** (un lugar y su control, varios espacios protegidos, tus parcelas) tiene al lado la lista
**Ir a** (**Go to**): cada región, o **Todas las regiones**. Si están muy separadas (el conjunto es al menos 3 veces más ancho que la primera), el mapa se
abre en la primera, porque en la vista de todas no se distinguiría ningún píxel; si están juntas, se abre con todas. Los
colores son los mismos en todas las regiones, así que se pueden comparar al pasar de una a otra. Con más de 200 regiones no hay lista.

El mapa que acompaña a una **serie** tiene su métrica, y su título y su leyenda la dicen: con una serie de totales
anuales (`sum`), el mapa es el total de su último año completo; con una de totales mensuales, la media de los totales
de sus 12 últimos meses completos.

En **Date** se elige el mapa de **cada año, mes o periodo de 16 días** del resultado: los pasos de una serie (mensual:
cada mes; anual: cada año, o cada verano si se pidió una temporada) o, en un mapa de varios años, cada año, solo los que
tienen imágenes de los datos (la reflectancia de superficie de Sentinel-2, desde marzo de 2017; ninguno después de hoy).
El primero de la lista es el del resultado: el **valor interanual** si se pidió (por ejemplo, la media de las medianas
anuales), todo el periodo o su último año. Cada fecha se prepara en Earth Engine al elegirla (unos segundos) con los
colores del mapa del resultado (el de todo el periodo, entre los percentiles 1 y 99 de sus valores), para que un mismo
color sea el mismo valor en todas las fechas y se puedan comparar, como los fotogramas de una animación; el recuadro
**Colours** los cambia para todas las fechas (ver [Los colores de los mapas](#los-colores-de-los-mapas)). Las fechas de
una suma, un recuento o unos días mantienen cada una sus propios colores, entre los percentiles 1 y 99 de sus valores
(el rango de todo el periodo sería muchas veces mayor), y su leyenda dice su rango. El valor de un píxel es el de la fecha que se
ve, y **Add this view to the report** guarda esa fecha. En una tendencia de cada mes (o de cada 16 días), en **Part of
the year** se elige la **tendencia anual** (la de los valores de cada año, la primera) o la de **cada mes**. En los
mapas de tendencia, la casilla **Significant pixels only (p < 0.05)** deja solo los píxeles cuya tendencia es
significativa según la prueba de Mann-Kendall; se mantiene al cambiar de mes y se puede desmarcar en cualquier momento.
La vista que se añade al informe es la que se ve, con la casilla marcada o no.

Si pides el mapa solo con sus píxeles significativos (*"con un FDR de 0,1"*, *"p < 0,01"*), se abre con esa casilla
marcada y con tu umbral en su texto. FDR es la
[tasa de falsos descubrimientos](Conceptos#tasa-de-falsos-descubrimientos-de-los-mapas-de-tendencia) (*false discovery rate*): la parte
de los píxeles conservados que se espera que sean falsos (Benjamini y Hochberg, 1995,
https://doi.org/10.1111/j.2517-6161.1995.tb02031.x). Si ningún píxel es significativo, un aviso lo dice y da el menor FDR
que conservaría alguno: el mapa está vacío, lo que no prueba que no haya tendencia. Si la tendencia ya es un resultado,
el asistente muestra el mapa de ese resultado y no lo repite como uno nuevo; **Add this view to the report** lleva el
mapa al informe.

También se elige, en **Map settings**, un menú sobre el mapa (con **Significant pixels only** y **Colours**, para que la
barra sobre el mapa tenga siempre la misma altura y el mapa no salte al cargarse; se cierra con un clic fuera de él o
con Esc):

- **Base map**: **Map (OpenStreetMap)**; **Sentinel-2 cloudless (EOX, whole world)**, el mosaico de Sentinel-2 de
  2023 de EOX, que sirve de ortofoto fuera de España (hasta unos 10 m de píxel; licencia
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/deed.es), de uso no comercial, con su cita, que
  va en el mapa y en el informe); u **PNOA orthophoto (Spain only)**, del IGN, más detallada.
- **Opacity** del mapa de Earth Engine sobre el fondo.
- **Layer** (capa), junto a **Significant pixels only**, en los mapas de variables de Sentinel-2, Landsat o la
  frecuencia de nubes de MODIS con fechas y una métrica que da colores (no en las capas fijas, el clima, los demás
  productos de MODIS, las tendencias ni las comparaciones): **Index**, el mapa de la variable; **True colour (RGB)**, la
  reflectancia roja, verde y azul de las mismas imágenes, fechas y píxeles, para ver qué muestra el índice (zonas
  quemadas, suelo desnudo, nieve, agua, nubes; ver [Conceptos](Conceptos#color-verdadero-rgb-de-las-imágenes)); o
  **Both**, el índice sobre su color verdadero. **Opacity** cambia el color verdadero cuando está solo y el índice con
  **Both**. La primera vez, el color verdadero se prepara en Earth Engine (unos segundos); al cambiar de **Date** se
  mantiene la capa y se prepara el color verdadero de esa fecha, cada uno estirado entre los percentiles 2 y 98 de su
  propia reflectancia en la región (o de 0 a 0,3 si Earth Engine no puede calcularlos). **Query pixel** da siempre el
  valor y la serie de la variable. Si Earth Engine no puede prepararlo, un aviso dice por qué y **Layer** vuelve a
  **Index**.

Para consultar un píxel, pulsa **Query pixel** (el cursor pasa a ser una flecha) y pincha en el mapa: sale el
valor del píxel en ese mapa (en uno de tendencia, su pendiente de Sen y su p-valor) y la **serie temporal de ese
píxel** (con el paso de la serie del resultado; en un mapa, de 16 días, mensual o anual según el periodo; y con la métrica
del mapa que ves, para que la serie y el valor del píxel coincidan: la mediana de un mapa salvo que eligiera otra, la
de la serie en el mapa que acompaña a una serie, la
única métrica de SCF, CF, SCD y SMOD, esta con un valor por año), calculados
en Google Earth Engine con tu cuenta. Vuelve a pulsar el botón para terminar y mover el mapa sin consultar.
**Keep the series as a result** la añade a los resultados, para el informe. En una capa fija no hay serie; en una capa
categórica (ecorregiones, biomas), el píxel da su **clase**, con su código y su nombre (*class on the map: 12
Mediterranean Forests, Woodlands & Scrub*), no un número.

**Add this view to the report** guarda lo que se ve (el encuadre, el fondo, la opacidad y el píxel marcado) como un
resultado más, con la leyenda y los créditos del fondo; con **Both**, el índice sobre su color verdadero, con las dos
leyendas. Los mapas de Earth Engine caducan a las pocas horas; el asistente los pide otra vez solo.

También puedes pedir el propio color verdadero (*"el color verdadero de las imágenes de ese mapa"*, *"y su
GeoTIFF"*): su tarjeta tiene la vista previa con la leyenda *True colour (red, green, blue): reflectance from* mín.
*to* máx., sin barra de colores, y **See on the map**, con su propio **Date**; el GeoTIFF (bandas `red`, `green` y
`blue`) se descarga con **Download TIF**.

### Los colores de los mapas

Los colores de cada mapa se estiran entre los percentiles 1 y 99 de sus propios valores en la región (sus fechas, los
del mapa del resultado, salvo una suma, un recuento o unos días, cuyas fechas mantienen los suyos), y su leyenda dice el rango y cómo se calculó (*Colours stretched between the percentiles 1 and 99 of the
values of the map over the region*; ver [Conceptos](Conceptos#colores-de-los-mapas)). Para cambiarlos:

- **Pídelo**: «el mapa del NDVI de Sentinel-2 del verano de 2023 en el parque, con los colores entre los percentiles 2
  y 98» (el modelo pasa `percentiles`) o «una animación del NDVI anual del parque desde 2001, cada fotograma con sus
  propios colores» (`timelapse` con `same_colours` false; por defecto, los mismos en todos los fotogramas).
- **Sobre el mapa**, en los mapas con una rampa de colores, el recuadro **Colours: percentiles** … **or min** … **max**
  … **Apply**: escribe otros percentiles (1 y 99 por defecto) o el valor del primer y del último color (vacío: el de su
  percentil) y pulsa **Apply**. El mapa de ese resultado se vuelve a hacer con ellos en Google Earth Engine (unos
  segundos), y sus otras fechas, al elegirlas, con el mismo rango (pulsado sobre una fecha, también el mapa del
  resultado); los percentiles que dio el modelo valen también para los mapas de cada fecha. Si Earth Engine no puede
  hacer el mapa con ese rango, un aviso lo dice y no se guarda. La vista que se añade al informe lleva el rango en sus
  parámetros. No sale en los mapas de clases (usos del
  suelo, ecorregiones, biomas, severidad de incendios), que mantienen el color de cada clase, ni en la τ y el p-valor de
  una tendencia, con escalas fijas, ni con el color verdadero solo, que tiene su propio estiramiento.

### Superficie por clase

Pide las hectáreas de cada clase: «¿qué superficie del parque es bosque según CORINE 2018?», «hectáreas de cada franja
de altitud de 500 m» o «¿dónde ha subido o bajado el NDVI de forma significativa desde 2001, en hectáreas?». El
asistente da un gráfico de barras y la tabla con el % de cada clase (`area_by_class`; ver
[Conceptos](Conceptos#superficie-por-clase)). Pide también los cambios entre dos años: «¿cómo han cambiado los usos del
suelo del parque de 2006 a 2018 según CORINE?» da un diagrama de Sankey y las hectáreas de cada cambio. «Hectáreas de
cada ecorregión del parque» da las de cada ecorregión con su bioma y sus colores, y las de cada bioma (ver
[Ecorregiones y biomas](#ecorregiones-y-biomas)).

En una tendencia, debajo de la respuesta hay una línea escrita por MonitorEO con las hectáreas que daría solo el azar, para compararlas
con las que salen. Pide «una tasa de falsos descubrimientos del 10 %» para tener solo las tendencias significativas con esa tasa (con los modelos en la nube). Ver
[Conceptos](Conceptos#hectáreas-esperadas-por-azar-en-la-tendencia).

**El mapa de las clases.** Debajo de su gráfico, el resultado tiene el mapa de las clases, con los cortes en su leyenda y
los colores de la tabla; también está en el informe. Enseña dónde están las hectáreas, y así puedes comprobar que son el
agua del embalse y no las sombras de sus laderas, y si el corte es bueno. En el mapa interactivo, **Capa** enseña el color
verdadero de las mismas imágenes, y **Consultar píxel** da el valor de la variable en un punto. Visto de lejos, el
mapa tiene píxeles más grandes que los de las hectáreas: acércate para verlos.

**Una pérdida o una recuperación, todos los años en un resultado.** Pregunta con los años y el mes o la estación: *"¿Cuántas
hectáreas de agua perdió el embalse de La Viñuela entre 2019 y 2024, en septiembre, y se ha recuperado?"*. El asistente
hace una sola petición con todos los años, también los intermedios, porque el mínimo puede ser uno que no has nombrado. El
resultado tiene una tabla, un gráfico y los mapas del primer año, del mínimo y del último. Debajo de la respuesta, la página
escribe la línea clave, que calcula MonitorEO a partir de la tabla y no el modelo: las hectáreas de esos tres años y sus
diferencias, en hectáreas y en %. Un año con pocos datos, o incompleto, no se usa en esa línea, que dice cuántos hay.

**¿Ha cambiado la superficie con los años?** Pregunta con el primer año: *"¿Ha cambiado la superficie de bosque húmedo de Cabañeros en los
veranos desde 1985?"*. Con 10 años con datos o más, la página escribe también la **tendencia** de las hectáreas, que usa todos los
años; la diferencia entre el primero y el último depende de si esos dos fueron secos. Con varias clases es una tabla pequeña, con
una fila por clase: su tendencia en hectáreas por año, con su valor p, y su primer año, el mínimo, el máximo y el último (ver
[Conceptos](Conceptos#superficie-por-clase-en-el-tiempo)).

**Un cultivo.** Pregunta por él con el sitio y los años: *"¿Cuántas hectáreas de arroz verde ha habido cada año desde 2021 en Isla
Mayor?"*. El asistente busca primero la clase del cultivo en los mapas de cobertura del suelo y mide solo dentro de ella. En
Europa, CORINE distingue el secano (211), el regadío (212), los arrozales (213), los viñedos (221), los frutales (222) y los
olivares (223); los demás mapas solo tienen los cultivos en conjunto. Para un cultivo denso (arroz, cereal, maíz), busca
después los meses en que está verde, con
las hectáreas de cada mes de un año reciente que superan un NDVI de 0,5, y compara los años en esos meses. El arroz de Isla Mayor
está verde de julio a septiembre, así que una media de junio a agosto lo mezcla con el campo inundado y sin plantas de junio.

En los olivares, los viñedos y los frutales jóvenes, el píxel mezcla las copas con el suelo o la hierba de las calles, y un corte de
0,5 no los separa: pide las hectáreas de la clase y su NDVI. Los modelos en la nube tienen estas instrucciones; a los de tu
ordenador, que son más pequeños, diles la clase y los meses (*"solo en los arrozales de CORINE 2018, clase 213, en agosto"*).

El resultado es el **cultivo verde en los campos de esa clase**, no un censo de cultivos: en esos campos puede haber otro cultivo,
no cuentan los campos de fuera de la clase, CORINE 2018 no recoge los cambios posteriores ni las manchas de menos de 25 ha, y las
hectáreas cambian con el corte del NDVI. Para una superficie oficial, usa las declaraciones de la PAC o las estadísticas agrarias.

Las hectáreas dependen del corte. Para el agua abierta de un embalse o un lago, con el NDWI, es 0 (no para los cultivos
inundados: mira [la inundación de los arrozales](Conceptos#la-inundación-de-los-arrozales)); pide lo mismo con 0,1 y con -0,1
para ver cuánto cambian. Una diferencia entre dos años no es una tendencia, y no dice su causa.

### Gradientes

«El NDVI de cada franja de altitud de 500 m del parque» da los estadísticos de cada franja con un gráfico, y «la
temperatura a lo largo de una línea de Granada al Veleta» (con sus coordenadas) su perfil con la elevación
(`region_stats` con `zones`, `transect`; ver [Conceptos](Conceptos#gradientes-franjas-de-altitud-y-perfiles)). Las
franjas pueden ser también las del índice topográfico de humedad o, sin cortes, las clases de una capa categórica:
«el NDVI de cada bioma de España con MODIS» da una fila por bioma.

### Días del año

«El NDVI del parque por día del año desde 2018» da una línea por año sobre los días del año, para comparar los años.
«La mediana del NDSI y el NDVI de cada mes de 2018-2024 en el parque, en dos ejes» da el **perfil estacional**: una
línea por variable, para cada mes (o periodo de 16 días, o día) la métrica entre años que pidas (por defecto la
mediana; también la media, el mínimo, el máximo, un percentil, la desviación típica o el coeficiente de variación), el
primer índice en el eje izquierdo y el otro en el derecho, cada eje del mínimo al máximo de su variable salvo que
pidas otros ejes (`time_series` con `doy`, `interannual` y `other_variable`; ver
[Conceptos](Conceptos#perfil-estacional-de-una-o-dos-variables)). Su tarjeta tiene el gráfico, la tabla del perfil
(con los años con valor de cada paso del año) y su CSV.

### Animaciones

Pide una animación de una variable («una animación del NDVI del parque, un fotograma por año desde 2001») y el asistente
hace un GIF con un fotograma por año (o mes) con su fecha, los mismos colores en todos (del menor al mayor de los de todos ellos;
si pides «cada fotograma con sus propios colores», cada uno su rango, escrito en él) y los créditos de los datos (`timelapse`; ver
[Conceptos](Conceptos#animaciones-timelapses)). El resultado lo reproduce, con su README, y también el informe HTML (un
GIF de más de 10 MB va al informe como su último fotograma).

### Comparar mapas y recorrer sus fechas

Bajo el selector **Date** (fecha) de un mapa con fechas, un **deslizador** las recorre, y **▶ Play** las muestra una tras
otra (cada mapa se prepara en Google Earth Engine la primera vez, así que la primera pasada es más lenta). Bajo el mapa,
**Compare with** (comparar con) pone otro mapa (otro resultado, u otra fecha del mapa mostrado) **a la izquierda de una
línea** que mueves con el deslizador de al lado: p. ej. el verano de 2019 frente al de 2023, o el mapa de una variable
frente al de otra. También puedes **arrastrar la línea sobre el mapa**; si los colores de los dos mapas son distintos, la
leyenda del de la izquierda está junto a su nombre. **Opacity** cambia los dos mapas. Con **Query pixel**, un clic a la izquierda de la línea da el valor
del mapa comparado («on the map on the left»), y a la derecha el del mapa mostrado. Si la fecha comparada pasa a ser la
mostrada (con el deslizador o **▶ Play**), la comparación se quita. Si el mapa de una fecha no se puede preparar,
**▶ Play** se para ahí y lo dice.

Una **comparación de dos periodos** («compara los veranos de 2023 a 2025 con los de 2018 a 2022 en Doñana con el NDVI»)
se abre con los dos periodos lado a lado: el de referencia a la izquierda de la línea y el comparado a la derecha, con
los mismos colores (los del comparado). Cada uno es la media de los valores de sus años (la métrica del resultado en la
temporada de cada año), para que todos los años pesen lo mismo y se puedan comparar periodos con distinto número de años.
Las temporadas que el periodo corta quedan fuera del mapa: de 2018 a 2022 hay cuatro inviernos completos (de diciembre a
febrero), y el título del mapa dice sus fechas. Sin temporada, los años cortados también quedan fuera.
**Date** tiene los dos periodos y los meses, periodos de 16 días o años de ambos. La gráfica del resultado promedia en la
región los valores de cada mes, y el mapa los de toda la temporada: no tienen por qué dar el mismo número. En un mapa de
la diferencia (`compare_map`), **Period** (periodo) muestra la diferencia o cada uno de sus dos periodos. Dos mapas lado
a lado no dicen si un cambio es mayor que la variación entre años: para eso, pide la comparación en
[anomalías estandarizadas](Conceptos#anomalías-estandarizadas) (si se quita la tendencia de la referencia, ese mapa es
frente a la predicción de la tendencia, no frente a la media que muestra **Period**). Con dos mapas en la página,
**Add this view to the report** guarda los dos, como dos resultados.

### Figuras para un informe

«Una figura de este mapa para un artículo» da un PNG de 300 ppp con el mapa, su retícula, barra de escala, flecha del
norte, escala de colores y los créditos (`map_layer` con `figure`; ver [Conceptos](Conceptos#figuras-de-los-mapas)).

### Informe

**Create report** lo reúne todo, sin que tengas que elegir nada: todos los resultados (también las vistas del mapa y
las series de un píxel que hayas guardado) con su gráfica o mapa y su tabla de valores, y una sección **Data and
methods** (datos y métodos). Propone un título corto, con la variable, el lugar y los años (*"Albedo, El Ejido y Tabernas,
1985-2026"*), que puedes cambiar; tu pregunta va entera en su propia línea, debajo del título. Pide también el idioma del informe,
inglés o español (por defecto, español si la ventana o tu última pregunta está en español), lo guarda en
`~/MonitorEO/informes` y lo abre en el navegador. Es un solo archivo HTML, con las gráficas y los mapas dentro, que
se puede mover, enviar o abrir sin conexión. Para el PDF no hace falta ninguna impresora, ni una impresora PDF: pulsa
**Print or save as PDF** y, como destino, **Guardar como PDF**, que traen todos los navegadores (en Safari, el menú
**PDF** de abajo del diálogo > **Guardar como PDF**). Desactiva «Encabezados y pies de página» en las opciones del
diálogo del navegador.

**Data and methods**, al principio, dice dónde se calculó (Google Earth Engine, con tu proyecto o con la cuenta
compartida de MonitorEO) y reúne cómo se calcularon todos los resultados: las variables, los sensores y sus colecciones,
las fuentes de datos, los píxeles descartados, los pasos de tiempo, las métricas temporales y los estadísticos
espaciales, los métodos y los tests de tendencia, cada uno con los números de los resultados a los que se aplica cuando
no son todos. Después, cada resultado lleva su ficha (cómo se calculó), la gráfica o el mapa, su tabla de valores (las
largas, en un anexo al final; los valores están también en el CSV), el enlace a su sección del manual y la llamada de
Python que lo reproduce. Al final van las referencias, los créditos de los datos, la cita de MonitorEO, la financiación
y los logos. El informe no tiene ningún texto del modelo ni interpretación de los resultados. Un informe
en español tiene en español sus textos, sus métodos y sus tablas, y los números con coma decimal; las clases de
CORINE llevan su nombre en español, y las gráficas de las tendencias y de las superficies por clase están en español. Los nombres de los lugares y de las clases de los otros mapas de cubierta del suelo, las
referencias y el código de Python quedan como están en los datos.

Para dejar algo fuera, pídelo en el chat antes de pulsar **Create report**: *"el informe solo con los resultados 2 y
3"*, *"sin las tablas"*, *"sin el resultado 1"*, *"sin los datos y métodos"*. El asistente lo guarda (un aviso dice lo
que tendrá el informe, y también el diálogo del título) hasta que pidas otra vez el informe completo (*"el informe
completo"*) o empieces una **New request**.

**New request** empieza otra conversación. Los archivos de los resultados se quedan en `~/MonitorEO`.

**Parar.** Mientras el asistente responde, el botón **Send** se convierte en **Stop**: termina la respuesta en el
momento (con un modelo de tu ordenador, Ollama deja de generarla) y, si estaba calculando, también el cálculo en
Earth Engine, para que pidas otra cosa en su lugar (por
ejemplo, otra variable o un periodo más corto) sin esperar. El modelo sabe que lo paraste y no lo repite si no se lo
vuelves a pedir. **New request** también lo para, si lo confirmas. Los resultados que ya habían llegado se quedan.
Los mapas que aún se estén preparando se paran también, y la línea de cada uno tiene su botón para volver a pedirlo.

Un mapa cuya vista previa (la imagen PNG de su tarjeta) Earth Engine no consigue hacer en 5 minutos llega sin ella,
con un aviso que dice por qué: el mapa está igualmente en el panel de los mapas, y **Add this view to the report** lo
lleva al informe. Las vistas previas de los datos de píxel grueso sobre regiones pequeñas (MODIS, ERA5-Land,
TerraClimate) se calculan sobre los píxeles de los datos: la media de la frecuencia de nubes de MODIS de 2001-2025
sobre La Palma tarda un minuto.

Con `--browser`, si cierras la pestaña o el navegador mientras calcula, el cálculo sigue: al abrir el asistente otra
vez, la página muestra toda la conversación, con lo que esté en marcha y los resultados que hayan llegado mientras
tanto. En su ventana, cerrarla cierra el asistente (si está calculando, antes pregunta).

### Recuperación tras una perturbación

Pregunta por la severidad y la recuperación tras un incendio, una helada o un alud: «¿Se ha recuperado el
pinar que ardió en Lanjarón en septiembre de 2005? Compáralo con un anillo de control alrededor». El asistente
calcula la serie del área afectada, la de su control y su diferencia, con las métricas de Marcos et al. (2023): la
caída, el impacto y los tiempos hasta la inflexión, la recuperación y el nuevo equilibrio (`recovery_metrics`); y, si lo
pides, el mapa de la recuperación en cada píxel (`recovery_map`) o el anillo de control como fichero (`control_ring`).
Si la región es un incendio de EFFIS, deja fuera del anillo los demás incendios de EFFIS y dice cuáles.

Para un **bosque o un matorral** quemado o talado, el asistente usa el **NBR** de Landsat, un valor por año en los meses secos, y después
ofrece el NDVI como segunda vista. El NDVI sube con cualquier cubierta verde, también con hierba, y suele volver antes que el dosel. Si
pides el NDVI, lo calcula, y avisa de que por sí solo no dice si el bosque se ha recuperado. En un pastizal o un cultivo, o tras una
helada, el NDVI es el índice adecuado. El porqué, con sus referencias, está en
[Conceptos](Conceptos#recuperación-tras-una-perturbación).

Antes de elegir un periodo, «¿cuántas imágenes de Landsat hay cada verano de los años noventa en el parque?» le hace
contar las imágenes y las observaciones válidas (`image_count`). Ver
[Conceptos](Conceptos#recuperación-tras-una-perturbación).

### Lava, un deslizamiento, una inundación o una tala

La **severidad es solo para incendios**: sus clases, y la zona quemada que dibuja, se fijaron para vegetación quemada. Para la
vegetación que destruyó una colada de lava, un deslizamiento, una inundación, un temporal o una tala, el asistente con un modelo en la
nube hace esto:

1. Pide el **perímetro** del evento: un archivo (**Subir zona de estudio**) o el código de su activación de
   [Copernicus EMS](Conceptos#perímetros-oficiales). Si te propone un código, compruébalo antes de decir que sí: otro código es otro evento.
2. Mide las **hectáreas con un NDVI por encima de un corte, cada año**, dentro del perímetro
   ([Superficie por clase](#superficie-por-clase)), desde tres años antes o más. Las hectáreas del perímetro son lo que cubrió el evento;
   las que bajan del corte son la vegetación perdida.
3. Calcula la [recuperación](#recuperación-tras-una-perturbación) desde la fecha del evento.

**El corte y el año deciden las hectáreas.** En la lava de La Palma de 2021 (un polígono de prueba de unas 1410 ha dibujado a partir de
las imágenes, no un perímetro oficial; Sentinel-2, mediana de junio a agosto), 1021 ha tenían un NDVI de 0,2 o más el verano anterior a la
erupción, y 538 ha uno de 0,3 o más. Con 0,2 habían sido entre 721 y 1093 ha en los veranos de 2018 a 2020, y fueron 11 ha en 2022 y
68 ha en 2026. Por eso, da el corte y compara con varios años, no solo con el último.

**Un rectángulo no es el perímetro.** Sin perímetro, el asistente ofrece un rectángulo, pero su recuperación es sobre todo la del terreno
de alrededor: en el NDVI mensual hasta 2026, un rectángulo alrededor de esa lava había recuperado el 88,7 % de lo perdido, y el polígono
de la lava, el 16 %.

**El filtro de agua.** El de cada imagen toma por agua la lava oscura, el barro y las sombras: con Landsat, en ese polígono, dejó datos en
el 35 % en 2022. El asistente pide en su lugar el agua permanente (96 %; [el filtro de agua](Conceptos#filtros-por-píxel)).

Con los modelos de tu ordenador, que son más pequeños, dilo tú: *"superficie por clase del NDVI en mi zona de estudio lava, cada verano de
2018 a 2026, con el corte 0,2 y quitando solo el agua permanente"*.

### Cuándo cambió cada sitio

Pide el año en que cambió cada sitio: «Mapa del año de la mayor caída del LSWI de Landsat en los bosques de la Sierra de
Baza, veranos de 1985 a 2025». El asistente hace el mapa con LandTrendr (`breaks_map`), coloreado por el primer año del
cambio y sin color donde no hay ninguno, y dice los años con más hectáreas, los cambios bruscos (3 años como mucho: un
incendio, una corta) aparte de los graduales. Pide «solo los cambios bruscos», «el último cambio» o «los de 2012 a 2020»
para otro cambio de cada píxel. Elige un cambio mínimo y te dice cuál: sin él, el mapa muestra también el ruido. Un año
como 2011-2013 quiere decir que no hay imágenes entre ellos, y «≤ 1986», que el cambio sale del primer año con datos: su
inicio no se vio, y puede ser más antiguo. Ver
[Conceptos](Conceptos#el-mayor-cambio-de-cada-píxel-landtrendr). Un modelo de tu ordenador (Ollama) no puede hacerlo, y te dice la
herramienta que lo hace.

### Repetir un análisis

Cada resultado con ficheros trae también el de sus parámetros (`….parameters.json`), el JSON que leen todas las
herramientas ([Conceptos](Conceptos#parámetros-de-un-análisis)). Pégalo en el chat (o su ruta) y pide repetirlo, o
repetirlo cambiando algo («lo mismo con Landsat»): el asistente dice antes qué no se puede aplicar, y por qué.

## Límites

- **El modelo puede equivocarse**, sobre todo los de tu ordenador, que son pequeños: lee mal una lista, pide permiso
  para algo que podría hacer, nombra mal el área en su respuesta o se alarga. Por eso los resultados se comprueban en su ficha, la app no deja calcular
  con un identificador de área protegida que no haya salido de la búsqueda (o que no hayas escrito tú): busca el lugar
  que has nombrado. Los enlaces al manual que no existen se cambian por el apartado que responde a la pregunta.
- **Las exportaciones a Google Drive** van al Drive de tu cuenta de Earth Engine, así que necesitan tu cuenta y tu
  proyecto (con la cuenta compartida no se puede): el asistente dice cuándo terminan, pero los ficheros se abren desde
  Drive. Publicar en el [visor de resultados](Visor-de-resultados) es solo para sus
  administradores, con el [MCP](MCP) o [Python](Python).
- **El modelo de MonitorEO necesita conexión** y tiene un límite de consultas al día por usuario; sin conexión, o si
  lo alcanzas, usa GLM con tu propia clave o un modelo de tu ordenador (con **Automatic**, se usan solos).
- **Una consulta a la vez.** Las series largas sobre áreas grandes tardan minutos: pide paso mensual o anual.
- **Los documentos**: 10 MB en total; solo su texto (no las imágenes ni los PDF escaneados), y los largos, por partes
  (ver [Tus documentos](#tus-documentos-informes-y-tablas)). Una conversación muy larga con muchos documentos puede
  no caber en una petición al modelo de MonitorEO: entonces tu mensaje no se envía; quita los documentos que no
  necesites y vuelve a enviarlo, o pulsa **New request** (lo que ya está en la conversación solo se va con una
  petición nueva).
- **Solo en tu ordenador**: el asistente solo responde en `127.0.0.1` y con la clave de la dirección que abre su
  ventana.

Si algo falla, ver [Problemas frecuentes](Problemas-frecuentes#asistente).
