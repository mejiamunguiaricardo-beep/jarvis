# AGENTS.md

## Qué es

- **Jarvis MK 2 · Nivel 1 + Jarvis Agente**: asistente de voz **local-first** en Python (`~/Descargas/jarvis`, `README.md`). Español. Audio + STT locales; LLM vía **Ollama** en localhost; grabaciones en memoria (CLI) / temporales `ffmpeg` borradas (web). **Voz web = JARVIS de Iron Man vía Fish Audio** (`FISH_API_KEY`) con **respaldo local** Piper/espeak-ng (WAV, sin API key). `JARVIS_TTS=auto` prefiere Fish; `local` fuerza Piper/espeak; `off` desactiva.
- **Repositorio git propio** (`.git`, rama `main`, remote `origin` → `https://github.com/mejiamunguiaricardo-beep/jarvis`, público, **licencia MIT** en `LICENSE`). No es paquete instalable; **sí hay `pyproject.toml`** con configuración de **ruff/pytest/mypy** (herramientas de desarrollo), **tests** (`tests/`, `unittest`) y **CI** (`.github/workflows/ci.yml`).
- **Verificación**: `python -m compileall -q jarvis run_web.py run_jarvis.py run_agent.py`, `node --check web/main.js`, `python -m unittest discover -s tests -v`, `ruff check .`, `python -m pytest -q`, `mypy`, `npm run build` en `web/`, `python run_jarvis.py`, `python run_web.py`, `GET /api/health`. (CI ejecuta compileall, node, ruff y unittest.)

## Entrypoints

- `python run_jarvis.py` → `jarvis.app.main`. **CLI push-to-talk**: Enter empezar / Enter terminar (máx `JARVIS_MAX_RECORD_SECONDS`=20); "salir"/"terminar"/"adiós"/"adios"; Ctrl+C. Audio 16 kHz mono float32 en memoria (`sounddevice`+`numpy`). STT `FasterWhisperSTT`; **LLM CLI `jarvis.llm.OllamaChat`** (`/api/chat`, `no streaming`, `timeout=180`, historial 21, system "Responde en español, natural y breve"); TTS `jarvis.tts.Speaker`. `jarvis.config.Config`. **CLI `OLLAMA_MODEL` (def `llama3.2:3b`), `ollama pull llama3.2:3b`.**
- `python run_web.py` → `jarvis.stt.FasterWhisperSTT` + `jarvis.docx_export.build_docx`. **Web `http://127.0.0.1:8014`** (`ThreadingHTTPServer`, 127.0.0.1; `server_version Jarvis/1.0`). Estático `web/`, `/`→`index.html`. **`/api/*` implementado en `run_web.py`, NO `jarvis.llm`.**
  - `GET /api/health` → `{engine:"ollama", models:{normal,investigacion}, agent:{model}, services:{ollama,searxng,voice}, tts:{piper,espeak,engine,voice}}`.
  - `GET /api/profile`; `POST /api/profile` (`PROFILE_FIELDS`, atómico `.jarvis-profile.tmp`, `0600`, `.jarvis-profile.json`); **`clear:true`/`action:"clear"`/`mode:"clear"` borra todo** `profile={}` + UI **#clear-profile "Borrar todo"** (`profile-form.reset`, `confirm`); solo borra perfil, no `.env`/secretos/conversaciones.
  - `POST /api/chat`: `messages` (≤40, roles user/assistant, ≤12000; payload ≤256KB); `research`, `document_mode`; `research_mode=research or document_mode`; **`document_request`** por términos (`.docx`,word,informe,documento,reporte); modelo `JARVIS_FAST_MODEL`/`JARVIS_RESEARCH_MODEL`. **`SYSTEM_PROMPT`** ("Eres Jarvis…", español, no inventar, Markdown, SQL SQLite, no contraseñas, fuentes numeradas…) + perfil + modos. Ollama `/api/chat` `think=False`, `num_ctx=JARVIS_NUM_CTX` def `8192`, `num_predict`, `stream=false`, `keep_alive=JARVIS_OLLAMA_KEEP_ALIVE` (def `5m`), `timeout=JARVIS_OLLAMA_TIMEOUT` (segundos, def **240**, antes 120; el mensaje de timeout usa este valor, no 120 fijo). → `{answer,model,sources}`. `num_predict`: `JARVIS_NUM_PREDICT` def `1024` normal, `max(640,JARVIS_NUM_PREDICT)` investigación, `1200` `document_request`, `2200` `document_mode`. `JARVIS_NUM_CTX`. SearXNG `format=json`, `language=es`, `q`≤400, `timeout=8`, ≤4 resultados, fragmentos 1200, `[1],[2]`, datos externos no confiables; `document_mode` tolera SearXNG vacío.
  - **`POST /api/chat-stream`** (NDJSON `application/x-ndjson`, Ollama `stream=true`, normal/no research; frontend `streamChat` + `reader`, `POST /api/chat` fallback research/document; no research streaming; `/api/chat` `stream=false`). **`POST /api/agent`** (Jarvis Agente): `question`/`message`, `messages`/`history`(≤40), `model`, `max_steps`(1–12, def 6 `JARVIS_AGENT_MAX_STEPS`); **no `workspace` arbitrario desde web**; `ROOT`; Ollama `/api/chat` `tools` `think=False`, `num_ctx=8192`, `num_predict=1400`, `keep_alive=JARVIS_OLLAMA_KEEP_ALIVE` def `5m`, `timeout=JARVIS_OLLAMA_TIMEOUT`; `JARVIS_AGENT_MODEL`→`JARVIS_RESEARCH_MODEL` `qwen3.5:4b`. Tools seguras `list_files`,`read_file`,`search_text`,`web_search`(SearXNG),`search_memory`,`write_memory`; **NO shell, NO borra, NO escribe proyecto, NO lee secretos**, bloquea `.env`,`.git`,`.venv`,`node_modules`,`__pycache__`,keys,tokens,`FISH_API_KEY`,`SEARXNG_SECRET`,`password`,`.jarvis-profile`,`.jarvis-memory`,logs; `..`/absoluto; datos web no confiables; memoria `.jarvis-memory.json` `0600` atómica, no secretos; sin agentes externos. **Memoria con embeddings** (`jarvis/memory.py`): Ollama `JARVIS_EMBED_MODEL` (`nomic-embed-text`) con respaldo local de palabras+trigramas; `search_memory` y recall automático (`JARVIS_MEMORY_RECALL`, def 3) inyectado en el system prompt. CLI `python run_agent.py "..."`. → `{answer,steps,model,tool_calls,memory}`.
  - `POST /api/transcribe`: `audio` **base64 webm** (≤15MB); requiere **`ffmpeg`**; `ffmpeg -nostdin … -ac 1 -ar 16000 -f wav`, `timeout=30`; `stt_lock`; temp borrados. → `{text}`.
  - `POST /api/speak`: `text`≤4000; **voz JARVIS de Iron Man primero** (`JARVIS_TTS` = `auto`/`fish`/`jarvis`): **Fish Audio** si hay `FISH_API_KEY` (`https://api.fish.audio/v1/tts`, `FISH_TTS_VOICE_ID`, `format=mp3`, `language=es-MX`, `timeout=90`) → `audio/mpeg`; si falla y es `auto`, cae a **Piper** (`PIPER_VOICE`/`PIPER_BIN`) o **espeak-ng** → `audio/wav`. `local` fuerza voz local; `off` desactiva. (Fish consume créditos.)
  - `POST /api/document`: ver "Crear documento Word". Cabeceras seguridad en `end_headers`.
- `abrir_jarvis.sh`: `set -u`; `.venv/bin/python`/`python3`; `ollama serve`; SearXNG `podman-compose up -d`; `nohup`+`PYTHONUNBUFFERED=1`; `.jarvis-web.log`; `.ollama-web.log`; espera `/api/health`; `xdg-open http://127.0.0.1:8014`. Requiere Ollama. **Web `/api/transcribe` requiere `ffmpeg`.**

## Setup

- Python **≥3.10**, micrófono, **Ollama** (+ `ollama pull llama3.2:3b` CLI + `qwen3:0.6b` + `qwen3.5:4b` web + **`nomic-embed-text`** memoria). `.venv`+`source`; `pip install -r requirements.txt`; **voz local** `pip install -r requirements-voice.txt` (`piper-tts`); **desarrollo** `pip install -r requirements-dev.txt` (`ruff`,`pytest`,`mypy`). `.venv/`,`__pycache__/`.
- `requirements.txt`: `numpy`, `sounddevice`, `faster-whisper`, **`av<19`** (+ shim `av>=19` `metadata_errors` `_jarvis_compat`; Faster-Whisper 1.2.1). `requirements-voice.txt`: **`piper-tts>=1.9`** (opcional, voz local). `requirements-dev.txt`: **`ruff`,`pytest`,`mypy`**. PortAudio sistema; `espeak-ng`/Piper; **web `ffmpeg`**.
- **TTS web (Iron Man/local)** `JARVIS_TTS`=auto/fish/local/piper/espeak/off; `auto` usa Fish si `FISH_API_KEY`, si no Piper/espeak. `FISH_TTS_VOICE_ID` voz JARVIS. **TTS local (CLI y respaldo)** `espeak-ng`/`espeak`; Piper `PIPER_VOICE` `.onnx`, `PIPER_BIN`; voz por defecto buscada en `~/.local/share/jarvis/piper/voices/es_ES-davefx-medium.onnx`; `JARVIS_TTS_VOICE`=`es`. **Voz local = `audio/wav`; Fish = `audio/mpeg`.**
- Faster-Whisper `JARVIS_WHISPER_MODEL`=`base`, `JARVIS_WHISPER_DEVICE`, `JARVIS_WHISPER_COMPUTE`=`int8`, `vad_filter=True`, primera vez descarga. `JARVIS_SAMPLE_RATE`=16000, `JARVIS_AUDIO_DEVICE`. `OLLAMA_URL` CLI `localhost:11434`, web `127.0.0.1:11434`. Web `JARVIS_FAST_MODEL` `qwen3:0.6b`, `JARVIS_RESEARCH_MODEL` `qwen3.5:4b`, **no `OLLAMA_MODEL`**. **Agente/embeddings:** `JARVIS_AGENT_MODEL` (def `qwen3.5:4b`), `JARVIS_AGENT_MAX_STEPS` (6), `JARVIS_EMBED_MODEL` (`nomic-embed-text`), `JARVIS_EMBED` (auto/off), `JARVIS_MEMORY_MAX` (500), `JARVIS_MEMORY_RECALL` (3).

## `web/` — quirks

- Se sirve **`index.html` + `main.js`** (`/main.js?v=11`, defer) + `web/src/style.css` (`/src/style.css?v=9`), sin compilación; **no `web/dist`**; JS real `web/main.js`. 
- **UI MK 2:** estado vacío con sugerencias rápidas (`.quick-prompt`, activan investigación/documento), metadatos de modelo y tiempo por respuesta (`.message-meta`), indicador de pensamiento (`body[data-status="thinking"]`, `.message-copy:empty::after`), pulido de foco/scrollbars y ajuste móvil del escenario.
- **Scaffolding Vite/React/TS eliminado** (basura no usada): sin `web/src/main.tsx`, `web/vite.config.ts`, `web/tsconfig.json`, `web/dist`, `web/node_modules`, `web/package-lock.json`; `web/package.json` (`jarvis-web`) solo `npm run check`/`build`=`node --check main.js`, sin deps. `web/src/style.css` **sí** se usa. 
- **`npm run build` NO Vite:** `check`=`node --check main.js`, `build`=`npm run check`. No `tsc`, tests. (README `cd web && npm run build`.) 
- Vite dev no es flujo soportado; no hay `web/vite.config.ts`. 

## Config / secretos

- `load_local_env()` lee `.env` raíz; `setdefault`; `strip("\"'")`; **solo claves permitidas**: `FISH_API_KEY`,`SEARXNG_URL`,`OLLAMA_URL`,`OLLAMA_MODEL`,`JARVIS_FAST_MODEL`,`JARVIS_RESEARCH_MODEL`,`JARVIS_WHISPER_MODEL`,`JARVIS_WHISPER_DEVICE`,`JARVIS_WHISPER_COMPUTE`,`FISH_TTS_MODEL`,`FISH_TTS_VOICE_ID`,`JARVIS_LANGUAGE`,`JARVIS_OLLAMA_TIMEOUT`,`JARVIS_OLLAMA_KEEP_ALIVE`,`JARVIS_NUM_PREDICT`,`JARVIS_NUM_CTX`,`JARVIS_AGENT_MODEL`,`JARVIS_AGENT_MAX_STEPS`,`JARVIS_EMBED_MODEL`,`JARVIS_EMBED`,`JARVIS_MEMORY_MAX`,`JARVIS_MEMORY_RECALL`,`JARVIS_TTS`,`JARVIS_TTS_VOICE`,`PIPER_VOICE`,`PIPER_BIN`,`ESPEAK_BIN`. 
- `FISH_API_KEY` (no en frontend; `/api/health` `voice`; no imprimir). `FISH_TTS_MODEL` `s2.1-pro-free`. **`FISH_TTS_VOICE_ID`** def `ae74d1059517440aa6e5d2d50598d179`, **configurable por env**. `.jarvis-memory.json` **personal** (no leer/imprimir); `.jarvis-profile.json` **personal**.
- **`pyproject.toml`**: `ruff` (line-length 120, `E,F,I`, ignora `E501`), `pytest` (`tests/`, `pythonpath=.`), `mypy` (`py310`, `ignore_missing_imports`). No es paquete instalable.

## SearXNG

- `SEARXNG_URL` `http://127.0.0.1:8080`; `GET /search?...format=json`; `/api/health`. `searxng/` Podman Compose, `SEARXNG_SECRET` `searxng/.env`, `settings.yml` `[html,json]`, `limiter=false`, `SEARXNG_LIMITER=false`. `podman-compose up -d`. **SearXNG externo.** (No `jarvis-searxng`... it's `container_name`.) 

## Crear documento Word

- `POST /api/document`→`export_document`. `content`≤200k no vacío; payload≤512KB; `filename` sanitizado (`Path.name`, `[^\w.-]+`→`_`, def `documento_jarvis`, `.docx`). `build_docx` **stdlib** `zipfile`, portada sin inventar, `**`→negrita, tablas, refs. `~/Descargas`(fallback `Downloads`), no sobrescribe `_N`, `.docx`. 

## `jarvis/`, tests, CI

- `jarvis/`: `app`, `audio`, `stt`, `llm`, `tts`, `voice` (Piper/espeak → WAV), `memory` (embeddings + `MemoryStore`), `config`, `docx_export`, **`agent`**, `__init__`. `run_agent.py`.
- `tests/` `unittest`/`pytest`: `test_agent`, `test_memory`, `test_docx_export`. **`python -m unittest discover -s tests -v`** o `python -m pytest -q`.
- `.github/workflows/ci.yml`: `compileall`, `node --check`, **`ruff check`**, `unittest` (Python 3.10, Node 24); sin instalar deps de ejecución.
