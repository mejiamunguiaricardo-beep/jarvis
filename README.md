# Jarvis MK 2 · Nivel 1

**Código abierto bajo licencia [MIT](LICENSE).**

Asistente de voz con push-to-talk y proveedores intercambiables. El audio y el STT corren localmente; el LLM usa Ollama en `localhost`. Las grabaciones solo viven en memoria y no se guardan en disco.

## Preparación (Linux)

**Guía completa de instalación (Linux + Windows + WSL2 + VS Code): [`INSTALL.md`](INSTALL.md).**

Requiere Python 3.10 o posterior, un micrófono y [Ollama](https://ollama.com/) instalado. Instala el modelo conversacional y las dependencias:

```bash
cd ~/Descargas/jarvis
ollama pull llama3.2:3b
ollama pull qwen3:0.6b
ollama pull qwen3.5:4b
ollama pull nomic-embed-text      # memoria con embeddings
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip install -r requirements-voice.txt   # voz local Piper (opcional)
```

Si `sounddevice` no encuentra PortAudio, instala el paquete de audio de tu distribución. La **voz JARVIS de Iron Man** usa Fish Audio (`FISH_API_KEY` + `FISH_TTS_VOICE_ID`); si no hay clave o falla, Jarvis usa **Piper** (`piper-tts` + un modelo `.onnx` en `~/.local/share/jarvis/piper/voices/` o `PIPER_VOICE`) y luego **espeak-ng**. `JARVIS_TTS=local` fuerza la voz local; `JARVIS_TTS=fish` fuerza solo Fish.

## Ejecutar

```bash
python run_jarvis.py
```

Pulsa Enter, habla y pulsa Enter otra vez. Di “salir” para cerrar. En la primera interacción Faster-Whisper descarga el modelo `base`.

## Configuración opcional

| Variable | Valor inicial | Uso |
|---|---|---|
| `JARVIS_FAST_MODEL` | `qwen3:0.6b` | Modelo rápido para modo normal |
| `JARVIS_RESEARCH_MODEL` | `qwen3.5:4b` | Modelo de más capacidad para investigación |
| `JARVIS_AGENT_MODEL` | `qwen3.5:4b` | Modelo de Jarvis Agente |
| `JARVIS_EMBED_MODEL` | `nomic-embed-text` | Embeddings de memoria (si falla, usa locales) |
| `JARVIS_MEMORY_RECALL` | `3` | Recuerdos relevantes inyectados en el agente |
| `SEARXNG_URL` | `http://127.0.0.1:8080` | URL de SearXNG para búsquedas web en modo investigación |
| `OLLAMA_URL` | `http://localhost:11434` | URL del servidor Ollama |
| `JARVIS_WHISPER_MODEL` | `base` | Modelo Faster-Whisper (`tiny`, `base`, `small`, etc.) |
| `JARVIS_WHISPER_DEVICE` | `cpu` | `cpu` o `cuda` si está disponible |
| `JARVIS_WHISPER_COMPUTE` | `int8` | Tipo de cómputo |
| `JARVIS_AUDIO_DEVICE` | dispositivo predeterminado | Índice/nombre de entrada de PortAudio |
| `JARVIS_MAX_RECORD_SECONDS` | `20` | Límite de cada captura |
| `JARVIS_TTS` | `auto` | `auto` (Fish si hay clave; si no, local), `fish`, `local`, `piper`, `espeak` o `off` |
| `JARVIS_TTS_VOICE` | `es` | Voz de espeak-ng (por ejemplo `es`, `es+f3`, `es+f5`) |
| `PIPER_VOICE` | vacío | Ruta al modelo de voz Piper `.onnx` |
| `FISH_TTS_VOICE_ID` | voz JARVIS | ID de voz de Iron Man en Fish Audio |

## Estructura

- `jarvis/audio.py`: captura push-to-talk.
- `jarvis/stt.py`: reconocimiento Faster-Whisper.
- `jarvis/llm.py`: conversación Ollama y contexto de sesión acotado.
- `jarvis/tts.py`: Piper/espeak y reproducción local.
- `jarvis/voice.py`: síntesis de voz local (WAV).
- `jarvis/memory.py`: memoria con embeddings y búsqueda por similitud.
- `jarvis/agent.py`: agente seguro con tools y memoria.
- `jarvis/config.py`: configuración por entorno.
- `jarvis/app.py`: flujo, manejo de errores y tiempos por etapa.

La primera versión de voz no instala wake word ni cámara. **Jarvis Agente opcional** (`/api/agent`, `run_agent.py`) añade tools seguras + **memoria con embeddings** (semántica) sin shell ni escritura de proyecto. La voz→STT→LLM→TTS sigue siendo la base.

## Interfaz web local con Ollama

La página de Jarvis usa Ollama en `localhost` para responder y Faster-Whisper para transcribir el micrófono. La voz de salida es la **voz JARVIS de Iron Man** vía **Fish Audio** (`FISH_API_KEY`, `FISH_TTS_VOICE_ID`); si no hay clave o Fish falla, usa **Piper** o **espeak-ng** localmente y devuelve WAV. El micrófono y el modelo Ollama siguen siendo locales; Fish Audio recibe el texto para generar la voz y puede consumir créditos. La página se sirve como HTML y JavaScript, sin compilación ni instalación de Node.js.

La clave de Fish Audio se guarda como `FISH_API_KEY=...` en `.env`, dentro de la carpeta del proyecto. Nunca la pongas en el frontend ni la compartas. `JARVIS_TTS=local` evita enviar texto a Fish.

En **Mi perfil** hay un botón **Probar voz JARVIS** para escucharla sin enviar un mensaje. Las respuestas largas se leen hasta 3600 caracteres en lugar de quedarse en silencio.

Abre Jarvis con `~/Descargas/jarvis/abrir_jarvis.sh`. La página está en `http://127.0.0.1:8014`. El modo normal usa el modelo configurado en `JARVIS_FAST_MODEL` y el modo investigación usa `JARVIS_RESEARCH_MODEL`; ambos deben estar descargados en Ollama. El interruptor **Respuesta directa** hace que Jarvis conteste solo el dato exacto —por ejemplo, «12 de octubre de 1492»— sin explicaciones ni contexto; usa el modelo de investigación (4B) para mayor precisión. Las operaciones aritméticas se resuelven con una calculadora local exacta, sin pasar por el modelo. También resuelve **cálculo diferencial** con SymPy —derivadas, límites, tangentes y normales, puntos críticos e inflexión, asíntotas, implícitas, parciales, gradientes, series de Taylor/Maclaurin, integrales y ecuaciones diferenciales— y muestra los pasos. En investigación, Jarvis busca la pregunta más reciente en la instancia local de SearXNG configurada en `SEARXNG_URL` y muestra los enlaces de las fuentes. El perfil personal se guarda en `.jarvis-profile.json` y se añade al contexto de Ollama; la conversación sigue siendo temporal. El micrófono y los modelos se procesan localmente; SearXNG consulta motores de búsqueda externos. La sección de WhatsApp abre un chat oficial `wa.me` con el mensaje prellenado para que el usuario lo revise y lo envíe manualmente.

### Crear documentos Word

Activa **Crear documento** para usar el modelo de investigación, consultar SearXNG y generar un informe con portada, secciones, tabla cuando sea útil y referencias. Cuando termina, Jarvis guarda un `.docx` en `~/Descargas`; si el nombre ya existe, crea otro sin reemplazarlo. El interruptor usa búsqueda web automáticamente. Si la búsqueda no responde, Jarvis deja claro que el texto no tiene fuentes verificables.

Las respuestas usan Markdown seguro en la interfaz: se renderizan títulos, listas, tablas, código y enlaces. Cada respuesta de Jarvis permite copiar el texto o guardarlo manualmente como Word. El botón **Limpiar** elimina solo la conversación de la pestaña actual. La pantalla vacía ofrece sugerencias rápidas (resumen, explicación, investigación y documento) y cada respuesta indica el modelo y el tiempo empleado.

### Jarvis Agente y memoria

```bash
python run_agent.py "revisa el proyecto y dime qué falta"
curl -X POST http://127.0.0.1:8014/api/agent \
  -H 'Content-Type: application/json' \
  -d '{"question":"¿qué recuerdas de mi proyecto?","max_steps":6}'
```

El agente usa `JARVIS_AGENT_MODEL` (por defecto `qwen3.5:4b`) y tools seguras: `list_files`, `read_file`, `search_text`, `web_search`, `search_memory` y `write_memory`. **No tiene shell, no borra, no escribe el proyecto y bloquea secretos.** La memoria se guarda en `.jarvis-memory.json` (0600) y se recupera por **embeddings** (`nomic-embed-text` o un vectorizador local si Ollama no está disponible). Los recuerdos relevantes se añaden al contexto del agente (`JARVIS_MEMORY_RECALL`).

### Desarrollo

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
.venv/bin/pytest -q
.venv/bin/mypy
```

La configuración está en `pyproject.toml`; no convierte a Jarvis en un paquete instalable.

### Verificación de la interfaz

El servidor usa los archivos estáticos `web/index.html` y `web/main.js`. Para revisar su sintaxis, sin construir una interfaz distinta, ejecuta:

```bash
cd ~/Descargas/jarvis/web
npm run build
```

### Búsqueda web local con SearXNG (CachyOS/Arch)

Instala Podman y el proveedor Compose:

```bash
sudo pacman -S podman podman-compose
```

Genera el secreto de la instancia y levanta SearXNG:

```bash
cd ~/Descargas/jarvis/searxng
printf 'SEARXNG_SECRET=%s\n' "$(openssl rand -hex 32)" > .env
podman-compose up -d
```

Comprueba que la instancia responda en `http://127.0.0.1:8080`. Después abre Jarvis, activa **Modo investigación** y pregunta algo. El archivo `settings.yml` de esta carpeta ya habilita el formato JSON que usa Jarvis. Cuando Podman Compose y el `.env` existan, el lanzador intentará iniciar SearXNG automáticamente.

## Licencia

Jarvis MK 2 se distribuye bajo la licencia **MIT**. Puedes usar, copiar, modificar, fusionar, publicar, distribuir, sublicenciar y vender el software, siempre que conserves el aviso de copyright y la licencia. El software se entrega **sin garantía**.

Consulta [`LICENSE`](LICENSE) para el texto completo.
