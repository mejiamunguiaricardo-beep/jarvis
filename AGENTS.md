# AGENTS.md

## Qué es

- **Jarvis · Nivel 1**: asistente de voz **local-first** en Python (`~/Descargas/jarvis`, `README.md`). Español; TTS `es`; `JARVIS_LANGUAGE=es` (CLI; la web fija `es` para STT). Audio y STT locales; LLM vía Ollama en localhost; grabaciones solo en memoria, no se guardan.
- **Repositorio git propio** (`.git`, rama `main`, remote `origin` → `https://github.com/mejiamunguiaricardo-beep/jarvis`, privado; `.gitignore` excluye secretos/artefactos). No es paquete instalable; no hay `pyproject.toml`, `setup.py`, tests, lint, ni CI. **No hay suite de tests ni script de lint**; no ejecutes `pytest`. Verificación real: `python run_jarvis.py`, `python run_web.py`, `/api/health`, y para el frontend `npm run build` (ver quirks).
- `jarvis/` es el paquete Python; entrypoints en la raíz. Sin base de datos; persistencia mínima en archivos `.json`/`.docx`.

## Entrypoints

- `python run_jarvis.py` → `jarvis.app.main`. CLI push-to-talk por terminal: Enter para empezar a hablar, Enter para terminar (o límite `JARVIS_MAX_RECORD_SECONDS`=20s); "salir"/"terminar"/"adiós"/"adios" para cerrar; Ctrl+C. Audio 16 kHz mono float32 en memoria (`sounddevice`+`numpy`). STT `jarvis.stt.FasterWhisperSTT`; LLM `jarvis.llm.OllamaChat` (`/api/chat`, historial acotado a 21 msgs incl. system, no streaming); TTS `jarvis.tts.Speaker`. Config `jarvis/config.py` (dataclass `Config`, env `JARVIS_*`/`OLLAMA_*`/`PIPER_VOICE`, `os.getenv`). Flujo en `jarvis/app.py`. **CLI usa `OLLAMA_MODEL` (def `llama3.2:3b`), `ollama pull llama3.2:3b`.**
- `python run_web.py` → `jarvis.docx_export` + `FasterWhisperSTT`. **Web local `http://127.0.0.1:8014`** (`ThreadingHTTPServer`, 127.0.0.1). Servidor estático `web/`, `/`→`index.html`. `GET /api/health`, `GET /api/profile`; `POST /api/chat`, `POST /api/document`, `POST /api/profile`, `POST /api/transcribe`, `POST /api/speak`. Página `http://127.0.0.1:8014`. **Web NO usa `OLLAMA_MODEL`: `JARVIS_FAST_MODEL` (def `qwen3:0.6b`) y `JARVIS_RESEARCH_MODEL` (def `qwen3.5:4b`); ambos deben estar descargados en Ollama.**
- `abrir_jarvis.sh` (recomendado, `~/Descargas/jarvis/abrir_jarvis.sh`): `set -u`; usa `.venv/bin/python` o `python3`; intenta `ollama serve` si Ollama no responde en `127.0.0.1:11434`; inicia SearXNG con `podman-compose up -d` en `searxng/` si `podman-compose` + `searxng/.env`; lanza `run_web.py` con `nohup` + `PYTHONUNBUFFERED=1`, log `.jarvis-web.log`; espera `/api/health`; `xdg-open http://127.0.0.1:8014`. Requiere Ollama disponible. **Crea `.ollama-web.log`.**

## Setup / comandos

- Python **≥3.10**, micrófono, **Ollama**; `ollama pull llama3.2:3b` (CLI) + `qwen3:0.6b` + `qwen3.5:4b` (web). `python -m venv .venv`; `source .venv/bin/activate`; `python -m pip install -r requirements.txt`. `.venv/` ya existe; `__pycache__/` presente.
- `requirements.txt`: `numpy`, `sounddevice`, `faster-whisper`, **`av<19`** (comentario: PyAV 19 quitó `av.open`; `jarvis/stt.py` además shimea `metadata_errors` para `av>=19` por Faster-Whisper 1.2.1; no subir `av` sin revisar).
- Si `sounddevice` no encuentra PortAudio, instalar paquete de audio del sistema. TTS CLI `JARVIS_TTS`=`auto`/`piper`/`espeak`/`off`: `espeak-ng` (o `espeak`) o **Piper** (`PIPER_VOICE` ruta `.onnx`; `auto`→piper si binario `piper`+`PIPER_VOICE`); voz `JARVIS_TTS_VOICE`=`es`. Sin espeak ni piper, solo imprime. **TTS web NO es local:** `POST /api/speak` usa **Fish Audio** `https://api.fish.audio/v1/tts`.
- Faster-Whisper `JARVIS_WHISPER_MODEL`=`base`, `JARVIS_WHISPER_DEVICE`=`cpu`/`cuda`, `JARVIS_WHISPER_COMPUTE`=`int8`, `JARVIS_LANGUAGE`=`es`, `JARVIS_SAMPLE_RATE`=16000, `JARVIS_AUDIO_DEVICE`, `JARVIS_MAX_RECORD_SECONDS`=20. **Primera vez descarga el modelo `base`.** `vad_filter=True`. `OLLAMA_URL` CLI `http://localhost:11434`, web `http://127.0.0.1:11434`. `OLLAMA_URL`/`SEARXNG_URL`/`JARVIS_WHISPER_*` se leen en `run_web.py`.

## Frontend `web/` — quirks

- **La página se sirve como HTML+JS estático, sin compilación ni Node para servir.** `web/index.html` carga `<script src="/main.js?v=6" defer>`; el JS real es **`web/main.js`** (no `web/src`). `run_web.py` sirve `web/`, **no** `web/dist`.
- **Scaffolding Vite+React+TS presente pero no conectado al servido:** `web/src/main.tsx`, `web/src/style.css`, `web/vite.config.ts`, `web/tsconfig.json` (strict, `include: src`, `noEmit`, jsx react-jsx; **no se verifica TS**), `web/package.json` (`jarvis-fish-audio-ui`, `type: module`, deps `react`/`react-dom`/`vite`/`@vitejs/plugin-react`, `@fishaudio/*`, typescript 5.7; `web/node_modules`, `web/dist/`), `web/package-lock.json`.
- **`npm run build` NO construye con Vite.** `web/package.json`: `"check": "node --check main.js"`, `"build": "npm run check"`. Solo sintaxis JS de **`web/main.js`** con `node`. Requiere node/npm. No hay `tsc`, ni `vite build`, ni tests. README: `cd ~/Descargas/jarvis/web && npm run build`.
- `web/vite.config.ts` proxy `/api`→`http://127.0.0.1:8000`, pero el servidor real es **8014**; el dev server Vite no es el flujo soportado. `web/dist/` es artefacto Vite previo, ignorado y no servido.

## Configuración / secretos

- `run_web.py` `load_local_env()` lee **`.env` en la raíz del proyecto** (existe; **no leer ni imprimir contenido**). `os.environ.setdefault` (no sobrescribe env real); `strip` de comillas; **solo claves permitidas**: `FISH_API_KEY`, `SEARXNG_URL`, `OLLAMA_URL`, `OLLAMA_MODEL`, `JARVIS_FAST_MODEL`, `JARVIS_RESEARCH_MODEL`, `JARVIS_WHISPER_MODEL`, `JARVIS_WHISPER_DEVICE`, `JARVIS_WHISPER_COMPUTE`, `FISH_TTS_MODEL`. CLI `jarvis.config` usa env directamente.
- **`FISH_API_KEY=...`** obligatoria para `/api/speak` (Fish Audio; **consume créditos**; nunca en el frontend; si falta → 500; **`GET /api/health` `voice`** refleja si existe). `FISH_TTS_MODEL` def `s2.1-pro-free`. **`FISH_TTS_VOICE_ID` está hardcodeado (`ae74d1059517440aa6e5d2d50598d179`) como `reference_id`; NO se configura por env** (aunque README mencione `FISH_TTS_VOICE_ID`, el código lo fija).
- `.gitignore` excluye `.env`, `.venv/`, `web/node_modules/`, `web/dist/`, `__pycache__/`, `*.py[cod]`, `.jarvis-web.log`, `.ollama-web.log`, `.jarvis-profile.json`, `.jarvis-profile.tmp`. **No commitear ni compartir secretos.** `.jarvis-profile.json` es **personal** (perfil añadido al contexto de Ollama; `PROFILE_FIELDS`, `.jarvis-profile.tmp`, lock); **no leer** salvo pedido. `.jarvis-web.log`/`.ollama-web.log` son logs locales. La conversación es temporal (no persiste); web también puede guardar perfil.

## SearXNG (modo investigación + Crear documento)

- `SEARXNG_URL` def `http://127.0.0.1:8080`; consulta `GET {SEARXNG_URL}/search?...format=json`. `/api/health` verifica `/search?q=jarvis&format=json`. **Modo investigación** y **Crear documento** activan búsqueda web automática (modelo `JARVIS_RESEARCH_MODEL`); muestran enlaces de fuentes; si no responde → error y "no hay fuentes verificables".
- `searxng/`: `compose.yaml` (Podman Compose; imagen `docker.io/searxng/searxng:latest`; contenedor `jarvis-searxng`; `127.0.0.1:8080:8080`; `SEARXNG_LIMITER=false`; monta `./settings.yml` ro; **`SEARXNG_SECRET` requerido desde `searxng/.env`**, que ya existe; no leer). `settings.yml` `use_default_settings` + `search.formats: [html, json]` + `server.limiter: false` (habilita JSON). Setup: `podman`/`podman-compose`, `printf 'SEARXNG_SECRET=%s\n' "$(openssl rand -hex 32)" > searxng/.env`, `podman-compose up -d`. SearXNG consulta motores externos. `abrir_jarvis.sh` lo auto-inicia. `searxng/` no es la app; **`/home/ricardo/OpenJarvis` es un proyecto distinto.**

## Crear documento Word

- `POST /api/document` → `export_document()`. `content` (Markdown; no vacío; ≤200k; payload ≤512KB), `filename` (sanitizado, `.docx`, def `documento_jarvis`). `jarvis/docx_export.py` `build_docx(content)` genera `.docx` **solo con stdlib** (`zipfile`), portada, `**`→negrita, tablas, referencias; **no inventa autor/universidad/institución**. Salida **`Path.home()/"Descargas"`** (fallback `Downloads`; `mkdir`); **no sobrescribe**: `name`, `name_2`, … `.docx`; devuelve `filename`+`location`. `.docx` hardcoded; micrófono/modelo locales; **el texto se envía a SearXNG (externo) y Fish Audio para TTS si se usa voz.**

## `jarvis/` paquete

- `app.py` flujo + manejo de errores + tiempos por etapa (`STT`/`LLM`/`TTS`); `audio.py` `Microphone` (terminal; `select` stdin; `JARVIS_AUDIO_DEVICE`); `stt.py` `FasterWhisperSTT` (`av` shim `_jarvis_compat`; lazy `WhisperModel`); `llm.py` `OllamaChat` (`/api/chat`, no streaming, `timeout=180`, `URLError`/`TimeoutError`→`RuntimeError`, historial `[system, *last20]`, system "Responde en español, natural y breve"); `tts.py` `Speaker`; `config.py` `Config` (frozen; defaults); `docx_export.py` `build_docx`; `__init__.py`. `__pycache__/`.
