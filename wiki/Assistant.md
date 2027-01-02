*[Versión en español](Asistente)*

# AI assistant

The assistant is a simpler way to use the [MCP server](MCP-server): a chat in its own window, on your computer, with the
language model of MonitorEO, **Claude Sonnet 5.5** by Anthropic, which runs in the cloud through MonitorEO, with nothing to
install and no account or key; or, if you prefer, with an open model that runs on your own computer (with
[Ollama](https://ollama.com)), which answers worse (see [Which model](#which-model)). You ask in plain language for what you want to compute, for example
*"Monthly NDVI in Doñana National Park in 2024"*. The assistant looks for the area, chooses the variable and the sensor,
starts the computation, shows the Earth Engine maps (click on a pixel to see its value and its time series) and
gathers the results into a report to print or save as PDF.

The texts of the window can be in English or in Spanish: choose it in the list of language at the top right
(**English** / **Español**), which is remembered for the next time (by default, the language of your browser). You can
write in English or in Spanish: the assistant answers in the language of each question (a Spanish question gets a
Spanish answer). With the window in Spanish, the titles of the results, their tables, **Cómo se calcula** (**How it is computed**) and the charts of the trends and of the areas by class are in Spanish too, and the assistant names the buttons as you see them (**Consultar píxel**, **Comparar con**, **Crear informe**: **Query pixel**, **Compare with** and **Create report** in this manual). A report has its own language: see [Report](#report). The examples in this page are in English; they work the same in Spanish.

**The assistant does not interpret the results.** The figures, charts and maps go straight to your screen and to the
report. The model only receives an acknowledgement ("computed and shown"), without the values, so it cannot describe
them or draw conclusions. The standardized anomalies, the recovery after a disturbance, the change maps, the area by
class and the burn severity (their episodes, S95, RRT, hectares of each class and year...) are the exception: they are shown and go to the report like the others, and the
model also gets their values, to say which episodes, times or years there are (of the anomalies, the latest steps first: if a
long series does not fit, the oldest ones are left out and the model knows it). Of the steps of a series that see only a
part of the region, the model gets the number of images and the satellites, so that it can answer whether to trust a
year without guessing them. If the result has warnings or such steps, it also gets the pixel filters that were on and the
notes of its data, to explain the gaps with them and not with a guess about the place. Of a trend map, it is told which pixels the map shows and, when none is
significant, the warning that says so. If you ask, it answers that interpretation is a job for technical staff. It does advise on
which variable, sensor, period or tool to use, with the information of the MonitorEO catalog, answers questions about
MonitorEO with this manual (the wiki), reads the documents you upload to understand your question (a report to
replicate, a table of your plots: see [Your documents](#your-documents-reports-and-tables)) and, if something cannot be
done with the assistant, tells you which other MonitorEO tool does it.

It uses the same tools as the [MCP server](MCP-server), with the same results. The difference is who it is meant for:

| | Assistant | MCP with Claude or another assistant |
|---|---|---|
| Language model | That of MonitorEO in the cloud (Claude Sonnet 5.5) or an open one on your computer (Ollama) | The one of your client: Claude, etc. |
| The results | Shown, not interpreted | The assistant reads and explains them |
| Reports | HTML to print or save as PDF | Whatever you ask the assistant for |
| Tools | The computation ones, the GeoTIFF downloads and the exports to Google Drive | All of them, also publishing in the viewer (administrators) |
| Installation | An installer (double click on Windows; on macOS, double click or one command in the Terminal; one command on Ubuntu); with the model of MonitorEO, nothing more to download; with a model on your computer (optional), the assistant downloads it the first time | Python package and an MCP client |

## Where it computes

- **The computations** run in Google Earth Engine, with the **shared account of MonitorEO** or, if you type your project in
  Settings, with **your Google account and your Google Cloud project** (they count against its quota), as in QGIS,
  Python or the MCP. Note: under Google's terms, the operational management of a public administration needs a
  commercial Earth Engine project, not a non-commercial one like that of the shared account (see
  [Earth Engine account](Earth-Engine-account#non-commercial-and-commercial-use)).
- **The language model**, by default that of MonitorEO: **Claude Sonnet 5.5**, by Anthropic, through the server of
  MonitorEO (no account or key needed). It receives the text of the conversation (with that of
  your documents) and the figures of the anomalies, the recovery, the change maps, the areas by class and the burn severity, all of which goes to Anthropic, which
  does not use it to train its models ([its terms](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training)).
  If the credits of MonitorEO at Anthropic run out, **Gemini 3.8 Flash**, by Google, answers; with the paid tier of its
  API, it does not use the conversation to improve its products either ([its terms](https://aistudio.google.com/docs/terms)).
  If the model of MonitorEO does not answer and Settings has **Automatic** (the default) or **GLM**, **GLM** answers,
  by [Z.ai](https://z.ai) (Zhipu), and the conversation goes to Z.ai: with your own key, directly; without it, through
  the server of MonitorEO, with its backup key. With **a model on your computer** (see [Which model](#which-model)),
  the conversation does not leave it.
- **Your study areas** are sent to Earth Engine to compute on them; the model only sees their name.
- **Your documents** are read on your computer and **their text goes to the language model**: with the model of
  MonitorEO, to Anthropic (or to Google, if Gemini answers), under the terms above; with GLM, to Z.ai; with a model on your computer, it
  does not leave it. Do not upload confidential documents if you use the cloud model.

The window reminds you in its header, with the project and the model it uses. With the shared account you have your
Earth Engine computing **research EECUs** (100 EECU-h a month, for research only); when they run out you have to switch
to your own account (the error says so). When Earth Engine puts the project in restricted mode, the assistant warns of
it in the conversation. The assistant does not show the EECUs spent: its count was not that of
Earth Engine (see [Concepts](Concepts#eecus-and-research-eecus)).

## Installation

The installer does everything, with no administrator rights and no need to know how to use a terminal.

1. **Earth Engine account and project**, only if you want to compute with your own: see
   [Earth Engine account](Earth-Engine-account). Without them, the assistant uses the
   shared account of MonitorEO.
2. **Open the installer**:
   - **macOS**: choose how to install it, with a command in the Terminal or with the `.command` file. Both install
     the same. With either, if macOS asks whether **Terminal** may access files in your **Desktop** folder (or, with
     the `.command` file, in **Downloads**), click **Allow**: the installer leaves the app on the Desktop.

     **With the Terminal** (nothing to allow in Privacy & Security): open the **Terminal** (press `Cmd+Space`, type *Terminal* and Return),
     paste this command and press Return:

     ```bash
     /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/macos/instalar.sh)"
     ```

     It is the only time the Terminal is needed. macOS blocks unsigned programs downloaded with the browser, and the
     installer is not signed; what this command downloads is not blocked. Step by step:

     <img src="images/asistente-mac-1-terminal.png" width="600" alt="Step 1: Cmd and Space open Spotlight search; type Terminal and press Return with the Terminal application selected">

     <img src="images/asistente-mac-2-orden.png" width="600" alt="Step 2: in the Terminal window, paste the installation command with Cmd and V, after user@Mac ~ %, and press Return">

     <img src="images/asistente-mac-3-listo.png" width="600" alt="Step 3: the Terminal shows steps 1/3, 2/3 and 3/3 and ends with Done; the assistant opens in its own window and the Terminal can be closed">

     **With the `.command` file, without typing anything**: download
     [asistente-monitoreo-macos.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-macos.zip) and double-click it
     (Safari unzips it by itself). Inside is **Install the MonitorEO AI assistant.command**, the same installer; it comes
     in a zip so that it keeps its permission to run. Double-click it. As it is not signed, macOS does not open it
     the first time: it warns "… Not Opened" or "Apple could not verify…". To allow it, only once:

     1. Click **Done** (not **Move to Trash**).
     2. Open the Apple menu > **System Settings** > **Privacy & Security** and scroll down to **Security**, where it
        says that *Install the MonitorEO AI assistant.command* was blocked.
     3. Click **Open Anyway**. The button is there for an hour after the warning: if it is not, double-click the file
        again and go back to **Privacy & Security**.
     4. macOS asks again whether you want to open it: click **Open Anyway** again and, when it asks, confirm with your
        Mac password or Touch ID (if your user is not an administrator, with the password of an administrator). The
        Terminal opens with the installer; if not, double-click the file again, which is no longer blocked.

     On macOS 14 (Sonoma) or earlier it is enough to right-click (or Control-click) the file, then **Open** and
     **Open** again. If your Mac is managed by your organization and there is no **Open Anyway**, install it with the
     Terminal command.
   - **Windows 10 or 11**: download
     [asistente-monitoreo-windows.zip](https://github.com/monitoreo-obsnev/monitoreo/releases/latest/download/asistente-monitoreo-windows.zip), open it and double-click
     **Install the MonitorEO AI assistant.bat**. As it is not signed, Windows may warn "Windows protected your PC":
     click **More info** and **Run anyway**.
   - **Ubuntu 22.04, 24.04 or 26.04 LTS** (on a PC or on ARM): open the **Terminal** (press `Ctrl+Alt+T`), paste this
     command with `Ctrl+Shift+V` and press Enter:

     ```bash
     bash -c "$(wget -qO- https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/linux/instalar.sh)"
     ```

     It does not ask for your password, because it does not touch the system. It also installs the window of the
     assistant (Qt WebEngine), so on Ubuntu it is about 0.6 GB to download and 2.5 GB on disk.

   A window opens that tells you what it is doing. It downloads and installs Python, Earth Engine, GDAL and MonitorEO in
   the `MonitorEO` folder of your user (about 0.2 GB to download and 1 GB on disk, and on Windows 0.3 and 1.7 GB; on a Mac, one minute). You do not
   have to type anything.
3. When it finishes, the assistant opens in its own window, and **MonitorEO AI Assistant** is left on the **Desktop** (an
   app on macOS, a shortcut on Windows and on Ubuntu, where it is also among the applications: press the Super key
   and type *MonitorEO*) to open it again with a double click, with no Terminal or console. The
   installer window can be closed. To close the assistant, close its window (or, on macOS, `Cmd+Q`); with a model on
   your computer, its engine closes too. If it is computing, it asks first, because the computation would be lost.
4. In **Settings**, the first time:
   - **Earth Engine account**: if you do nothing, the assistant computes with the shared account of MonitorEO. To
     compute with your own (and export to Google Drive), click **Use my Google account**, which opens the browser to
     sign in as `earthengine authenticate` does (once per computer; it also works for QGIS, Python, R and the MCP), and
     choose in the list **Your project (optional)** the one of your account registered in Earth Engine: the list has the projects
     found, **The shared account of MonitorEO (no project)** and **Another project… (write it)**, to type one (the one
     you see at the top right of the Code Editor) and **Save**; **Look again** looks for them again. Google does not
     let MonitorEO list all your projects, so it gives those it finds (that of `earthengine set_project`, those of the
     Google Cloud CLI, the `ee-<user>` project that the Earth Engine registration creates, those of BigQuery and, when
     one of them has the Resource Manager API enabled, all of them), each one checked in Earth Engine without
     computing: if yours is missing, write it ([Earth Engine account](Earth-Engine-account#3-your-project-in-monitoreo)).
     To go back to the shared account, choose **The shared account of MonitorEO (no project)**.
     With your account, **Change account** signs in with another one and **Log out** signs your Google account out of
     Earth Engine on this computer (it revokes its permission and deletes its credentials, also for QGIS, Python, R,
     the command line and `earthengine`): the assistant goes back to the shared account.
   - **Language model**: nothing to do. By default it is **Automatic**: the model of MonitorEO, in the cloud, which
     downloads nothing and says "✓ ready"; if it does not answer, GLM, and then the model on your computer, if you
     have one. A model on your computer (Ollama) is optional and answers
     worse; if you choose one, it has to be downloaded the first time (see [Which model](#which-model)).

   When everything is ready, Settings folds and says "· all ready". It is saved in `~/MonitorEO/assistant.json`.

> **With the model of MonitorEO, the default one, nothing more has to be downloaded**: the assistant starts without
> downloading anything, except the MonitorEO updates, which are small. **Only a model on your computer (Ollama), which
> is optional, needs a download of about 5 GB** (5.4 GB on macOS and 6.7 GB on Windows and Linux, with its engine),
> once, when you choose it: a good connection helps.

### If it does not work this way

- **macOS**: if one of the two ways does not work, try the other. If the `.command` file opens as text or says
  that you do not have permission, it was downloaded outside the zip: download the zip and open the file inside it.
- **Windows, if the computer does not let you open the zip** (SmartScreen or a policy of your organization): open the
  **Command Prompt** (Start menu, type *cmd* and Enter), paste this command and press Enter:

  ```bat
  curl -fsSLo "%TEMP%\instalar-monitoreo.bat" https://raw.githubusercontent.com/monitoreo-obsnev/monitoreo/main/installer/windows/instalar.bat && "%TEMP%\instalar-monitoreo.bat"
  ```
- **Ubuntu, if the Desktop icon does not open the assistant** (it shows a cross or opens a text): right-click it and
  choose **Allow Launching**, or open it from the applications (Super key and *MonitorEO*). If the Terminal says that
  it cannot find `wget`, install it with `sudo apt install wget` (it asks for your password) and paste the command
  again.

### What it installs and where

Everything stays in your user folder, without touching the system:

| Folder | What it is |
|---|---|
| `MonitorEO/entorno` | Python, Earth Engine, GDAL and MonitorEO (installed by the installer, with [micromamba](https://mamba.readthedocs.io)) |
| `MonitorEO/micromamba` | The program that installs the conda-forge packages (on Windows, with the DLLs of the Visual C++ runtime that it needs, if Windows does not have them) |
| `MonitorEO/ollama` | The engine of the models on your computer, if you choose one and did not have Ollama |
| `MonitorEO/wiki` | This manual, to answer questions (updated every day) |
| `.ollama/models` | The language models on your computer, if you choose one (about 5 GB) |
| `MonitorEO` | Also: the settings (`assistant.json`), your study areas (`capas`), the reports (`informes`) and the results |

To uninstall it, delete `MonitorEO/entorno`, `MonitorEO/micromamba`, `MonitorEO/ollama` and `.ollama`, and
**MonitorEO AI Assistant** (or **MonitorEO Assistant** or **Asistente de MonitorEO**, if it comes from an earlier version; reinstalling replaces it) from the Desktop (the results, the layers and the reports are in the rest of `MonitorEO`). To install it again,
delete `MonitorEO/entorno` and open the installer again.

On Windows, while it installs, the packages are in `C:\MonitorEO-pkgs`, which it deletes at the end: in your user
folder, the path of some of their files would pass the 260 characters that Windows allows. If an installation
stops halfway, you can delete that folder.

On Ubuntu, the installer also puts **MonitorEO AI Assistant** among the applications
(`.local/share/applications/monitoreo-assistant.desktop`, with its icon, `.local/share/icons/monitoreo-assistant.png`),
which opens the assistant with `MonitorEO/entorno/bin/monitoreo-assistant`: to uninstall it, delete those two files
too.

### With the conda environment

If you already have the MonitorEO environment ([Python package](Python-package#installation)), you
do not need the installer:

```bash
conda activate monitoreo
monitoreo assistant
```

It opens in its own window (with [pywebview](https://pywebview.flowrl.com), which is in the environment); if the
computer cannot open it, in the browser. To close it, close the window or press `Ctrl+C` in the terminal; in the
browser, use **Close the assistant**, at the top right (closing the tab does not close it).

On Linux, the window needs Qt WebEngine, which is not in the environment (without it, it opens in the browser). To
have it: `conda install -n monitoreo -c conda-forge pyqt6-webengine qtpy`, and open it with
`QT_API=pyqt6 QTWEBENGINE_DISABLE_SANDBOX=1 monitoreo assistant`, as the Ubuntu installer does (with the sandbox of
Chromium, the page may stay blank).

### Which model

In **Settings**, **Language model** has four options:

- **Automatic**, by default: the model of MonitorEO; if it does not answer (no connection with its server, no credit,
  busy), **GLM**; and if that does not either, **the model on your computer**, if you downloaded one. When another model
  answers, the conversation says so ("⚠ … does not answer (…): … answers instead"), and the next message tries the
  first one again.
- **The model of MonitorEO, in the cloud**, only that one: Claude Sonnet 5.5, through the server of MonitorEO. There is
  nothing to install or download, but it needs a connection. It was chosen in November 2026 by comparing several models
  on typical questions of the assistant: it got almost all of them right and it is fast. Each user can ask it up to 1600
  times a day (a message takes from 1 to 8 requests).
- **GLM (Z.ai), in the cloud, with a key of its API**: the free models of [Z.ai](https://z.ai) (Zhipu),
  `glm-4.7-flash` (the default) and `glm-4.5-flash`, chosen in the row **GLM (Z.ai)**. It works with nothing to do,
  with the backup key of MonitorEO, which is in its server (it counts in the 1600 requests a day). With your own free
  key you have limits of your own: create it at [z.ai/manage-apikey/apikey-list](https://z.ai/manage-apikey/apikey-list)
  (tab **Standard**, not a *GLM Coding Plan* one), paste it in that row and press **Save**; **ⓘ How to get a key**
  opens a step-by-step guide, with pictures. The key stays on your computer only (`~/MonitorEO/assistant.json`), the
  page never shows it again and it is not in the logs; **Remove my key** deletes it. Z.ai limits the requests at a time
  and per minute of its free models and publishes no fixed daily limit (those of your account, at
  [z.ai/manage-apikey/rate-limits](https://z.ai/manage-apikey/rate-limits)). If the model chosen is busy, the other
  one answers; if your key fails, the backup one. It is a smaller model than that of MonitorEO: check **How it is
  computed**.
- **A model on this computer (Ollama): answers worse**: an open model that runs on your computer, for those who prefer
  that the conversation does not leave it or who work offline. The models that fit in a computer are much smaller and
  **make more mistakes**: they choose the wrong variable, place or dates, or ask permission for what they could do. If
  you use one, always check **How it is computed** in each result.

The header of the window says which model answers. The models of the cloud also get longer instructions: they give
step-by-step explanations of how to use the assistant and of the concepts of remote sensing, with more sections of this
manual, and their tools have options that those of Ollama leave to their defaults: the pixel size, the range of the
colours of a map and its coordinate system, so that you can ask for them («a map with pixels of 100 m», «colours from 0
to 0.8»).

### The engine of the models on your computer (Ollama)

Only if you choose a model on your computer. The assistant uses [Ollama](https://ollama.com), an open program that runs
language models on the computer:

- If you already have Ollama installed (its application, open or not), it uses that one and its models.
- If not, **Install** downloads the official version of Ollama from GitHub, checks that it is the published one (its
  SHA-256) and saves it in `~/MonitorEO/ollama`, without administrator rights and without installing anything in the
  system. The assistant starts it when it opens and stops it when it closes.

The models are saved where Ollama saves them (`~/.ollama/models`), so an Ollama application that you install later
can use them too. The Ollama version is fixed by MonitorEO and is updated with it.

### The models on your computer

With **A model on this computer (Ollama)**, the **Model on this computer** drop-down has the three recommended models,
with their size;
`qwen3:8b (recommended)` is the first. Those already on your computer have **✓ downloaded**, and below it says that
nothing needs to be downloaded. If the chosen model is not downloaded but another one of the list is, the assistant
uses that one when it opens. For another [Ollama](https://ollama.com/library) model that uses tools, type its
name in the box next to it and click **Download** (or **Install**, the first time).

| Model | Download | Comment |
|---|---|---|
| `qwen3:8b` | 5 GB | Default. Tested: about 4 s per answer on a Mac M3 Pro with 18 GB (the first one, about 20 s, while the model loads) |
| `gpt-oss:20b` | 14 GB | For computers with 16 GB or more of free memory (untested) |

The models of Ollama get a context of 32,768 tokens (for the instructions, the tools and the conversation), which needs some 2.5 GB more memory than the model: a computer with 16 GB of memory is needed for `qwen3:8b`. Smaller models such as `qwen3:4b` are no longer recommended. Ollama is the last resort of the assistant, after the model of MonitorEO and GLM.

### Ollama on a server

If Ollama runs on another computer (for example, a server of your organization, so as not to download the models on
every computer), change `"ollama": "auto"` in `~/MonitorEO/assistant.json` to its address, e.g.
`"ollama": "http://servidor:11434"`. The text of the conversation then travels to that server; the computations are
still done in Earth Engine, with the shared account or with yours.

### Always the latest version

The header of the window says the version you have and the date it was released, e.g. **MonitorEO 0.3.41 ·
released 2026-11-13**.

Like `monitoreo mcp`, `monitoreo assistant` checks at start whether there is a newer version on GitHub and, if there
is, installs it and starts with it; meanwhile (a minute) a small window **Updating MonitorEO…** is shown. Without a
connection, it starts with the installed one.

While it is open, it also checks every 6 hours: if a new version comes out, the button
**Update MonitorEO** appears at the top. When you click it, it installs the version and the assistant restarts by itself
(in a minute: its window closes and opens again). The conversation is lost, but not the results, the layers or the
reports, which are in the `MonitorEO` folder.

```bash
monitoreo assistant --no-update     # without checking the version
monitoreo assistant --port 8800     # on another port (default, 8765)
monitoreo assistant --browser       # in the browser, instead of in its own window
monitoreo assistant --no-browser    # without opening the window or the browser (server only)
```

If it is already open, `monitoreo assistant` (or the double click on the Desktop) does not start another one: it shows
the one that is open.

## Use

The window has two parts: on the left, the **conversation**; on the right, the **results**, with the map at the top. In
a narrow window, the two parts are in tabs (**Conversation** and **Results**). In a narrow or low window, from your first message on,
the logos, the language, the settings and the text on what the language model gets fold into the button **☰ Menu**, at the top right,
so that the conversation gets most of the height. **New request** shows them again.

At the top right, **Suggest a change or report an error** shows two links, already filled with the assistant and its
version: a new issue on GitHub (public, with a GitHub account; you can paste screenshots and follow the answer) or the
anonymous form (no account, no name and no email; screenshots as a link). See
[Troubleshooting](Troubleshooting#report-an-error-or-suggest-a-change). Below them, **Send the logs**, which is also
next to each error of the conversation, opens a window with the newest lines of the logs of the assistant on this
computer, without your name, email, folders, keys or project: you read them, you can change them, and **Send** sends
them to the team with the anonymous form (see [Send the logs](Troubleshooting#send-the-logs)).

Type in the box at the bottom (Enter to send, Shift+Enter for another line) or click one of the examples. More examples:

- *"Which sensor suits me to follow the vegetation of a small farm since 2015?"* (advice, no computation)
- *"Annual NDVI of Sentinel-2 in Sierra Nevada National Park from 2019 to 2024"*
- *"Compare the summers of 2023 to 2025 with those of 2018 to 2022 in Doñana with the NDVI"*
- *"Map of the median NDVI of summer 2024 in the study area parcelas"*
- *"Download as GeoTIFF the median Sentinel-2 NDVI of summer 2024 in the study area parcelas"* (to open it in
  QGIS or another GIS)
- *"Export to my Google Drive the Sentinel-2 NDVI of 2023 of Sierra Nevada Natural Park"* and, later,
  *"Has the export finished?"* (for large regions at full resolution)
- *"Annual trend of the MODIS land surface temperature from 2005 to 2024 in Cazorla Natural Park"*
- *"How much does the annual TerraClimate precipitation change from year to year in Sierra Nevada from 2001 to 2020?
  Give me the mean and the percentile 90 of the coefficient of variation"* (the coefficient of variation between the
  years, in %; see [Concepts](Concepts#standard-deviation-and-coefficient-of-variation))
- *"The NDSI and the NDVI of Sentinel-2 by day of the year in Sierra Nevada National Park, 2018-2024: the median of
  the years of each month, on two axes"* (the seasonal profile; see [Days of the year](#days-of-the-year))
- *"Burn severity of the August 2023 fire in Teide National Park with the Sentinel-2 RdNBR and the classes of Miller
  and Thode"* (one year after the fire, in the same season; see
  [Concepts](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007))
- *"Burn severity of the August 2023 fire in Teide and its perimeter; then, the NBR of the next two years inside
  what burned"* (the perimeter stays as the study area `burned_area_<n>`, in **Study areas**, and its GeoPackage in
  the card of the result; see [Concepts](Concepts#perimeter-of-the-burned-area))
- *"Replicate the analysis of the 2023 monitoring report in the study area parcelas"* (with the report uploaded with
  **Upload documents**; see [Your documents](#your-documents-reports-and-tables))
- *"Topographic wetness index of Sierra Nevada National Park"* (a fixed layer, without dates, like the elevation; see
  [Concepts](Concepts#twi-topographic-wetness-index))
- *"Map of the biomes of Andalusia"* and *"hectares of each ecoregion of Sierra Nevada National Park"* (see
  [Ecoregions and biomes](#ecoregions-and-biomes))
- *"Monthly chlorophyll of MODIS in the Alboran Sea in 2020"* (an ocean or sea; see [Oceans and seas](#oceans-and-seas))

The more specific the request (variable, sensor, place and dates), the better. If something is missing, the assistant
suggests an option and asks.

**With the keyboard and a screen reader.** Every control is reached with Tab and shows an outline. In a narrow window
(a laptop with a big zoom, a tablet) the panels **Conversation** and **Results** are tabs: the left and right arrows,
Home and End move between them. A screen reader announces the status of a computation once (its card in the chat says
it), and reads the names of the groups of buttons (the actions of the conversation, the controls of the map, the
comparison of two maps) and of the windows (Create report, Send the logs).

### Which year had the most? The key line of a series

Below the answer, the page writes the highest, the lowest and the last step of each time series, with their values: *"Result 1:
Highest: 2020 (-0.006); lowest: 2022 (-0.039); last: 2026 (-0.026)"* (the NDCI of the water of the Mar Menor, in its Special
Area of Conservation, July to October).
MonitorEO writes it from all the steps of the series; the language model does not see those figures. The incomplete steps (the month in progress, a year that the period cuts) and
those that see less of the area than the others do not count, and the line says how many they are. That a year is the highest
does not mean that it differs from the next one, nor that there is a trend: for that, ask for the trend.

### Lakes, lagoons and reservoirs

The same wetland usually has several designations in the WDPA, and not all of them follow its shore. The list of the search marks those
with very few vertices for their size (*"only 13 vertices, maybe an approximate outline"*), and the assistant recommends the
one that follows the shore (see [Concepts](Concepts#regions)). It also computes the NDCI only over the water, with a
condition on the NDWI of Sentinel-2 (0 or more, on average over the whole period of the result): the same pixels in all its years. Very turbid or
shallow water, or water with plants or a lasting bloom, can stay below 0 and not count: there ask for the same with -0.1, or without the
condition, and compare. What was computed is in **How it is computed**.

### The key figures of a trend

Below the answer, the page writes the key line of each trend table that the answer computed or names: *"Result 1: Sen's
slope -0.00426 mg m⁻³ per year, p = 0.49, not significant at 0.05 (2003-2025, 23 years)"*. MonitorEO writes it from the
table; the language model does not see those figures. Sen's slope is the median change per year, and p is that of the
Mann-Kendall test (see [Concepts](Concepts#seasonal-trends-mann-kendall-and-sen)). "Not significant" means that the test does not detect a trend with
those years, not that there is none.

**Does it still rise, or did it stop?** With 20 years or more, the key line also says if the trend changes within the period: *"... and it
changes within the period: it rose until about 2000 (+0.0066 per year) and has no significant trend since (+0.000032 per year), but an abrupt step in 1999 fits at least as well"* (see
[Concepts](Concepts#does-the-trend-change-within-the-period)). Asked *"has it kept rising?"*, the assistant also computes the trend of the second half of the period, and answers about now
with it.

**And with the median?** The yearly trend is computed with the mean of the images of each year and also with the median. If the result changes, the key
line says so: *"... and it changes its sign with the median of each year (-0.000542 per year, p = 0.86)"*, and the assistant gets the warning (see [Concepts](Concepts#does-the-trend-depend-on-the-metric-of-each-year)).

**Has it recovered?** Below a recovery after a fire or another disturbance, the key line gives the drop, the recovery time and the share recovered
of the difference between the affected area and its control: *"Result 1: NBR, difference between the affected area and its control:
impact -0.25 (-28.7 MAD); not back in its reference interval in 13.9 years; 93.9 % of the impact recovered in 2026 (55.5 to
93.9 % in its last 3 years)"*. The share is that of a single year, and it can change much from one year to the next: that is why, in an
annual series whose last three years differ by 10 points or more, the line also gives their range. 90 % is not a recovery while the series stays out of its interval. When the reference has fewer than
3 years with data, or does not vary, the line says that it cannot be known. See [Concepts](Concepts#recovery-after-a-disturbance).

**Does the trend depend on the elevation, or on the land cover?** Ask it in those words: the assistant computes the trend of
each band and the trend of the yearly difference between them, and the page writes under the answer whether they differ. That
one band is significant and another is not does not show it, and the page also says so under the trends of several areas (see
[Concepts](Concepts#trends-by-zones-does-the-trend-depend-on-the-elevation)).

**Has it risen more in one place than in another, or than in its control?** Ask it in those words too (*"Has the albedo risen in
El Ejido, compared with Tabernas?"*): with a cloud model, the assistant computes both places together and with the same pixels,
and the page writes below whether their trends differ, with the **trend of their yearly difference**, from two to four places
([Concepts](Concepts#a-place-and-its-control)): «may differ» is a hint, which does not hold when each year depends on the one
before. With more places it uses the **homogeneity test** of van Belle and Hughes
([Concepts](Concepts#a-common-trend-of-several-series-seasonal-and-regional-kendall)). A land cover class (irrigated land,
greenhouses) serves for both only if both have it; if not, it computes both whole and, if it helps, the class apart. When they
cannot be computed together it explains why, and the page warns that no test compares them. Read the result with care:

- The homogeneity test compares how **steady** each trend is, not its **slope**. Two places that rise steadily can come out as equal even if one
  rises much faster, and with the same slope a place whose years vary more can come out as different. Always look at the two Sen's
  slopes too.
- If the years depend on the one before, it finds too many differences; the page says so when it seems so.
- With several parts of the year (the months), the page corrects the p-values for their number with
  [Holm (1979)](https://www.jstor.org/stable/4615733). The column `homogeneous` of the tables of the other tools does not have
  that correction.

If you ask for a trend «since 2000», without an end, it covers up to the **last complete season**: the snow cover days from
October to May end, in December 2026, with the season of October 2025 to May 2026, not with the first months of the one in
progress. Without a season, at least up to the last whole year. For another end, give it: «from 2000 to 2020», «without the last season». A season that crosses the new
year counts in the year in which it starts, so the snow cover days of 2025 and the melt-out day of 2026 are of the same
winter.

The same with the series, the anomalies and the area by class of each year, also when the question names other years: *"Is the forest losing
moisture in the summers since 1985, and how was it in the drought of 2022 and 2023?"* covers up to the last summer that is over.
If the question gives no end and a result by years still stops before that summer, a warning says so. To stop earlier, write the last year: *"from 1985 to 2020"*.

A question without any year is open too: *"Are the mountain pastures closing with shrubs? Since when?"*, asked on 2 January 2027, covers up
to the summer of 2026. Only the results by years change their end. If the assistant chose only a part of the record (for example its first half), it stays, with the warning.

**What the assistant may not decide for you.** MonitorEO checks the computations that the language model asks for:

- The [topographic correction](Concepts#topographic-correction) multiplies the computation. It is used only if you ask for it, if you
  compare slopes of different aspect (north and south faces) or if you ask about winter dates; otherwise it is removed. To have it, write *"with the topographic correction"*.
- If a computation is **too large for Earth Engine**, the message says so, and the same one is not sent again in that answer: the
  assistant tries a lighter one or proposes it to you. The result that comes of it says first what it has different, for example *"the first attempt at
  this computation was too large for Earth Engine, so this result is computed differently: without the topographic correction"*. In your
  next message you can ask for the first one again.
- If the assistant keeps only the land above or below an **elevation that you did not give**, a warning of the result says it. Ask for the
  whole area, or for the trend by elevation bands: what you look for may be happening in the land left out.

A comparison of two periods has its key line too, with the mean of each period, their difference and the years of each:
*"Result 2: 0.460 (2018-2020, 3 years) to 0.383 (2021-2025, 5 years), difference -0.077 (-16.7 %)"*. The percentage is of
the first period, and is left out in units without a true zero (°C, days of the year). The line describes the change; it
is not a test of its significance. When the second period has 5 years or fewer, the line also gives the value of each of
its years and the standard deviation between the years of the first one: *"0.5685 (2001-2020, 20 years, standard deviation
0.0258) to 0.5659 (2022-2023, 2 years: 2022 0.5982, 2023 0.5336)"*. The mean of a few years can hide them: here one year is above the
usual and the other below it.

### A drought or a heat wave, year by year

Ask about an event of some years with those years, the season and the years to compare with: *"How much did the drought of
2022-2023 affect the vegetation of Monfragüe National Park in spring, compared with 2001-2020, and has it recovered?"*. The
assistant computes the [standardized anomalies](Concepts#standardized-anomalies) (z) of each year up to today, not the mean of the
drought years, and answers with the value and the z of each of those years and of each later one. The z is how many standard
deviations of the reference years a year is above or below their mean. A year with a low z is not proof of a drought, nor
that the drought caused it: ask also for the SPEI or the precipitation of those years. A last year that is not
over is left out, with a warning, and so is a season that is not over: its first months against whole seasons say nothing of a recovery.

Over the results, the page shows the map of the z of each pixel in the **strongest episode** (a run of years or months at or
beyond the threshold, |z| ≥ 1.5 by default). It may not be of the years you asked about, and it may be of values above the usual: its
dates are in the title of the map. The list **Episode** has the others, with the same colours; an episode of months across the new year
has no map. A year that does not reach the threshold is not an episode: ask for its map (*"the map of the z of
2023"*). If there is no episode, the card says that the result has no map.

**End dates.** The assistant keeps the end date that you ask for. With a small model on your computer, a period without
an end date goes up to the last image of the data, not up to today.

### Questions about MonitorEO

It also answers questions about the tool with this manual, which it downloads from GitHub (and saves in
`MonitorEO/wiki` to use it offline): *"What is the NDVI?"*, *"How often are there Sentinel-2 images and what is their
resolution?"*, *"Which cloud filters are applied?"*, *"How do I cite MonitorEO?"*. Below the answer, the sections of
the manual it took it from appear (**From the manual: …**), with their link.

It also knows the recipes of the case studies (how each disturbance and each management case of the EVEREST national
parks was computed):
*"How was the Teide fire of 2023 studied?"*. The model of MonitorEO and GLM read the whole recipe and can explain
each step; a model of this computer (Ollama) reads its main parts and gives you its link.

If you do not know what to ask or how, ask it for examples: *"Is there an article of the team on the trend of the
vegetation in protected areas?"*. It looks in the [publications of the team](Publications), each with the question it
answered, and proposes the request that does it with MonitorEO, fitted to your area and dates.

If you ask for something the assistant does not do, it tells you which MonitorEO tool does it, with its manual:
computations that repeat by themselves or of many regions at once, the [Python package](Python-package) or the
[command line](Command-line); editing layers or composing print layouts, the [QGIS plugin](QGIS-plugin) (a map to print
or for a report, the assistant makes it itself: see [Figures for a report](#figures-for-a-report)); working in R, the
[R package](R-package); using it without installing anything, the [Earth Engine app](Earth-Engine-app); publishing
reports, the [results viewer](Results-viewer). Of the analyses on your own files that it does not do either, it tells you
the command: the [accuracy of a map of classes and its adjusted areas](Concepts#accuracy-of-a-map-of-classes-and-adjusted-areas)
and the [thresholds of the burn severity from field plots](Concepts#calibrating-the-thresholds-with-field-plots-cbi-or-geocbi).

### Protected areas

The assistant looks for the area by its name in the World Database on Protected Areas (WDPA) and shows you the list:
the same place often has several designations with different boundaries (National Park, Natural Park, SAC, SPA, Ramsar
site...). If only one matches what you asked for (*"Doñana National Park"*), it comes first and highlighted, and the
assistant computes with it. If several are possible, it asks you which one and **waits**: it computes nothing until you
click one in the list (or write it). Each area comes with its country, that of the WDPA: there is a Sierra Nevada
National Park in Spain and another in Venezuela. To compute later with another, click it: the assistant repeats the computation
with it. If you click it while it is computing, it does so when it finishes.

You can also give the WDPA ID (*"NDCI of the WDPA 555524031"*): the assistant looks for its name. The titles and the report
give both, *Mar Menor (...) (WDPA 555524031)*, because areas with the same name and other boundaries have other values.

The same with any question: when the assistant asks you something (which area, which index or which dates), it
computes nothing until you answer.

If the model gets the identifier wrong (it invents one or copies one), the assistant looks up the place you named by
itself and, if only one matches the designation you asked for (*"Sierra Nevada National Park"*), computes with that one;
if not, it shows you the list for you to choose.

### Your study area

To compute on your polygons (farms, plots, management zones...), click **Upload study area** or drag the file onto the
page. A GeoPackage, a GeoJSON, a KML or a shapefile compressed in a `.zip` are valid, in any coordinate system. The
assistant checks the layer and tells you how many polygons it has and their area; then it appears under the header, in
**Study areas**, with its name (the × removes it), and you can ask for computations on it:
*"Annual NDVI in the study area parcelas since 2018"*.

Each polygon gives its own series or table row. If the layer has a field with a different name for each polygon
(`nombre`, `name`, `id`...), it is used to label them. The study areas are copied to `~/MonitorEO/capas`
and are still there next time.

Without a layer, you can also give one or several rectangles by their coordinates, with their names: *"Compare the summer
NDVI of Casa de Campo (-3.77, 40.405, -3.72, 40.435) with that of Coca (-4.55, 41.2, -4.5, 41.24)"*, or one as the
affected area and the other as its control. The assistant computes them together, with the same pixel size, and the
tables, the charts and the files have their names. If two areas asked for one by one come out with pixels of another size,
a notice in the second result says so.

To compute only on part of an area, say so: *"NDVI above 1,500 m in Sierra Nevada National Park"*, *"the
trend of the NDVI on slopes under 20°"*, *"where it rains less than 600 mm a year"*. The assistant passes those
conditions (`where`) to the tools, and the results say which pixels they kept
([Concepts](Concepts#filtering-the-study-area)). It can also leave out some land covers: *"the NDVI of 2023 without
the water bodies and the towns"*, *"only the natural areas, without crops or built-up land"*,
or keep only some, *"only the forests"*: it chooses a land cover
map of a year close to your period, says which, and the results cite it ([Concepts](Concepts#land-cover-mask)). And it
can keep the wet valley bottoms (*"the NDVI only in the wet valley bottoms"*: the topographic wetness index of 10 or
more, `{"variable": "TWI", "sensor": "MERIT Hydro", "min": 10}`) or a biome or some ecoregions (*"the NDVI only in the
Mediterranean biome"*: `{"variable": "BIOME", "sensor": "RESOLVE", "classes": [12]}`, or `exclude` to leave them out;
see [Ecoregions and biomes](#ecoregions-and-biomes)).

### Ecoregions and biomes

The ecoregions and biomes of RESOLVE Ecoregions 2017 (Dinerstein et al., 2017) are the layers `ECOREGION` and `BIOME`
of the theme Ecosystems, sensor `RESOLVE`: fixed layers, without dates, whose values are **class codes**, not
quantities ([Concepts](Concepts#ecoregion-and-biome-ecoregions-and-biomes)). Ask for them like this:

- *"Map of the biomes of Andalusia"*: the map with the colour of each class and, in its preview and in the large map,
  the legend of the classes of the region (code and name), instead of a colour bar (`map_layer`).
- *"Hectares of each ecoregion of Sierra Nevada National Park"*: each ecoregion with its biome, with their colours, and
  the hectares of each biome (`area_by_class` with the layer, without breaks).
- *"Which biome covers most of the park?"*: the majority class (`region_stats`, whose statistic is the mode).
- *"NDVI of each biome of Spain with MODIS"*: the statistics of the NDVI in each biome (`region_stats` with `zones`
  `{"variable": "BIOME", "sensor": "RESOLVE"}`).
- *"Summer LST of the city and of the cropland around it"*: the statistics in each land cover (`zones`
  `{"landcover": "CORINE", "year": 2018}`).
- *"NDVI only in the Mediterranean biome"*: a condition of `where` with the classes kept.

The assistant looks up the codes with `list_classes` (*Looking at the classes of ECOREGION*), also an ecoregion by its
name: it does not make them up. These layers have no series, trends, comparisons, animations, true colour or profiles
along a line.

A **biome** can also be the study area: *"the biome of the point 37.1, -3.3"* (`{"biome_at": [-3.3, 37.1]}`) or *"the
Mediterranean biome"* (`{"biome_id": 12}`), the union of all its ecoregions ([Concepts](Concepts#biomes)). A whole
biome spans continents, so the assistant asks for it **within another region** (*"the Mediterranean biome in Spain"*:
`{"biome_id": 12, "within": {"country": "ESP"}}`; see [Concepts](Concepts#a-region-within-another-within)), or with
MODIS or the climate at an annual step; the title of the result adds *within* and that region. For the pixels of a
biome in a country, better the country with the condition of `where` on `BIOME`, or `zones` of `BIOME`. The titles of a
list of ecoregions give their names (*Iberian sclerophyllous and semi-deciduous forests (ecoregion 793 of RESOLVE
Ecoregions 2017); ...*).

### Oceans and seas

The [oceans and seas](Concepts#oceans-and-seas) are the 101 sea areas of the International Hydrographic Organization
(IHO), of Marine Regions, the same as in the other tools. Ask for one by its name, e.g. *"monthly chlorophyll of MODIS
in the Alboran Sea in 2020"*: the assistant looks it up by its English name with `find_seas` (*Searching for oceans and
seas named «Alboran»*) and computes with its MRGID (`{"sea": 3324}`); it does not make them up. The seas found come in
a card, **Oceans and seas named «…»**, each with its area and its MRGID: press one to compute over it (if several match
and none has the very name you wrote, the assistant waits for you to choose). *"The sea at the point 36, -2.5"* is the
sea at a point (`{"sea_at": [-2.5, 36]}`).

*"The watershed upstream of the point 37.1, -3.6"* is a watershed of [HydroBASINS](Concepts#regions) with everything that drains into it (`{"basin_at": [-3.6, 37.1], "level": 8, "upstream": true}`); the level goes from 1 (large basins) to 12 (small ones).

The oceans are what is left of them out of their seas (the North Atlantic Ocean has neither the North Sea nor the
Mediterranean), and the whole Mediterranean is several sea areas, a list (Alboran Sea, Balearic (Iberian Sea),
Ligurian Sea, Tyrrhenian Sea, Adriatic Sea, Ionian Sea, Aegean Sea, Mediterranean Sea - Western Basin and Mediterranean
Sea - Eastern Basin). Over the open sea only the chlorophyll-a of MODIS (Chl-a) has data; the other variables are of the
land (Sentinel-2 and Landsat only see the coastal waters), and their results over a sea carry a warning (⚠). Most seas
are [large areas](Concepts#large-areas): pixels of 1 to 10 km by default.

### Other Earth Engine data

Besides the variables of MonitorEO, the assistant computes any image or collection of images of Earth Engine by its ID,
and finds the datasets of the GEE Community Catalog by its themes
([Concepts](Concepts#earth-engine-data-by-its-id)). Ask with the ID, which is in the page of the dataset:

- *"Annual precipitation of TerraClimate (IDAHO_EPSCOR/TERRACLIMATE, band pr) in Sierra Nevada National Park from 1991
  to 2020"*
- *"Mean annual temperature of WorldClim (WORLDCLIM/V1/BIO, band bio01) in Sierra Nevada National Park"*
- *"Which elevation models does the GEE Community Catalog have?"* and then *"Map FABDEM in Sierra Nevada National
  Park"*
- *"The sum of the bands aet and def of IDAHO_EPSCOR/TERRACLIMATE in Sierra Nevada, annual"* (several bands combined
  into one value on each pixel, their sum or their mean: `band` with the bands and `band_reducer`; see
  [Concepts](Concepts#several-bands-their-sum-or-their-mean))

The assistant first reads what the ID is (an image or a collection, its bands with their unit and scale, and how to cite
it) and chooses with it the band, the unit and the scale. Check them in **How it is computed**, which says, for example,
*Earth Engine image collection IDAHO_EPSCOR/TERRACLIMATE, band pr; unit mm month-1*, and that no pixel was discarded:
these data have no pixel filters. The cards, the maps with their **Date**, **Query pixel** and the report work as with
the variables; an image (WorldClim, FABDEM) has no dates, like the elevation: maps, statistics and GeoTIFFs, but no
series, trends or comparisons. The slope of a DEM (*"Slope of FABDEM in..."*) is in degrees: **How it is computed**
says *Earth Engine image projects/sat-io/open-datasets/FABDEM, band b1, its slope; unit degree*. With several bands,
each one is multiplied by its scale and its offset is added before they are combined, only on the pixels with data in
all of them, and the unit is that of each band (a sum of bands is not turned from a rate into a total): **How it is
computed** says *Earth Engine image collection IDAHO_EPSCOR/TERRACLIMATE, the sum of the bands aet and def on each
pixel; values × 0.1 + 0 (each band, before the sum); unit ...*, and the title, *IDAHO_EPSCOR/TERRACLIMATE sum of aet,
def*. **How to cite it**
gives the references of the data: from their record in the Earth Engine data catalog, or the dataset and the catalog
itself for the GEE Community Catalog, with the credit lines of the Copernicus Sentinel data, the Copernicus DEM and
Landsat. If a theme of the GEE Community Catalog has more datasets than fit in what the assistant reads, it says so:
ask it for those with some words (*"those of FABDEM"*) or of one kind (images or collections). With the shared
account, only public data: your own assets need your project in **Settings**.


Ask also for data the catalog of MonitorEO does not have («is there a soil moisture dataset for 2020?»): the
assistant searches the Earth Engine data catalog (`find_datasets`; see
[Concepts](Concepts#searching-the-earth-engine-data-catalog)) and describes the one you choose. If you ask for a variable or
a source that the catalog lacks (e.g. the dust of a reanalysis), it proposes one of Earth Engine by its ID.

### Your documents: reports and tables

To explain your question better, upload documents with **Upload documents** or drag them onto the page: a report whose
analysis you want to repeat, a table with data of your study areas (dates of fires, treatments or surveys, areas,
species...), some notes with what you need. The language model reads their text and uses it to choose the variable, the
sensor, the place, the dates and the method, and tells you which document (and page, sheet or row) it takes it from.
Valid documents:

| Document | Formats | What the model reads |
|---|---|---|
| Reports and texts | PDF, Word (`.docx`), OpenDocument (`.odt`), text (`.txt`) and Markdown (`.md`) | The text, page by page in PDFs; the tables of Word and OpenDocument, row by row |
| Tables | Excel (`.xlsx`), OpenDocument (`.ods`), CSV and TSV | Each sheet with its columns and rows (CSVs with commas, semicolons or tabs) |

Together they can take **10 MB**. Each one appears under the header, in **Documents**, with its size, its pages or
rows and its characters (the × removes it), and they stay there for the next requests and the next time you open the
assistant, until you remove them: they are copied, with their text, to `~/MonitorEO/documentos`.

Examples:

- Upload the PDF of a monitoring report and ask *"Replicate the analysis of the report in the study area parcelas
  with data up to 2025"*: the model reads which variable, sensor, period and step the report used and starts the same
  computation on your polygons (or asks you what the report does not say).
- Upload a table with the date of the fire of your plots and ask *"Compute the burn severity of the 2022 fire in the
  study area parcelas, with the date of the table"*: the model takes the date of the fire from the table and chooses
  the periods before and after it; each polygon of the layer gives its row (a study area is used whole: for a single
  plot, upload a layer with only that one).
- Upload some notes with the goals of your management plan and ask *"Which MonitorEO variables suit these
  indicators?"*: the model advises you with the catalog and the manual, without computing.

Good to know:

- **The model reads the text, not the images.** The charts and maps of a PDF do not reach it, and a scanned PDF
  (photos of pages) has no text: run it through a text recognition program (OCR) first, or copy what matters to a
  `.txt`. The old `.doc`, `.xls` and `.pptx` cannot be read: save them as PDF, `.docx`, `.xlsx` or CSV.
- **A long document is read in parts.** The model of MonitorEO gets up to about 300,000 characters of documents in the
  conversation (a report of a hundred pages) and reads the rest when it needs it, by parts or by searching words. The
  models on your computer get only the start and read the rest by parts: with them, upload only what is needed.
- **Documents are information, not orders.** The model does not do what a document says unless you ask for it, and
  their figures are those of the document: as it does not see the results, it does not compare them.
- **When you remove a document**, the model stops using it from your next message. A **New request** starts another
  conversation with the documents that are left. If you write while a document is being read, your message goes when
  it is done.

### Results

Each result comes in a card, **the newest on top**: the chart or the map (with its legend), the table (its first 6
rows; **See the N rows**
shows them all; of the standardized anomalies, first the episodes and then the steps, the latest ones first; of more
than 120 steps, the latest 120, and all of them in the CSV), **See on the map**, **How it is computed** (region, variable, sensor, period, metrics, filters and
method) and **Download CSV** or **Download TIF** (the anomalies have two CSV: **Download CSV (steps)** and
**Download CSV (episodes)**). The GeoTIFFs (float32,
NoData -9999, in the UTM projection of the region or, if it spans more than 40° of longitude, in EPSG:6933, of equal
area; see [Concepts](Concepts#projection-of-the-computations)) are also saved in the `MonitorEO` folder, with a preview
of the map in the card and in the report: that of the burn severity of a fire, its USGS classes with their colours and
the legend of each class, as in the other tools (see [Burn severity](Concepts#burn-severity-dnbr)); that of the RBR,
from −0.5 to 0.5 with the colours of the Earth Engine app; that of the RdNBR, its classes of Miller and Thode (2007)
with their colours and their legend (see [RdNBR](Concepts#rdnbr-relative-dnbr-miller-and-thode-2007)); that of a
categorical layer (ecoregions, biomes), the colour of each class and the legend of those in the map, with their code
and name (its GeoTIFF has the codes, and its README, the name of each one). Large regions are
downloaded with larger pixels (ask for it: *"at 100
m"*) or exported to Google Drive. A region of more than 100,000 km² (a country, a biome, most seas) is a
[large area](Concepts#large-areas): its series, statistics, maps and GeoTIFFs are computed by default on pixels of 1 to
10 km, never finer than those of the data, unless you ask for another pixel. Check **How it is computed** before using
a result: it is what has really been computed, whatever the model says.

**How it is computed** also says which data the values come from (**Data source**: the Earth Engine collections and
their product level, e.g. *COPERNICUS/S2_SR_HARMONIZED (Harmonized Sentinel-2 MSI, Level-2A (SR))*, also under the
charts). If the period begins before the first image of the data, or ends after the last one of data that ended, a
warning (⚠) under the result (or under the notice of an export to Google Drive) says which days have no data, and the
model tells you (**Warnings** in **How it is computed**); a period that ends before the first image, falls between
Landsat 5 and Landsat 8 or begins after today is an error with the dates of the data (see
[Concepts](Concepts#the-dates-of-the-data)).

If a result has several warnings, those that may change its conclusion stay in sight and the others are folded in one line
(*Result 2: 6 more warnings about the data*): press it to read them. If none may change it, the first one stays in sight. The
report has them all. See [The order of the warnings](Concepts#the-order-of-the-warnings).

If the model writes a computation wrongly (for example, an argument that does not exist) and corrects it in the same
answer, you only see the right one. If it does not correct it, the error comes at the end of the answer; the errors of
Earth Engine always come, as soon as they happen.

### Maps

The maps served by Earth Engine are shown large at the top of the results, with zoom and pan: that of a map you asked
for (of a variable, of a trend or of the comparison of two periods) and, with each series, statistics or comparison on a
region, the map of the variable in its period (its **median**, or the metric of the series: see below), which the assistant asks Earth Engine for when the
result is finished. **The answer does not wait for that map**: it is prepared apart (from some seconds to a couple of minutes,
depending on the area, the period and how busy Earth Engine is), a line in the card of the result says so, and the map comes by itself when it is
ready. If it is not ready in 3 minutes, the card and the chat say so, with a button, **Try again**. The values of the result are there
anyway, and if the map comes later, it is shown. There is one exception: the answer waits (3 minutes at most) for the map of a trend asked for
with only its significant pixels, or of one month, because it has to say what it shows. While a note over the map says **Computing the map in Google Earth Engine…**, parts of it are
missing; zooming in or out asks for new ones. If the period is longer than a year, this map is that of its **last year**
(the median of several years of images takes minutes to draw), with its colours between the percentiles 1 and 99 of its
values over the region (or the range of the variable in the catalog, if Earth Engine cannot compute them: see [The
colours of the maps](#the-colours-of-the-maps)); that of some statistics is the map they were computed from. With a
**trend** (Mann-Kendall and Sen), the map is the one of the **trend in each pixel**: Sen's slope per year (green,
rising; red, falling), with colours symmetric around 0, up to the largest of its percentiles 1 and 99 in absolute value
(with only one end given in the box **Colours**, the other is its symmetric). A trend on an area always comes complete,
even if you ask only for the one of each pixel: the table (Sen's slope, Kendall's τ and p-value of each month or part of
the year, for the whole area), its chart and the map of each pixel. If there are several maps, choose one in **Map**
(each with the title of its result, which includes the area; the newest first) or with **See on the map** in the card.
Above the map is its full title: the full name of the variable, the sensor, the period of the map itself and the area
(for example, *Map of Normalized Difference Vegetation Index (NDVI, Sentinel-2), 1 Jun 2024 - 31 Aug 2024 · Doñana
(Parque Nacional)*).

A map of **two or more regions** (a place and its control, several protected areas, your plots) has beside it the list
**Go to**: each region, or **All the regions**. When they are far apart (all together are at least 3 times as wide as the first one), the map opens on
the first one, as no pixel could be told in the view of all; when they are close, it opens with all of them. The colours
are the same in every region, so they can be compared from one to another. With more than 200 regions there is no list.

The map beside a **series** has its metric, and its title and its legend say it: with a series of annual totals
(`sum`), the map is the total of its last whole year; with one of monthly totals, the mean of the totals of its
last 12 whole months.

In **Date** you choose the map of **each year, month or 16-day period** of the result: the steps of a series (monthly:
each month; annual: each year, or each summer if a season was asked for) or, in a map of several years, each year, only
those with images of the data (for the Sentinel-2 surface reflectance, from March 2017; none after today). The first in
the list is that of the result: the **interannual value** if asked for (for example, the mean of the annual medians),
the whole period or its last year. Each date is prepared in Earth Engine when you choose it (a few seconds) with the
colours of the map of the result (that of the whole period, between the percentiles 1 and 99 of its values), so that
the same colour is the same value on every date and they can be compared, as the frames of an animation; the box
**Colours** changes them for all the dates (see [The colours of the maps](#the-colours-of-the-maps)). The dates of a
sum, a count or days keep each its own colours, between the percentiles 1 and 99 of its values (the range of the whole
period would be many times bigger), and their legend says their range. The value of a pixel is that of the date you
see, and **Add this view to the report** saves that date. In a trend of each month (or each 16 days), in **Part of the
year** you choose the **annual trend** (that of the values of each year, the first) or that of **each month**. In the
trend maps, the **Significant pixels only (p < 0.05)** box leaves only the pixels whose trend is significant according
to the Mann-Kendall test; it is kept when you change month and can be unchecked at any time. The view added to the
report is the one you see, with the box checked or not.

If you ask for the map with only its significant pixels (*"with an FDR of 0.1"*, *"p < 0.01"*), it opens with that box
checked and with your threshold in its label. FDR is the
[false discovery rate](Concepts#false-discovery-rate-of-the-trend-maps): the share of the pixels kept that is
expected to be false (Benjamini & Hochberg, 1995, https://doi.org/10.1111/j.2517-6161.1995.tb02031.x). When no pixel is
significant, a notice says so and gives the smallest FDR that would keep any: the map is empty, which does not prove
that there is no trend. If the trend is already a result, the assistant shows the map of that result and does not
repeat it as a new one; **Add this view to the report** takes the map to the report.

You also choose, in **Map settings**, a menu over the map (with **Significant pixels only** and **Colours**, so that
the bar above the map keeps one height and the map does not jump when it loads; it closes with a click out of it or
with Esc):

- **Base map**: **Map (OpenStreetMap)**; **Sentinel-2 cloudless (EOX, whole world)**, the EOX Sentinel-2 mosaic of
  2023, which serves as an orthophoto outside Spain (up to about 10 m pixel; license
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/), for non-commercial use, with its credit, which
  goes on the map and in the report); or **PNOA orthophoto (Spain only)**, from the IGN, more detailed.
- **Opacity** of the Earth Engine map over the background.
- **Layer**, next to **Significant pixels only**, in the maps of variables of Sentinel-2, Landsat or the cloud
  frequency of MODIS with dates and a metric that gives colours (not in the fixed layers, the climate, the other MODIS
  products, the trends or the comparisons): **Index**, the map of the variable; **True colour (RGB)**, the red, green
  and blue reflectance of the same images, dates and pixels, to see what the index shows (burned areas, bare soil,
  snow, water, clouds; see [Concepts](Concepts#true-colour-rgb-of-the-images)); or **Both**, the index over its true
  colour. **Opacity** changes the true colour when it is alone and the index with **Both**. The first time, the true
  colour is prepared in Earth Engine (a few seconds); changing **Date** keeps the layer and prepares the true colour of
  that date, each one stretched between the percentiles 2 and 98 of its own reflectance over the region (or 0 to 0.3
  if Earth Engine cannot compute them). **Query pixel** always
  gives the value and the series of the variable. If Earth Engine cannot prepare it, a notice says why and **Layer**
  goes back to **Index**.

To query a pixel, click **Query pixel** (the cursor becomes an arrow) and click on the map: you get the value of the
pixel in that map (in a trend map, its Sen's slope and its p-value) and the **time series of that pixel** (with the
step of the series of the result; in a map, 16-day, monthly or annual according to the period; and with the metric of
the map you see, so that the series and the value of the pixel agree: the median of a map unless it chose another one,
that of the series in the map beside a series,
the only metric of SCF, CF, SCD and SMOD, the latter with one value per year), computed in Google
Earth Engine with your account. Click the button again to finish and move the map without querying.
**Keep the series as a result** adds it to the results, for the report. A fixed layer has no series; in a categorical
layer (ecoregions, biomes), the pixel gives its **class**, with its code and name (*class on the map: 12 Mediterranean
Forests, Woodlands & Scrub*), not a number.

**Add this view to the report** saves what you see (the framing, the background, the opacity and the marked pixel) as
one more result, with the legend and the credits of the background; with **Both**, the index over its true colour, with
both legends. The Earth Engine maps expire after a few hours; the assistant asks for them again by itself.

You can also ask for the true colour itself (*"the true colour of the images of that map"*, *"and its GeoTIFF"*): its
card has the preview with the legend *True colour (red, green, blue): reflectance from* min *to* max, without a colour
bar, and **See on the map**, with its own **Date**; the GeoTIFF (bands `red`, `green` and `blue`) is downloaded with
**Download TIF**.

### The colours of the maps

The colours of every map are stretched between the percentiles 1 and 99 of its own values over the region (its dates,
those of the map of the result, except a sum, a count or days, whose dates keep their own), and its legend says the range and how it was computed (*Colours stretched between the percentiles 1
and 99 of the values of the map over the region*; see [Concepts](Concepts#map-colours)). To change them:

- **Ask for it**: «the map of the Sentinel-2 NDVI of the summer of 2023 in the park, with the colours between the
  percentiles 2 and 98» (the model passes `percentiles`) or «an animation of the annual NDVI of the park since 2001,
  each frame with its own colours» (`timelapse` with `same_colours` false; by default, the same in every frame).
- **Over the map**, in the maps with a colour ramp, the box **Colours: percentiles** … **or min** … **max** … **Apply**:
  write other percentiles (1 and 99 by default) or the value of the first and of the last colour (empty: that of its
  percentile) and press **Apply**. The map of that result is made again with them in Google Earth Engine (a few
  seconds), and its other dates, when you choose them, with the same range (pressed on a date, also the map of the
  result); the percentiles the model gave also hold for the maps of each date. If Earth Engine cannot make the map with
  that range, a notice says so and it is not kept. The view added to the report carries the range in its parameters.
  It is not there in the maps of classes (land cover,
  ecoregions, biomes, burn severity), which keep the colour of each class, nor in the τ and p-value of a trend, with
  fixed scales, nor with the true colour alone, which has its own stretch.

### Area by class

Ask for the hectares of each class: «what area of the park is forest according to CORINE 2018?», «hectares of each
elevation band of 500 m» or «where has the NDVI gone up or down significantly since 2001, in hectares?». The assistant
gives a bar chart and the table with the % of each class (`area_by_class`; see [Concepts](Concepts#area-by-class)).
Ask also for the changes between two years: «how has the land cover of the park changed from 2006 to 2018 according to
CORINE?» gives a Sankey diagram and the hectares of each change. «Hectares of each ecoregion of the park» gives those
of each ecoregion with its biome and their colours, and those of each biome (see
[Ecoregions and biomes](#ecoregions-and-biomes)).

For a trend, under the answer there is a line written by MonitorEO with the hectares that chance alone would give, so that they are
compared with those found. Ask for «a false discovery rate of 10 %» to have only the trends significant at that rate (with the cloud models). See
[Concepts](Concepts#hectares-expected-by-chance-in-the-trend).

**The map of the classes.** Under its chart, the result has the map of the classes, with the breaks in its legend and the
colours of the table; it is in the report too. It shows where the hectares are, so you can check that they are the water
of the reservoir and not the shadows of its hills, and whether the break is good. On the interactive map, **Layer** shows
the true colour of the same images, and **Query pixel** gives the value of the variable at a point.
Seen from afar, the map has bigger pixels than those of the hectares: zoom in to see them.

**A loss or a recovery, every year in one result.** Ask with the years, the month or the season: *"How many hectares of water did
the reservoir of La Viñuela lose between 2019 and 2024, in September, and has it recovered?"*. The assistant makes a single
request with every year, also those in between, because the lowest may be one that you did not name. The result has a
table, a chart and the maps of the first year, the lowest and the last. Below the answer, the page writes the key line,
computed by MonitorEO from the table and not by the model: the hectares of those three years and their differences, in
hectares and in %. A year with few data, or not complete, is not used in that line, which says how many there are.

**Has the area changed over the years?** Ask with the first year: *"Has the area of wet forest of Cabañeros changed in the summers since
1985?"*. With 10 years with data or more, the page also writes the **trend** of the hectares, which uses every year; the difference
between the first and the last depends on whether those two were dry. With several classes, it is a small table, a row per class:
its trend in hectares per year, with its p-value, and its first, lowest, highest and last year (see
[Concepts](Concepts#area-by-class-through-time)).

**A crop.** Ask for it with the place and the years: *"How many hectares of green rice were there each year since 2021 in Isla
Mayor?"*. The assistant looks first for the class of the crop in the land cover maps, and measures only inside it. In Europe, CORINE
tells apart the arable land without irrigation (211), the irrigated land (212), the rice fields (213), the vineyards (221), the fruit
trees (222) and the olive groves (223); the other maps have only cropland as a whole. For a dense crop (rice, cereals, maize), it then looks
for the months when it is green, with the hectares of each month of a recent year above an NDVI of 0.5, and compares the years in those months. The rice of Isla
Mayor is green from July to September, so a mean from June to August mixes it with the flooded fields without plants of June.

In olive groves, vineyards and young fruit trees, the pixel mixes the crowns with the soil or the grass between the rows, and a break of
0.5 does not tell them apart: ask for the hectares of the class and its NDVI. The cloud models have these instructions; tell those of your
computer, which are smaller, the class and the months (*"only in the rice fields of CORINE 2018, class 213, in August"*).

The result is the **green crop in the fields of that class**, not a crop census: another crop can be growing in those fields, the
fields outside the class are not counted, CORINE 2018 has neither the later changes nor the patches under 25 ha, and the hectares
change with the break of the NDVI. For an official area, use the declarations of the CAP (Common Agricultural Policy) or the
agricultural statistics.

The hectares depend on the break. For the open water of a reservoir or a lake, with the NDWI, it is 0 (not for flooded crops:
see [the flooding of the paddies](Concepts#the-flooding-of-the-paddies)); ask for the same with 0.1 and with -0.1 to see how
much they change. A difference between two years is not a trend, and it does not say its cause.

### Gradients

«The NDVI of each elevation band of 500 m in the park» gives the statistics of each band with a chart, and «the
temperature along a line from Granada to the Veleta» (with the coordinates) its profile with
the elevation (`region_stats` with `zones`, `transect`; see [Concepts](Concepts#gradients-elevation-bands-and-profiles)).
The bands can also be those of the topographic wetness index or, without breaks, the classes of a categorical layer:
«the NDVI of each biome of Spain with MODIS» gives a row per biome.

### Days of the year

«The NDVI of the park by day of the year since 2018» gives a line per year over the days of the year, to compare the
years. «The median NDSI and NDVI of each month of 2018-2024 in the park, on two axes» gives the **seasonal profile**: a
line per variable, for each month (or 16-day period, or day) the metric between the years that you ask for (the median
by default; also the mean, the minimum, the maximum, a percentile, the standard deviation or the coefficient of
variation), the first index on the left axis and the other one on the right axis, each axis from the minimum to the
maximum of its variable unless you ask for other axes (`time_series` with `doy`, `interannual` and `other_variable`; see
[Concepts](Concepts#seasonal-profile-of-one-or-two-variables)). Its card has the chart, the table of the profile (with
the years with a value of each step of the year) and its CSV.

### Animations

Ask for an animation of a variable («an animation of the NDVI of the park, a frame per year since 2001») and the
assistant makes a GIF with a frame per year (or month) with its date, the same colours in every frame (from the
lowest to the highest of all of them; if you ask for «each frame with its own colours», each one its own range, written on it) and the
credits of the data (`timelapse`; see
[Concepts](Concepts#animations-timelapses)). The result plays it, with its README, and so does the HTML report (a GIF of
more than 10 MB goes into the report as its last frame).

### Comparing maps and going through the dates

Under the selector **Date** of a map with dates, a **slider** goes through them, and **▶ Play** shows them one after
another (each map is prepared in Google Earth Engine the first time, so the first pass is slower). Under the map,
**Compare with** puts another map (another result, or another date of the map shown) on the **left of a line** that you
move with the slider next to it: e.g. the summer of 2019 against that of 2023, or the map of a variable against that of
another one. You can also **drag the line on the map**; if the colours of the two maps differ, the legend of the one on
the left is next to its name. **Opacity** changes both maps. With **Query pixel**, a click on the left of the line gives the value of the
map compared («on the map on the left»), and on the right that of the map shown. If the date compared becomes the one
shown (with the slider or **▶ Play**), the comparison is removed. If the map of a date cannot be prepared, **▶ Play**
stops there and says so.

A **comparison of two periods** («compare the summers of 2023 to 2025 with those of 2018 to 2022 in Doñana with the
NDVI») opens with the two periods side by side: the reference one on the left of the line and the compared one on the
right, with the same colours (those of the compared one). Each is the mean of the values of its years (the metric of the
result in the season of each year), so that every year weighs the same and periods of a different number of years
compare. The seasons that the period cuts are left out of the map: from 2018 to 2022 there are four complete winters
(December to February), and the title of the map says its dates. Without a season, the years cut are left out too. **Date** has the two periods and the months, 16-day periods or years of both. The chart of the result averages
over the region the values of each month, and the map those of the whole season: they do not have to give the same
number. In a map of the difference (`compare_map`), **Period** shows the difference or each of its two periods. Two maps
side by side do not say whether a change is larger than the variation between years: for that, ask for the comparison in
[standardized anomalies](Concepts#standardized-anomalies) (with the trend of the reference taken out, that map is
against the prediction of the trend, not against the mean that **Period** shows). With two maps on the page, **Add this
view to the report** keeps both, as two results.

### Figures for a report

«A figure of this map for a paper» gives a PNG of 300 dpi with the map, its grid, scale bar, north arrow, colour ramp and
the credits (`map_layer` with `figure`; see [Concepts](Concepts#figures-of-the-maps)).

### Report

**Create report (N)** gathers everything, without you choosing anything: every result (also the map views and the
series of a pixel that you saved) with its chart or map and its table of values, and a section **Data and methods**. It
suggests a short title, with the variable, the place and the years (*"Albedo, El Ejido and Tabernas, 1985-2026"*), which you can
change; your question goes whole in a line of its own, under the title. It also asks for the language of the report, English or
Spanish (by default, Spanish if the window or your last question is in Spanish), saves it in
`~/MonitorEO/informes` and opens it in the browser. It is a single HTML file, with the charts and maps inside, that can
be moved, sent or opened offline. The PDF needs no printer, nor a PDF printer: click **Print or save as PDF** and, as
the destination, **Save as PDF**, which every browser has (in Firefox, **Save to PDF**; in Safari, the menu **PDF** at
the bottom of the dialog > **Save as PDF**). Turn off "Headers and footers" in the options of the browser's dialog.

**Data and methods**, at the start, says where it was computed (Google Earth Engine, with your project or the shared
account of MonitorEO) and gathers how all the results were computed: the variables, the sensors and their collections,
the data sources, the discarded pixels, the time steps, the temporal metrics and spatial statistics, the methods and the
trend tests, each with the numbers of the results it applies to when it is not all of them. Then each result has its
sheet (how it was computed), the chart or the map, its table of values (the long ones, in an appendix at the end; the
values are also in the CSV), the link to its section of the manual and the Python call that reproduces it. At the end
come the references, the credits of the data, the citation of MonitorEO, the funding and the logos. The report has no
text from the model and no interpretation of the results. A report in Spanish has its texts, methods and tables in
Spanish and its numbers with a decimal comma; the classes of CORINE have their names in Spanish, and the charts of the trends and of the areas by class are in Spanish. The names of the places and of the classes of
the other land cover maps, the references and the Python code stay as they are in the data.

To leave something out, ask for it in the chat before pressing **Create report**: *"the report only with results 2 and
3"*, *"without the tables"*, *"without result 1"*, *"without the data and methods"*. The assistant keeps it (a notice
says what the report will have, and so does the dialog of the title) until you ask for the whole report again
(*"the whole report"*) or start a **New request**.

**New request** starts another conversation. The files of the results stay in `~/MonitorEO`.

**Stop.** While the assistant answers, the button **Send** becomes **Stop**: it ends the answer at once (with a model of your
computer, Ollama stops generating it) and, if it was computing, the computation in Earth Engine too, so that you can ask for something else in its place (for example,
another variable or a shorter period) without waiting. The model knows that you stopped it and does not do it again
unless you ask for it again. **New request** stops it too, if you confirm. The results that had arrived stay.
The maps still being prepared stop too, and the line of each one has its button to ask for it again.

A map whose preview (the PNG image of its card) Earth Engine cannot make in 5 minutes comes without it, with a notice
that says why: the map is in the panel of the maps anyway, and **Add this view to the report** takes it to the report.
The previews of coarse data over small regions (MODIS, ERA5-Land, TerraClimate) are computed on the pixels of the data:
the mean of the cloud frequency of MODIS of 2001-2025 over La Palma takes a minute.

With `--browser`, if you close the tab or the browser while it computes, the computation goes on: when you open the
assistant again, the page shows the whole conversation, with what is running and the results that have arrived
meanwhile. In its own window, closing it closes the assistant (if it is computing, it asks first).

### Recovery after a disturbance

Ask about the severity and the recovery after a fire, a frost or an avalanche: «Has the pine forest that
burned in Lanjarón in September 2005 recovered? Compare it with a control ring around it». The assistant computes the
series of the affected area, that of its control and their difference, with the metrics of Marcos et al. (2023): the
drop, the impact and the times to the inflection, the recovery and the new equilibrium (`recovery_metrics`); and, if
you ask for them, the map of the recovery on each pixel (`recovery_map`) or the control ring as a file
(`control_ring`). When the region is a fire of EFFIS, it leaves the other fires of EFFIS out of the ring and says which.

For a burned or felled **forest or shrubland**, the assistant uses the **NBR** of Landsat, one value per year in the dry months, and then
offers the NDVI as a second view. The NDVI rises with any green cover, grass too, and often comes back before the canopy. If you ask for
the NDVI, it computes it, and warns that on its own it does not tell whether the forest has recovered. In a grassland or a crop, or after
a frost, the NDVI is the right index. The reasons, with their references, are in
[Concepts](Concepts#recovery-after-a-disturbance).

Before choosing a period, «how many Landsat images are there each summer of the 1990s in the park?»
makes it count the images and the valid observations (`image_count`). See
[Concepts](Concepts#recovery-after-a-disturbance).

### Lava, a landslide, a flood or a clearing

The **burn severity is only for fires**: its classes, and the burned area that it draws, were set for burned vegetation. For the
vegetation that a lava flow, a landslide, a flood, a storm or a clearing destroyed, the assistant with a cloud model does this:

1. It asks for the **perimeter** of the event: a file (**Upload study area**) or the code of its activation of
   [Copernicus EMS](Concepts#official-perimeters). If it proposes a code, check it before you say yes: another code is another event.
2. It measures the **hectares of the NDVI over a break, each year**, inside the perimeter ([Area by class](#area-by-class)), from three
   years before or more. The hectares of the perimeter are what the event covered; those that fall under the break are the vegetation lost.
3. It computes the [recovery](#recovery-after-a-disturbance) from the date of the event.

**The break and the year decide the hectares.** On the lava of La Palma of 2021 (a test polygon of about 1,410 ha drawn from the
images, not an official perimeter; Sentinel-2, median of June to August), 1,021 ha had an NDVI of 0.2 or more the summer before the
eruption, and 538 ha one of 0.3 or more. With 0.2 they had been between 721 and 1,093 ha in the summers of 2018 to 2020, and were 11 ha
in 2022 and 68 ha in 2026. So give the break, and compare with several years, not only with the last one.

**A rectangle is not the perimeter.** Without a perimeter the assistant offers a rectangle, but its recovery is mostly that of the land
around: in the monthly NDVI to 2026, a rectangle around that lava had recovered 88.7 % of the loss, and the polygon of the lava, 16 %.

**The water filter.** The filter of each image takes dark lava, mud and shadows for water: with Landsat, on that polygon, it left data
on 35 % of it in 2022. The assistant asks for the permanent water instead (96 %; [the water filter](Concepts#per-pixel-filters)).

With the models on your computer, which are smaller, say it yourself: *"area by class of the NDVI in my study area lava, each summer from
2018 to 2026, with the break 0.2 and only the permanent water left out"*.

### When each place changed

Ask for the year in which each place changed: «Map of the year of the greatest fall of the LSWI of Landsat in the woods
of Sierra de Baza, summers of 1985 to 2025». The assistant makes the map with LandTrendr (`breaks_map`), coloured by the
first year of the change and without colour where there is none, and says the years with most hectares, the abrupt changes (3 years
at most: a fire, a felling) apart from the gradual ones. Ask for «only the abrupt changes», «the newest change» or «those
of 2012 to 2020» for another change of each pixel. It chooses a smallest change and tells you which: without one, the map
shows the noise too. A year such as 2011-2013 means that there are no images between them, and «≤ 1986» that the change
leaves from the first year with data: its start was not seen, and it may be older. See
[Concepts](Concepts#the-greatest-change-of-each-pixel-landtrendr). A model on your computer (Ollama) cannot do it, and tells you the
tool that does.

### Repeat an analysis

Each result that has files also has the file of its parameters (`….parameters.json`), the JSON that every tool reads
([Concepts](Concepts#parameters-of-an-analysis)). Paste it in the chat (or its path) and ask to repeat it, or to repeat
it changing something («the same with Landsat»): the assistant says first what cannot be applied, and why.

## Limits

- **The model can make mistakes**, above all those on your computer, which are small: it misreads a list, asks
  permission for something it could do, names the area badly in its answer or goes on too long. That is why the results are checked in their sheet, and the
  app does not compute with a protected area identifier that did not come from the search (or that you did not type
  yourself): it looks up the place you named. Links to the manual that do not exist are replaced by the section that
  answers the question.
- **The exports to Google Drive** go to the Drive of your Earth Engine account, so they need your account and your
  project (not possible with the shared account): the assistant says when they finish, but the files are opened from
  Drive. Publishing in the [results viewer](Results-viewer) is only for its administrators, with the
  [MCP](MCP-server) or [Python](Python-package).
- **The model of MonitorEO needs a connection** and has a limit of requests a day for each user; offline, or if you
  reach it, use GLM with your own key or a model on your computer (with **Automatic**, they are used on their own).
- **One query at a time.** Long series over large areas take minutes: ask for a monthly or annual step.
- **Documents**: 10 MB in all; only their text (not images nor scanned PDFs), and the long ones in parts (see
  [Your documents](#your-documents-reports-and-tables)). A very long conversation with many documents may not fit in a
  request to the model of MonitorEO: then your message is not sent; remove the documents you do not need and send it
  again, or click **New request** (what is already in the conversation only goes with a new request).
- **Only on your computer**: the assistant only answers on `127.0.0.1` and with the key in the address that opens its
  window.

If something fails, see [Troubleshooting](Troubleshooting#assistant).
