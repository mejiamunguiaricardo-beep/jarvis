# 🎧 Jarvis · Nivel 1 — MK 3

<center>

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Ollama](https://img.shields.io/badge/Ollama-Local%20LLM-green.svg)](https://ollama.com)
[![Web UI](https://img.shields.io/badge/Web%20UI-%20http%3A%2F%2F127.0.0.1%3A8014-orange.svg)](http://127.0.0.1:8014)
[![Tests](https://img.shields.io/badge/tests-124%20OK-brightgreen.svg)](https://github.com/mejiamunguiaricardo-beep/jarvis)
[![Code style: ruff](https://img.shields.io/badge/code%20style-ruff-ff69b4.svg)](https://docs.astral.sh/ruff/)
[![Security: No secrets](https://img.shields.io/badge/no%20secrets-%20local--first-brightgreen.svg)](https://github.com/mejiamunguiaricardo-beep/jarvis)

</center>

**Asistente administrativo y personal *local-first* en Python** con push-to-talk, chat web, **análisis de datos CSV/Excel**, **plantillas administrativas**, **agente con herramientas**, **cálculo exacto**, **memoria local** y respuesta hablada. Todo corre en tu máquina: el audio, el reconocimiento de voz (STT) y los modelos de LLM (Ollama en localhost). La búsqueda web usa SearXNG local con respaldo cloud opcional (Tavily/Brave).

> **Repositorio:** `https://github.com/mejiamunguiaricardo-beep/jarvis` (rama `main`) · **Licencia:** MIT (`LICENSE`).

## ✨ Qué hace

| Característica | Descripción |
|---|---|
| **💬 Chat local** | Modo normal con streaming, historial acotado y Markdown seguro (títulos, listas, tablas, código, enlaces). |
| **📋 Respuesta directa** | Una sola línea con el dato exacto, sin contexto ni explicaciones. |
| **🔍 Investigación web** | Consulta SearXNG local (con respaldo automático a Tavily/Brave si configuras una clave) y responde citando fuentes numeradas `[1]`, `[2]`. |
| **📄 Crear documento** | Investiga y genera un informe Word (`.docx`) en `~/Descargas`. |
| **📊 Análisis de datos** | Sube un CSV/TSV o Excel (`.xlsx/.xlsm`): Jarvis resume filas, columnas, datos faltantes, totales, promedios y márgenes (precio − costo, multiplicado por unidades), y genera una gráfica PNG. El informe se guarda como Word o PDF; el PDF incluye la gráfica. |
| **📋 Plantillas administrativas** | Cotización, minuta de reunión, informe ejecutivo, comparativa de proveedores, análisis FODA, correo profesional y resumen de contrato. Cada plantilla trae la estructura y los campos entre corchetes para completar. |
| **🏢 Modo empresa** | Empresa, sector, puesto y moneda en el perfil; los documentos Word/PDF llevan el nombre de la empresa en la portada y el encabezado. |
| **📈 Métricas locales** | Contadores de consultas, documentos, análisis, plantillas, agente y voces, con una estimación conservadora del tiempo ahorrado. Se guardan en `.jarvis-metrics.json` (0600), sin el contenido de las consultas. |
| **📐 Documento LaTeX/PDF** | Exporta cualquier respuesta como `.tex` compilable o como **PDF directo** compilado localmente con Tectonic (botones «Guardar .tex» / «Guardar PDF»); las fórmulas `$…$` se preservan y el PDF puede incluir una gráfica generada al momento. |
| **📈 Gráficas** | Pide «grafica x^2 de -5 a 5»: genera un PNG local (matplotlib, o gnuplot con `JARVIS_PLOT_ENGINE=gnuplot`; parser seguro, sin shell) en `~/Descargas`; también `POST /api/graph` y tool `graph` del agente. |
| **🧮 Maxima (opcional)** | Backend CAS alterno vía tool `maxima` del agente (derivadas, integrales, límites, ecuaciones, Taylor…), con resultado y código TeX. |
| **➗ Cálculo exacto sin modelo** | Operaciones aritméticas (`calc.py`) y **cálculo diferencial con SymPy** (`calculus.py`) — derivadas, límites, integrales, series, EDO — resueltos localmente y en menos de un segundo. |
| **🧠 Memoria local** | Recuerdos en `.jarvis-memory.json` (0600) recuperados por similitud semántica (embeddings de Ollama o respaldo local sin dependencias). |
| **🤖 Jarvis Agente** | Agente local-first con herramientas seguras (`list_files`, `read_file`, `search_text`, `web_search`, `calculate`, `calculus`, `graph`, `maxima`, `search_memory`, `write_memory`). Sin shell, sin borrar, sin escritura en proyecto y sin leer secretos. |
| **🎤 Voz** | En la CLI usa Piper/espeak-ng local; en la web usa Fish Audio si hay `FISH_API_KEY` y cae automáticamente a voz local si no está disponible. |
| **👤 Perfil personal y de empresa** | Guardado en `.jarvis-profile.json` (0600) que se inyecta en el contexto del modelo. Incluye nombre, estudios, objetivos y, opcionalmente, empresa, sector, puesto y moneda. |
| **✋ Gestos opcionales** | El botón **GESTOS** activa la cámara oculta por defecto; con **V** o el botón ◉ aparece una vista flotante con el esqueleto de tus manos. El núcleo 3D azul gira con una pinza, hace zoom con dos y alterna audio/investigación con toques rápidos. Incluye un HUD que indica cuántas manos detecta. MediaPipe se carga desde CDN solo al activarlo. |
| **🙂 Reconocimiento facial local** | En el panel de gestos, **REGISTRAR** captura tu cara (hasta ocho muestras) y **RECONOCER** comprueba si eres tú, con una caja sobre el rostro en la vista flotante. Todo ocurre en el navegador con [face-api.js](https://github.com/vladmandic/face-api) vendorizado; el descriptor se guarda solo en `localStorage` y **OLVIDAR** lo borra. |

## ⚡ Rendimiento

- **Streaming incremental**: durante la respuesta solo se vuelve a dibujar el mensaje en curso, no toda la conversación; la lista completa se reconstruye al inicio y al final.
- **Modelos precargados**: al abrir la página se calienta el modelo rápido; al activar investigación, documento, agente o respuesta directa se calienta el modelo de investigación. Un latido cada 3 minutos mantiene caliente el modo activo mientras la pestaña está visible.
- **Micrófono listo**: Whisper se precarga en segundo plano al arrancar el servidor, así la primera vez que hablas no paga la carga del modelo. La primera descarga del modelo `base` (~145 MB) ocurre una sola vez y queda en la caché local; puedes desactivarla con `JARVIS_WHISPER_PRELOAD=off`.
- **Salud en paralelo**: `/api/health` consulta Ollama, SearXNG y Kokoro a la vez y cachea cada resultado 3 segundos; la interfaz carga sin esperar a los servicios que estén apagados.
- **Animación eficiente**: el núcleo 2D se dibuja a 30 fps y se pausa cuando la pestaña queda oculta o el sistema pide movimiento reducido; el orbe 3D se detiene al ocultar la pestaña, respeta `prefers-reduced-motion` y sustituye al canvas 2D cuando WebGL está disponible.
- **Sin fuentes externas**: la interfaz usa Space Grotesk si está instalada y las fuentes del sistema como respaldo; no hay peticiones a Google Fonts.
- **Control de la respuesta**: mientras Jarvis piensa, el botón de enviar se convierte en **detener**; conserva lo que ya se escribió y no bloquea la siguiente pregunta.
- **Lectura sin saltos**: si subes a leer mientras responde, el chat ya no te arrastra al final.
- **Lista para proyector**: en 1280×720 la conversación queda fija y el panel lateral se desplaza por dentro, sin sacar la interfaz de la pantalla.
- **Diseño refinado**: paneles con efecto cristal y degradados suaves, jerarquía tipográfica clara y burbujas de chat bien diferenciadas; se adapta a escritorio, proyector y móvil sin cambiar la funcionalidad.
- **Voz con respaldo**: si Fish Audio falla (red, saldo o cuota), la respuesta se reproduce con la voz local en vez de quedarse muda.

## 🔒 Ventajas frente a IA en la nube

- **Sin internet obligatorio**: el chat (Ollama en localhost), el reconocimiento de voz, el cálculo exacto y la memoria/perfil en disco funcionan en tu máquina, **sin suscripción ni costo por mensaje**. La interfaz ya no descarga fuentes externas: usa las del sistema. La única excepción es el modo **GESTOS**, que descarga MediaPipe desde CDN la primera vez que lo activas.
- **Privacidad**: conversación, perfil y memoria no salen del equipo; sin telemetría de terceros en modo local. El reconocimiento facial corre íntegro en el navegador con modelos locales y solo guarda un descriptor numérico en `localStorage` (nunca la imagen).
- **Respuestas ágiles**: el texto aparece en streaming y solo se redibuja el mensaje en curso; la animación se pausa con la pestaña oculta y los modelos se precargan al abrir o activar su modo.
- **Exactitud verificable**: la calculadora y SymPy resuelven *antes* de llamar al modelo — ningún resultado matemático depende de que el LLM lo adivine.
- **Matices honestos**: la voz Fish Audio (si la activas) sí usa internet y créditos — con Piper/Kokoro/espeak es local; la investigación consulta motores externos vía SearXNG local (Tavily/Brave son respaldo cloud opcional); la primera descarga de modelos requiere internet una sola vez (el PDF con Tectonic también descarga paquetes LaTeX la primera vez y luego usa su caché local).

## 🚀 Interfaces

| Interfaz | Comando | Qué obtienes |
|---|---|---|
| **Web local** (recomendada) | `bash abrir_jarvis.sh` | Servidor en `http://127.0.0.1:8014`, levanta Ollama y SearXNG si están configurados y abre el navegador |
| **Chat web manual** | `python run_web.py` | El mismo servidor, sin el lanzador |
| **CLI por voz** | `python run_jarvis.py` | Push-to-talk en la terminal: Enter para hablar, Enter para terminar, «salir» para cerrar |
| **Agente** | `python run_agent.py "tu petición"` | Ejecuta el agente local y imprime JSON con respuesta y pasos |
| **Agente (web)** | `POST /api/agent` | El mismo agente desde la interfaz |

En la web: escribe o habla (botón **VOZ**), usa las sugerencias rápidas y los interruptores del panel izquierdo. En la CLI, la primera interacción descarga el modelo `base` de Faster-Whisper.

## 🛠️ Modos de la interfaz web

| Interruptor | Qué hace |
|---|---|
| **Respuesta directa** | Responde solo con el dato exacto (una línea). Las cuentas exactas se resuelven con la calculadora local; el resto usa el modelo de investigación con temperatura baja. |
| **Investigación web** | Busca en línea (SearXNG local primero; si falla y hay clave, Tavily/Brave), añade los fragmentos al contexto y pide citas `[1]`, `[2]`. Sin ningún proveedor responde que no hay fuentes verificables. |
| **Crear documento** | Activa la investigación y redacta un informe con portada, secciones, tabla y referencias; al terminar guarda un `.docx` en `~/Descargas` (o `~/Downloads`), sin sobrescribir: si el nombre existe crea `_2`, `_3`, … |

Además, la interfaz incluye:

- **Mi perfil**: nombre, estudios, semestre, lenguajes, objetivos y preferencias de explicación; se guarda en `.jarvis-profile.json` y se inyecta en el system prompt. Incluye **empresa, sector, puesto y moneda** para el modo empresa. Botón **Probar voz JARVIS** y **Borrar todo**.
- **Análisis de datos**: sube un CSV/TSV o Excel desde el panel «Analizar archivo». El cálculo es local, muestra el resumen en el chat y añade una gráfica cuando hay columnas numéricas.
- **Plantillas administrativas**: elige una plantilla y Jarvis la coloca en el compositor con los campos entre corchetes para que completes los datos.
- **Métricas de uso**: consultas, documentos, análisis, plantillas, agente y voces, con el tiempo estimado ahorrado; incluye botón para refrescar y reiniciar los contadores.
- **WhatsApp**: prepara un mensaje con teléfono y texto y abre `wa.me` para que lo revises y envíes tú.
- **Respuestas en Markdown** con botones para copiar el texto, guardarlo como Word, exportar `.tex` o PDF. La conversación se conserva al recargar la pestaña (solo en este navegador).
- **Botón Limpiar**: borra solo la conversación de la pestaña actual.

## ⚡ Motor local exacto (sin modelo)

Además del LLM, Jarvis resuelve matemática de forma **exacta y local**, sin depender del modelo:

- **Aritmética** (`jarvis/calc.py`): detección de operaciones en lenguaje natural («cuánto es 17 × 24», «15% de 200», «raíz cuadrada de 144», «2 elevado a 10», operaciones con palabras). Sin `eval`: solo números, operadores y unas pocas funciones. Resultado en formato español.
- **Cálculo diferencial** (`jarvis/calculus.py`, con SymPy): derivadas (simples, parciales, implícitas, por definición), límites, tangentes y normales, puntos críticos e inflexión, asíntotas, simplificación/factorización/expansión, integrales, series de Taylor, evaluación, gradiente, ecuaciones y EDO. Devuelve resultado exacto y pasos didácticos; la web lo muestra como Markdown.

Ambos se ejecutan antes de llamar a Ollama:

- **Derivadas y demás cálculo (SymPy)**: corta la llamada al modelo en cualquier modo y responde como `model: "sympy"` (Markdown con pasos, o solo el resultado en respuesta directa).
- **Aritmética**: en *Respuesta directa* corta y responde como `model: "calculadora"`; en modo normal inyecta `CÁLCULO VERIFICADO: … = 408` en el prompt para que el modelo use el resultado exacto sin recalcularlo.

## 🤖 Jarvis Agente

Agente local-first pensado para leer y analizar el proyecto **sin riesgo**:

- **Herramientas permitidas**: `list_files`, `read_file`, `search_text`, `web_search` (SearXNG o Tavily/Brave), `calculate`, `calculus`, `graph`, `maxima`, `search_memory`, `write_memory`.
- **Prohibido por diseño**: shell, borrado, escritura en el proyecto, lectura de secretos (`.env`, `.jarvis-profile.json`, `.git`, `.venv`, llaves, tokens, logs) y rutas fuera del workspace.
- **Workspace**: la raíz del proyecto (o `JARVIS_AGENT_WORKSPACE`); `max_steps` limitado a 1–12 (por defecto 6); modelo `JARVIS_AGENT_MODEL` (por defecto el de investigación).
- **Memoria**: recuerda automáticamente lo relevante de `.jarvis-memory.json` y puede guardar recuerdos nuevos con `write_memory` (rechaza secretos).

Tareas de prueba guiadas: [`TAREAS.md`](TAREAS.md).

## ⚙️ Configuración

Todo se configura por variables de entorno (archivo `.env` en la raíz, copia de `.env.example`). Solo se leen las claves permitidas.

| Variable | Valor por defecto | Uso |
|---|---|---|
| `JARVIS_FAST_MODEL` | `qwen3:0.6b` | Modelo para modo normal y streaming |
| `JARVIS_RESEARCH_MODEL` | `qwen3.5:4b` | Modelo para investigación, documento y modo directo |
| `JARVIS_CREATOR` | vacío | Nombre del creador; Jarvis lo reconoce si le preguntan |
| `OLLAMA_MODEL` | `llama3.2:3b` | Modelo de la CLI por voz (`run_jarvis.py`) |
| `OLLAMA_URL` | `http://127.0.0.1:11434` | Servidor Ollama (la CLI usa `http://localhost:11434`) |
| `SEARXNG_URL` | `http://127.0.0.1:8080` | SearXNG para investigación y `web_search` |
| `JARVIS_SEARCH` | `auto` | Orden de búsqueda: `auto` (SearXNG → Tavily → Brave), un proveedor fijo, u `off` |
| `TAVILY_API_KEY` | vacío | Respaldo de búsqueda (gratis en [app.tavily.com](https://app.tavily.com)) |
| `BRAVE_API_KEY` | vacío | Respaldo de búsqueda alternativo (API de Brave Search) |
| `JARVIS_OLLAMA_TIMEOUT` | `240` | Segundos de espera de `/api/chat` |
| `JARVIS_OLLAMA_KEEP_ALIVE` | `5m` | `keep_alive` de Ollama (`0` descarga tras responder) |
| `JARVIS_NUM_PREDICT` | `1024` | Tokens máximos por respuesta normal |
| `JARVIS_NUM_CTX` | `8192` | Ventana de contexto de Ollama |
| `JARVIS_AGENT_MODEL` | modelo de investigación | Modelo del agente |
| `JARVIS_AGENT_MAX_STEPS` | `6` | Pasos del agente (1–12) |
| `JARVIS_EMBED` | `auto` | `auto`/`off`: embeddings de memoria vía Ollama o respaldo local |
| `JARVIS_EMBED_MODEL` | `nomic-embed-text` | Modelo de embeddings de Ollama |
| `JARVIS_MEMORY_MAX` | `500` | Máximo de recuerdos guardados |
| `JARVIS_MEMORY_RECALL` | `3` | Recuerdos recuperados automáticamente por consulta |
| `JARVIS_WHISPER_MODEL` | `base` | Modelo Faster-Whisper (`tiny`, `base`, `small`, …) |
| `JARVIS_WHISPER_DEVICE` / `JARVIS_WHISPER_COMPUTE` | `cpu` / `int8` | Dispositivo y cómputo de Whisper |
| `JARVIS_WHISPER_PRELOAD` | `on` | `on`/`off`: precarga Whisper al arrancar la web para que el micrófono responda a la primera |
| `JARVIS_LANGUAGE` | `es` | Idioma de STT y respuestas |
| `JARVIS_MAX_RECORD_SECONDS` | `20` | Límite de cada captura de la CLI |
| `JARVIS_SAMPLE_RATE` / `JARVIS_AUDIO_DEVICE` | `16000` / predeterminado | Muestreo y dispositivo de entrada |
| `JARVIS_TTS` | `auto` | Motor de voz: `auto`, `kokoro`, `piper`, `espeak`, `local`, `fish`, `jarvis`, `off` |
| `KOKORO_URL` / `KOKORO_VOICE` | `http://127.0.0.1:8880` / `em_alex` | Kokoro-FastAPI local (gratis); voces en español: `ef_dora`, `em_alex`, `em_santa` |
| `TECTONIC_BIN` / `GNUPLOT_BIN` / `MAXIMA_BIN` | vacío | Rutas opcionales a los binarios; si están vacías se buscan en el `PATH` y en `~/.local/bin` / `~/.local/share/jarvis-tools/bin` |
| `JARVIS_PLOT_ENGINE` | `matplotlib` | Motor de gráficas del chat/agente: `matplotlib` o `gnuplot` |
| `JARVIS_TTS_VOICE` | `es` | Voz de espeak-ng (p. ej. `es`, `es+f3`) |
| `PIPER_VOICE` / `PIPER_BIN` / `ESPEAK_BIN` | vacío | Modelo `.onnx` de Piper y rutas de los binarios |
| `FISH_API_KEY` | vacío | Voz de Fish Audio en la web (consume créditos) |
| `FISH_TTS_MODEL` / `FISH_TTS_VOICE_ID` | `s2.1-pro-free` / `ae74d1059517440aa6e5d2d50598d179` | Modelo y voz de Fish Audio |

## 📂 Estructura del proyecto

```
jarvis/
  agent.py       Jarvis Agente: tools seguras, workspace acotado, sin shell
  app.py         Bucle de la CLI por voz (Enter → STT → LLM → TTS)
  audio.py       Captura push-to-talk en memoria (16 kHz mono float32)
  calc.py        Calculadora aritmética exacta (AST seguro, sin eval)
  calculus.py    Cálculo diferencial con SymPy (derivadas, límites, EDO…)
  config.py      Configuración de la CLI por variables de entorno
  business.py    Plantillas administrativas y marca de empresa para documentos
  data_analysis.py Análisis local de CSV/TSV/Excel: perfiles, márgenes y gráfica
  metrics.py     Contadores locales y estimación de tiempo ahorrado
  docx_export.py Genera .docx desde Markdown con solo stdlib (zipfile)
  envfile.py     Carga segura del .env (lista blanca de claves permitidas)
  graphing.py    Gráficas PNG de funciones con matplotlib (parser seguro)
  latex_export.py Genera .tex desde Markdown con solo stdlib
  llm.py         Cliente Ollama para la CLI (historial acotado)
  maxima_math.py Backend opcional Maxima (subproceso batch acotado, con TeX)
  memory.py      Memoria local con embeddings y búsqueda por similitud
  prompts.py     Prompts de respuesta directa y utilidades
  search.py      Búsqueda web: SearXNG local + respaldo Tavily/Brave
  stt.py         STT Faster-Whisper (con shim de compatibilidad PyAV 19)
  tts.py         Reproducción de voz local en la CLI (sounddevice/ffplay/aplay)
  voice.py       Sintetización local Piper/espeak-ng para la web
run_web.py       Servidor web local (puerto 8014) y todas las APIs
run_jarvis.py    Entrada de la CLI por voz
run_agent.py     Entrada del agente (CLI)
web/             Interfaz: index.html + main.js + src/style.css (sin build)
ejemplos/        Datos ficticios para demostrar el análisis (ventas_demo.csv)
searxng/         Compose de SearXNG para búsqueda local
tests/           Pruebas unittest (agente, análisis, cálculo, documentos, empresa, métricas, memoria, prompts, búsqueda)
TAREAS.md        Lista de tareas para probar el agente y los modos
INSTALL.md       Guía de instalación completa
AGENTS.md        Guía técnica para agentes de programación
LICENSE          Licencia MIT
```

## 🔍 Verificación

```bash
python -m compileall -q jarvis run_web.py run_jarvis.py run_agent.py
node --check web/main.js          # o: cd web && npm run build
ruff check .                      # lint (configurado en pyproject.toml)
python -m unittest discover -s tests -v
curl -fsS http://127.0.0.1:8014/api/health
```

La CI (`.github/workflows/ci.yml`) ejecuta los tres primeros pasos y las pruebas en Ubuntu con Python 3.10 y Node 24.

## 🛡️ Privacidad y seguridad

- **Local-first**: audio, transcripción, LLM y memoria están en tu máquina. Solo salen de ella las llamadas explícitas: Fish Audio (voz web), la búsqueda en línea (SearXNG consulta motores externos; Tavily/Brave solo si agregas su clave) y las APIs nubes si configuras claves en `.env` (no hay ninguna por defecto).
- **Sin secretos en el frontend**: las claves (`FISH_API_KEY`, `TAVILY_API_KEY`, `BRAVE_API_KEY`) viven solo en `.env`, se leen con lista blanca y nunca se imprimen ni se envían al navegador.
- **Archivos privados**: `.jarvis-profile.json`, `.jarvis-memory.json`, `.jarvis-metrics.json` y logs se ignoran en git y se escriben con permisos `0600`. Las métricas solo guardan contadores, nunca el contenido de las consultas.
- **Respuestas seguras**: cabeceras CSP y `no-referrer`, validación de payloads, límites de tamaño y sanitización de nombres de archivo.
- **Agente sin shell**: no puede borrar, escribir el proyecto ni leer `.env`, `.git`, `.venv`, llaves o tokens.

## ⚠️ Limitaciones conocidas

- No hay wake word, cámara ni memoria persistente entre sesiones distintas de la CLI (la memoria de la web sí persiste en `.jarvis-memory.json`).
- La voz de la web requiere Fish Audio o un motor local instalado; si no hay ninguno, la respuesta es solo texto.
- La web solo se probó en Linux. En Windows/WSL2 la guía de `INSTALL.md` es *best-effort*.
- `npm run build` solo verifica la sintaxis (`node --check main.js`); no hay build ni empaquetado.

## 📄 Documentación relacionada

- [`INSTALL.md`](INSTALL.md) — instalación y configuración paso a paso.
- [`TAREAS.md`](TAREAS.md) — tareas para probar el agente, los modos y la seguridad.
- [`AGENTS.md`](AGENTS.md) — referencia técnica (endpoints, módulos, tests, CI).
- `LICENSE` — licencia MIT.

## 🙏 Créditos

El núcleo 3D con gestos de este Jarvis está inspirado en [ULTRON Orb UI](https://github.com/SAGAR-TAMANG/ultron-by-sagar-builds), de Sagar Tamang.

---

Hecho con 🤖 y código abierto. **Proyecto personal** — libre para fork, mejorar y compartir, pero **no commitear secretos** ni credenciales.