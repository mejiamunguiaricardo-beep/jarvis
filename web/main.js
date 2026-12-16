const messages = [];
let status = "idle";
let voiceEnabled = true;
let recorder = null;
let recordingChunks = [];
let fastModel = "qwen3:0.6b";
let researchModel = "qwen3.5:4b";
let streamFrame = 0;
let activeRequest = null;

const core = document.querySelector("#core");
const stateLabel = document.querySelector("#state");
const errorBox = document.querySelector("#error");
const talkButton = document.querySelector("#talk");
const voiceButton = document.querySelector("#voice");
const researchMode = document.querySelector("#research-mode");
const documentMode = document.querySelector("#document-mode");
const briefMode = document.querySelector("#brief-mode");
const agentMode = document.querySelector("#agent-mode");
const whatsappForm = document.querySelector("#whatsapp-form");
const profileForm = document.querySelector("#profile-form");
const profileStatus = document.querySelector("#profile-status");
const clearProfileButton = document.querySelector("#clear-profile");
const testVoiceButton = document.querySelector("#test-voice");
const composer = document.querySelector("#composer");
const draft = document.querySelector("#draft");
const sendButton = document.querySelector("#send");
const list = document.querySelector("#messages");
const conversationBody = document.querySelector(".conversation-body");
const empty = document.querySelector("#empty");
const count = document.querySelector("#message-count");
const clockLabel = document.querySelector("#clock");
const clearChatButton = document.querySelector("#clear-chat");
const memoryStatus = document.querySelector("#memory-status");
const memoryList = document.querySelector("#memory-list");
const refreshMemoryButton = document.querySelector("#refresh-memory");
const clearMemoryButton = document.querySelector("#clear-memory");
const modeChips = {
  audio: document.querySelector('[data-chip="audio"]'),
  brief: document.querySelector('[data-chip="brief"]'),
  research: document.querySelector('[data-chip="research"]'),
  document: document.querySelector('[data-chip="document"]'),
  agent: document.querySelector('[data-chip="agent"]'),
  company: document.querySelector('[data-chip="company"]'),
};
const analysisFile = document.querySelector("#analysis-file");
const analyzeButton = document.querySelector("#analyze-file");
const analysisStatus = document.querySelector("#analysis-status");
const templateSelect = document.querySelector("#template-select");
const useTemplateButton = document.querySelector("#use-template");
const metricGrid = document.querySelector("#metric-grid");
const metricsStatus = document.querySelector("#metrics-status");
const refreshMetricsButton = document.querySelector("#refresh-metrics");
const resetMetricsButton = document.querySelector("#reset-metrics");
const companyStrip = document.querySelector("#company-strip");
const companyNameLabel = document.querySelector("#company-name");
const companySectorLabel = document.querySelector("#company-sector");

const STORAGE_KEY = "jarvis-mk3-conversation-v1";
const MAX_STORED_MESSAGES = 40;
let companyName = "";
let companySector = "";
let templates = [];
const WARM_TTL_MS = 3 * 60 * 1000;
const warmedModels = new Map();

function currentWarmKind() {
  if (documentMode?.checked) return "document";
  if (agentMode?.checked) return "agent";
  if (researchMode?.checked) return "research";
  if (briefMode?.checked) return "brief";
  return "fast";
}

function warmModel(kind = "fast") {
  const key = kind === "fast" ? fastModel : kind === "stt" ? "stt" : researchModel;
  const now = Date.now();
  if (now - (warmedModels.get(key) || 0) < WARM_TTL_MS) return;
  warmedModels.set(key, now);
  void fetch("/api/warmup", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ model: kind }),
  }).then(async (response) => {
    const result = await response.json().catch(() => ({}));
    if (!response.ok || result.ok === false) warmedModels.delete(key);
  }).catch(() => warmedModels.delete(key));
}

// Mantiene caliente el modelo del modo activo mientras la pestaña está visible.
window.setInterval(() => {
  if (!document.hidden) warmModel(currentWarmKind());
}, WARM_TTL_MS);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) warmModel(currentWarmKind());
});

function syncModeChips() {
  if (modeChips.audio) modeChips.audio.classList.toggle("active", voiceEnabled);
  if (modeChips.brief) modeChips.brief.classList.toggle("active", !!briefMode?.checked);
  if (modeChips.research) modeChips.research.classList.toggle("active", !!researchMode?.checked);
  if (modeChips.document) modeChips.document.classList.toggle("active", !!documentMode?.checked);
  if (modeChips.agent) modeChips.agent.classList.toggle("active", !!agentMode?.checked);
  if (modeChips.company) modeChips.company.classList.toggle("active", Boolean(companyName));
}

function updateClock() {
  clockLabel.textContent = new Intl.DateTimeFormat("es-MX", {
    hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false,
  }).format(new Date());
}
updateClock();
setInterval(updateClock, 1000);

fetch("/api/health", { cache: "no-store" }).then((response) => response.json()).then(({ models, services }) => {
  if (models?.normal) { fastModel = models.normal; document.querySelector("#fast-model").textContent = models.normal; }
  if (models?.investigacion) { researchModel = models.investigacion; document.querySelector("#research-model").textContent = models.investigacion; }
  const ready = services?.ollama !== false;
  document.querySelector("#system-state").textContent = ready ? "LISTO" : "REVISAR";
  document.querySelector("#top-status-label").textContent = ready ? "OLLAMA" : "OLLAMA SIN CONEXIÓN";
  document.querySelector("#top-status-detail").textContent = services?.searxng ? "WEB DISPONIBLE" : "SOLO LOCAL";
  document.querySelector("#top-status-light").classList.toggle("offline", !ready);
}).catch(() => {}).finally(() => warmModel("fast"));

function animateCore() {
  const canvas = document.querySelector("#core-canvas");
  const ctx = canvas.getContext("2d");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  let size = 0;
  const sparks = Array.from({ length: 260 }, (_, i) => {
    const angle = i * 2.399963229728653;
    const radius = 0.12 + 0.34 * Math.sqrt((i + 0.5) / 260);
    return {
      angle,
      radius,
      speed: (i % 2 ? 1 : -1) * (0.025 + (i % 13) * 0.0025),
      phase: i * 0.71,
      length: 1 + (i % 4) * 0.55,
      color: i % 9 === 0 ? "102, 235, 219" : i % 5 === 0 ? "80, 163, 255" : "92, 222, 255",
    };
  });

  function resize() {
    const bounds = canvas.getBoundingClientRect();
    const ratio = Math.min(window.devicePixelRatio || 1, 2);
    size = Math.min(bounds.width, bounds.height);
    canvas.width = Math.round(bounds.width * ratio);
    canvas.height = Math.round(bounds.height * ratio);
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    paint(0);
  }

  function paint(milliseconds) {
    const bounds = canvas.getBoundingClientRect();
    const width = bounds.width;
    const height = bounds.height;
    const radiusLimit = Math.min(width, height) * 0.49;
    if (!size || !radiusLimit) return;
    const time = milliseconds * 0.001;
    const energy = core.classList.contains("active") ? 1.5 : 0.48;
    ctx.clearRect(0, 0, width, height);
    ctx.save();
    ctx.translate(width / 2, height / 2);
    ctx.globalCompositeOperation = "lighter";

    const aura = ctx.createRadialGradient(0, 0, radiusLimit * 0.06, 0, 0, radiusLimit);
    aura.addColorStop(0, "rgba(30, 183, 221, 0.17)");
    aura.addColorStop(0.34, "rgba(16, 119, 179, 0.11)");
    aura.addColorStop(0.72, "rgba(13, 93, 133, 0.045)");
    aura.addColorStop(1, "rgba(0, 0, 0, 0)");
    ctx.fillStyle = aura;
    ctx.beginPath();
    ctx.arc(0, 0, radiusLimit, 0, Math.PI * 2);
    ctx.fill();

    const rings = [
      { r: 0.47, a: 0.72, span: 0.78, color: "86, 221, 255", width: 1.15 },
      { r: 0.42, a: -1.14, span: 1.24, color: "52, 150, 220", width: 1 },
      { r: 0.36, a: 2.07, span: 0.64, color: "111, 237, 221", width: 1.3 },
      { r: 0.30, a: -0.4, span: 1.58, color: "75, 195, 239", width: 0.8 },
      { r: 0.25, a: 1.7, span: 0.45, color: "91, 224, 255", width: 1.7 },
    ];
    for (let index = 0; index < rings.length; index += 1) {
      const ring = rings[index];
      const rotation = ring.a + time * energy * (index % 2 ? -0.12 : 0.09);
      ctx.beginPath();
      ctx.arc(0, 0, radiusLimit * ring.r, rotation, rotation + ring.span);
      ctx.strokeStyle = `rgba(${ring.color}, ${0.3 + 0.25 * Math.sin(time + index)})`;
      ctx.lineWidth = ring.width;
      ctx.shadowColor = `rgba(${ring.color}, 0.8)`;
      ctx.shadowBlur = 12;
      ctx.stroke();
    }

    for (const spark of sparks) {
      const theta = spark.angle + time * spark.speed * energy;
      const radialWave = Math.sin(time * 1.3 + spark.phase) * 0.008;
      const r = radiusLimit * (spark.radius + radialWave);
      const x = Math.cos(theta) * r;
      const y = Math.sin(theta) * r * 0.92;
      const flicker = 0.2 + 0.8 * Math.max(0, Math.sin(time * 2 + spark.phase));
      ctx.beginPath();
      ctx.moveTo(x, y);
      ctx.lineTo(x - Math.sin(theta) * spark.length, y + Math.cos(theta) * spark.length);
      ctx.strokeStyle = `rgba(${spark.color}, ${flicker * 0.76})`;
      ctx.lineWidth = spark.length > 2 ? 1.1 : 0.75;
      ctx.shadowColor = `rgba(${spark.color}, 0.92)`;
      ctx.shadowBlur = spark.length > 2 ? 7 : 3;
      ctx.stroke();
    }

    for (let i = 0; i < 12; i += 1) {
      const theta = time * 0.16 * energy + i * Math.PI / 6;
      const r = radiusLimit * (0.2 + 0.018 * Math.sin(time * 0.7 + i));
      const x = Math.cos(theta) * r;
      const y = Math.sin(theta) * r;
      ctx.beginPath();
      ctx.arc(x, y, i % 3 === 0 ? 1.8 : 1, 0, Math.PI * 2);
      ctx.fillStyle = i % 4 === 0 ? "rgba(124, 255, 225, 0.9)" : "rgba(126, 230, 255, 0.82)";
      ctx.shadowColor = "#62eaff";
      ctx.shadowBlur = 9;
      ctx.fill();
    }
    ctx.restore();
  }

  const observer = new ResizeObserver(resize);
  observer.observe(canvas);
  let frameId = 0;
  let lastPaint = 0;
  let replacedByOrb = false;
  const frame = (time) => {
    frameId = 0;
    if (document.hidden) return;
    // 30 fps bastan para una animación decorativa y reducen el uso de CPU.
    if (time - lastPaint >= 33) {
      lastPaint = time;
      paint(time);
    }
    frameId = requestAnimationFrame(frame);
  };
  const start = () => {
    if (reducedMotion || replacedByOrb || frameId || document.hidden) return;
    frameId = requestAnimationFrame(frame);
  };
  const stop = () => {
    if (frameId) cancelAnimationFrame(frameId);
    frameId = 0;
  };
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stop();
    else start();
  });
  // El orbe 3D sustituye al canvas 2D: no tiene sentido seguir pintándolo.
  window.addEventListener("jarvis:orb-ready", () => {
    replacedByOrb = true;
    stop();
  });
  start();
}
try {
  animateCore();
} catch (error) {
  console.warn("No se pudo dibujar el núcleo animado; Jarvis seguirá funcionando.", error);
}

function setStatus(next) {
  status = next;
  document.body.dataset.status = next;
  core.classList.toggle("active", next !== "idle");
  core.classList.toggle("speaking", next === "speaking");
  core.classList.toggle("listening", next === "recording");
  core.classList.toggle("edm", next === "recording");
  stateLabel.textContent = ({
    idle: "LISTO",
    recording: "TE ESCUCHO",
    thinking: "PENSANDO",
    speaking: "HABLANDO",
  })[next];
  talkButton.disabled = next === "thinking" || next === "speaking";
  const talkCaption = talkButton.querySelector(".control-caption");
  talkCaption.textContent = next === "recording" ? "TERMINAR" : next === "thinking" || next === "speaking" ? "ESPERA" : "VOZ";
  talkButton.setAttribute("aria-label", next === "recording" ? "Terminar grabación" : "Hablar con Jarvis");
  draft.disabled = next === "recording" || next === "thinking" || next === "speaking";
  const thinking = next === "thinking";
  sendButton.classList.toggle("stop", thinking);
  sendButton.textContent = thinking ? "■" : "↑";
  sendButton.setAttribute("aria-label", thinking ? "Detener respuesta" : "Enviar mensaje");
  sendButton.disabled = thinking ? false : (!draft.value.trim() || draft.disabled);
}

function isNearBottom() {
  return conversationBody.scrollHeight - conversationBody.scrollTop - conversationBody.clientHeight < 96;
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

function appendInlineContent(container, text) {
  const tokenPattern = /(\*\*[^*]+\*\*|`[^`]+`|\[[^\]]+\]\(https?:\/\/[^)\s]+\))/g;
  let cursor = 0;
  for (const match of text.matchAll(tokenPattern)) {
    if (match.index > cursor) container.append(document.createTextNode(text.slice(cursor, match.index)));
    const token = match[0];
    if (token.startsWith("**")) {
      const strong = document.createElement("strong");
      strong.textContent = token.slice(2, -2);
      container.append(strong);
    } else if (token.startsWith("`")) {
      const code = document.createElement("code");
      code.textContent = token.slice(1, -1);
      container.append(code);
    } else {
      const linkMatch = token.match(/^\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)$/);
      if (linkMatch) {
        try {
          const url = new URL(linkMatch[2]);
          const link = document.createElement("a");
          link.href = url.href;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = linkMatch[1];
          container.append(link);
        } catch {
          container.append(document.createTextNode(token));
        }
      } else {
        container.append(document.createTextNode(token));
      }
    }
    cursor = match.index + token.length;
  }
  if (cursor < text.length) container.append(document.createTextNode(text.slice(cursor)));
}

function isTableDivider(cells) {
  return cells.every((cell) => /^:?-{3,}:?$/.test(cell));
}

function tableCells(line) {
  return line.trim().replace(/^\||\|$/g, "").split("|").map((cell) => cell.trim());
}

function isBlockStart(line) {
  const trimmed = line.trim();
  return /^#{1,6}\s+/.test(trimmed) || /^[-*+]\s+/.test(trimmed) || /^\d+[.)]\s+/.test(trimmed)
    || /^>\s+/.test(trimmed) || /^[-*_]{3,}$/.test(trimmed) || (trimmed.startsWith("|") && trimmed.includes("|"));
}

function renderMarkdownBlock(container, markdown) {
  const lines = markdown.replace(/\r\n/g, "\n").split("\n");
  let index = 0;
  while (index < lines.length) {
    const line = lines[index].trim();
    if (!line) {
      index += 1;
      continue;
    }
    const heading = line.match(/^(#{1,3})\s+(.+)$/);
    if (heading) {
      const title = document.createElement(`h${Math.min(heading[1].length + 2, 5)}`);
      appendInlineContent(title, heading[2]);
      container.append(title);
      index += 1;
      continue;
    }
    if (/^[-*_]{3,}$/.test(line)) {
      container.append(document.createElement("hr"));
      index += 1;
      continue;
    }
    if (line.startsWith("|") && line.includes("|")) {
      const rows = [];
      while (index < lines.length && lines[index].trim().startsWith("|")) {
        const cells = tableCells(lines[index]);
        if (!isTableDivider(cells)) rows.push(cells);
        index += 1;
      }
      if (rows.length) {
        const table = document.createElement("table");
        table.className = "markdown-table";
        const header = document.createElement("thead");
        const headerRow = document.createElement("tr");
        for (const cell of rows[0]) {
          const headerCell = document.createElement("th");
          appendInlineContent(headerCell, cell);
          headerRow.append(headerCell);
        }
        header.append(headerRow);
        table.append(header);
        if (rows.length > 1) {
          const body = document.createElement("tbody");
          for (const row of rows.slice(1)) {
            const tableRow = document.createElement("tr");
            for (const cell of row) {
              const tableCell = document.createElement("td");
              appendInlineContent(tableCell, cell);
              tableRow.append(tableCell);
            }
            body.append(tableRow);
          }
          table.append(body);
        }
        container.append(table);
      }
      continue;
    }
    const listMatch = line.match(/^([-*+]|\d+[.)])\s+(.+)$/);
    if (listMatch) {
      const ordered = /^\d/.test(listMatch[1]);
      const list = document.createElement(ordered ? "ol" : "ul");
      list.className = "markdown-list";
      while (index < lines.length) {
        const item = lines[index].trim().match(ordered ? /^\d+[.)]\s+(.+)$/ : /^[-*+]\s+(.+)$/);
        if (!item) break;
        const listItem = document.createElement("li");
        appendInlineContent(listItem, item[1]);
        list.append(listItem);
        index += 1;
      }
      container.append(list);
      continue;
    }
    const quote = line.match(/^>\s+(.+)$/);
    if (quote) {
      const blockquote = document.createElement("blockquote");
      appendInlineContent(blockquote, quote[1]);
      container.append(blockquote);
      index += 1;
      continue;
    }
    const paragraphLines = [line];
    index += 1;
    while (index < lines.length && lines[index].trim() && !isBlockStart(lines[index])) {
      paragraphLines.push(lines[index].trim());
      index += 1;
    }
    const paragraph = document.createElement("p");
    appendInlineContent(paragraph, paragraphLines.join(" "));
    container.append(paragraph);
  }
}

function renderMessageContent(container, content) {
  const codeFence = /```([a-zA-Z0-9_+-]*)\s*\n([\s\S]*?)```/g;
  let cursor = 0;
  for (const match of content.matchAll(codeFence)) {
    const before = content.slice(cursor, match.index);
    if (before) renderMarkdownBlock(container, before);
    const pre = document.createElement("pre");
    const code = document.createElement("code");
    code.textContent = match[2].replace(/\n$/, "");
    if (match[1]) code.className = `language-${match[1]}`;
    pre.append(code);
    container.append(pre);
    cursor = match.index + match[0].length;
  }
  const after = content.slice(cursor);
  if (after) renderMarkdownBlock(container, after);
}

function makeSpeechText(content) {
  return content
    .replace(/```[a-zA-Z0-9_+-]*\s*\n[\s\S]*?```/g, " El código está escrito en la pantalla. ")
    .replace(/`([^`]+)`/g, "$1")
    .replace(/^\s{0,3}#{1,6}\s+/gm, "")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/^\s*(?:[-*+]\s+|\d+[.)]\s+)/gm, "")
    .replace(/\n{3,}/g, "\n\n")
    .trim();
}

function persistableMessage(message) {
  if (!message || typeof message.content !== "string" || !message.content) return null;
  const clean = {
    role: message.role === "user" ? "user" : "assistant",
    content: message.content.slice(0, 20_000),
    sources: Array.isArray(message.sources) ? message.sources.slice(0, 8) : [],
  };
  if (typeof message.filename === "string" && message.filename) clean.filename = message.filename;
  if (typeof message.model === "string" && message.model) clean.model = message.model;
  if (typeof message.elapsed === "number" && Number.isFinite(message.elapsed)) clean.elapsed = message.elapsed;
  if (typeof message.modeLabel === "string" && message.modeLabel) clean.modeLabel = message.modeLabel;
  if (typeof message.chart === "string"
      && message.chart.startsWith("data:image/png;base64,")
      && message.chart.length <= 500_000) {
    clean.chart = message.chart;
  }
  if (Array.isArray(message.agentSteps) && message.agentSteps.length) {
    clean.agentSteps = message.agentSteps.slice(0, 10).map((step) => ({
      name: step?.name,
      arguments: step?.arguments,
      result: typeof step?.result === "string" ? step.result.slice(0, 600) : step?.result,
    }));
  }
  return clean;
}

function saveConversation() {
  try {
    const payload = {
      version: 1,
      savedAt: Date.now(),
      messages: messages.map(persistableMessage).filter(Boolean).slice(-MAX_STORED_MESSAGES),
    };
    let serialized = JSON.stringify(payload);
    while (serialized.length > 900_000 && payload.messages.length > 1) {
      payload.messages.shift();
      serialized = JSON.stringify(payload);
    }
    localStorage.setItem(STORAGE_KEY, serialized);
  } catch {
    // localStorage puede estar desactivado o lleno; la conversación sigue en memoria.
  }
}

let saveTimer = null;
function scheduleConversationSave() {
  window.clearTimeout(saveTimer);
  saveTimer = window.setTimeout(saveConversation, 500);
}
window.addEventListener("beforeunload", saveConversation);

function restoreConversation() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return;
    const data = JSON.parse(raw);
    if (!data || !Array.isArray(data.messages)) return;
    for (const item of data.messages.slice(-MAX_STORED_MESSAGES)) {
      if (!item || !["user", "assistant"].includes(item.role) || typeof item.content !== "string" || !item.content) continue;
      messages.push({
        role: item.role,
        content: item.content,
        sources: Array.isArray(item.sources)
          ? item.sources.filter((source) => source && typeof source.url === "string").slice(0, 8)
          : [],
        filename: typeof item.filename === "string" ? item.filename : suggestedDocxName("", item.content),
        model: typeof item.model === "string" ? item.model : "",
        elapsed: typeof item.elapsed === "number" ? item.elapsed : 0,
        modeLabel: typeof item.modeLabel === "string" ? item.modeLabel : "",
        chart: typeof item.chart === "string" && item.chart.startsWith("data:image/png;base64,") ? item.chart : null,
        agentSteps: Array.isArray(item.agentSteps) ? item.agentSteps : [],
      });
    }
    if (messages.length) renderMessages({ forceScroll: true });
  } catch {
    // Si el historial guardado está dañado, se ignora.
  }
}

function renderMessages({ forceScroll = false } = {}) {
  const wasNearBottom = isNearBottom();
  const previousScroll = conversationBody.scrollTop;
  if (streamFrame) {
    window.cancelAnimationFrame(streamFrame);
    streamFrame = 0;
  }
  list.replaceChildren();
  for (const message of messages) {
    const row = document.createElement("li");
    row.className = message.role;
    const who = document.createElement("b");
    who.textContent = message.role === "assistant" ? "J" : "T";
    who.setAttribute("aria-label", message.role === "assistant" ? "Jarvis" : "Tú");
    const text = document.createElement("div");
    text.className = "message-copy";
    renderMessageContent(text, message.content);
    if (message.chart) {
      const figure = document.createElement("figure");
      figure.className = "analysis-figure";
      const image = document.createElement("img");
      image.src = message.chart;
      image.alt = "Gráfica del análisis de datos";
      image.loading = "lazy";
      figure.append(image);
      text.append(figure);
    }
    row.append(who, text);
    if (message.agentSteps?.length) {
      const details = document.createElement("details");
      details.className = "agent-steps";
      const summary = document.createElement("summary");
      summary.textContent = `Pasos del agente (${message.agentSteps.length})`;
      details.append(summary);
      const stepList = document.createElement("ol");
      for (const step of message.agentSteps) {
        const item = document.createElement("li");
        const name = typeof step?.name === "string" ? step.name : "tool";
        const args = step?.arguments ? JSON.stringify(step.arguments) : "{}";
        const result = typeof step?.result === "string" ? step.result : JSON.stringify(step?.result ?? "");
        item.textContent = `${name}(${args}) → ${result.slice(0, 280)}`;
        stepList.append(item);
      }
      details.append(stepList);
      text.append(details);
    }
    if (message.sources?.length) {
      const sourceBox = document.createElement("div");
      sourceBox.className = "sources";
      for (const [index, source] of message.sources.entries()) {
        try {
          const url = new URL(source.url);
          if (!['http:', 'https:'].includes(url.protocol)) continue;
          const link = document.createElement("a");
          link.href = url.href;
          link.target = "_blank";
          link.rel = "noopener noreferrer";
          link.textContent = `[${index + 1}] ${source.title || url.hostname}`;
          sourceBox.append(link);
        } catch {}
      }
      if (sourceBox.childElementCount) row.append(sourceBox);
    }
    if (message.role === "assistant") {
      const actions = document.createElement("div");
      actions.className = "message-actions";
      const exportButton = document.createElement("button");
      exportButton.className = "download-docx";
      exportButton.type = "button";
      exportButton.textContent = message.saving ? "Guardando Word…" : message.savedFile ? "Guardado en Descargas" : "Guardar como Word";
      exportButton.disabled = Boolean(message.saving || message.savedFile);
      exportButton.title = message.savedFile?.location || "";
      exportButton.addEventListener("click", () => void downloadAsWord(message, exportButton));
      const texButton = document.createElement("button");
      texButton.className = "download-docx download-tex";
      texButton.type = "button";
      texButton.textContent = message.savingTex ? "Guardando .tex…" : message.savedTexFile ? "Guardado .tex" : "Guardar .tex";
      texButton.disabled = Boolean(message.savingTex || message.savedTexFile);
      texButton.title = message.savedTexFile?.location || "";
      texButton.addEventListener("click", () => void downloadAsTex(message, texButton));
      const pdfButton = document.createElement("button");
      pdfButton.className = "download-docx download-pdf";
      pdfButton.type = "button";
      pdfButton.textContent = message.savingPdf ? "Guardando PDF…" : message.savedPdfFile ? "Guardado PDF" : "Guardar PDF";
      pdfButton.disabled = Boolean(message.savingPdf || message.savedPdfFile);
      pdfButton.title = message.savedPdfFile?.location || "";
      pdfButton.addEventListener("click", () => void downloadAsPdf(message, pdfButton));
      const copyButton = document.createElement("button");
      copyButton.className = "copy-message";
      copyButton.type = "button";
      copyButton.textContent = "Copiar";
      copyButton.addEventListener("click", () => void copyMessage(message, copyButton));
      actions.append(exportButton, texButton, pdfButton, copyButton);
      if (message.elapsed) {
        const meta = document.createElement("span");
        meta.className = "message-meta";
        const mode = message.modeLabel ? ` · ${message.modeLabel}` : "";
        meta.textContent = `${message.model || fastModel} · ${formatElapsed(message.elapsed)}${mode}`;
        actions.append(meta);
      }
      row.append(actions);
    }
    list.append(row);
  }
  const hasMessages = messages.length > 0;
  list.hidden = !hasMessages;
  empty.hidden = hasMessages;
  count.textContent = hasMessages ? `${messages.length} ${messages.length === 1 ? "mensaje" : "mensajes"}` : "Aún vacía";
  if (forceScroll || wasNearBottom) {
    conversationBody.scrollTop = conversationBody.scrollHeight;
  } else {
    conversationBody.scrollTop = previousScroll;
  }
  scheduleConversationSave();
}

function renderStreamingMessage(message) {
  if (streamFrame) return;
  streamFrame = window.requestAnimationFrame(() => {
    streamFrame = 0;
    const row = list.lastElementChild;
    const copy = row?.querySelector(".message-copy");
    if (!copy) {
      renderMessages();
      return;
    }
    const wasNearBottom = isNearBottom();
    copy.replaceChildren();
    renderMessageContent(copy, message.content);
    if (wasNearBottom) conversationBody.scrollTop = conversationBody.scrollHeight;
  });
}

async function postJson(path, body, signal) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Ocurrió un error.");
  return result;
}

async function copyMessage(message, button) {
  try {
    await navigator.clipboard.writeText(message.content);
    button.textContent = "Copiado";
    window.setTimeout(() => { button.textContent = "Copiar"; }, 1500);
  } catch {
    showError("No pude copiar la respuesta. Selecciónala y cópiala manualmente.");
  }
}

function formatElapsed(seconds) {
  return `${new Intl.NumberFormat("es-MX", { maximumFractionDigits: 1 }).format(seconds)} s`;
}

function suggestedDocxName(prompt, answer = "") {
  const match = prompt.match(/[\p{L}\p{N}_-]+\.docx/iu);
  if (match) return match[0];
  const title = answer.split("\n").map((line) => line.match(/^\s*#{1,6}\s+(.+)$/)?.[1]?.replaceAll("**", "").trim())
    .find((line) => line && !["portada", "contenido", "índice"].includes(line.toLowerCase())) || "documento_jarvis";
  const slug = title.normalize("NFD").replace(/[\u0300-\u036f]/g, "")
    .toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 64);
  return `${slug || "documento_jarvis"}.docx`;
}

async function downloadAsWord(message, button = null) {
  if (button) {
    button.disabled = true;
    button.textContent = "Guardando Word…";
  } else {
    message.saving = true;
    renderMessages();
  }
  try {
    const response = await fetch("/api/document", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: message.content, filename: message.filename }),
    });
    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || "No pude crear el documento Word.");
    }
    const result = await response.json();
    message.saving = false;
    message.savedFile = result;
    if (button) {
      button.textContent = "Guardado en Descargas";
      button.title = result.location;
    } else {
      renderMessages();
    }
  } catch (error) {
    showError(error instanceof Error ? error.message : "No pude crear el documento Word.");
    message.saving = false;
    if (button) {
      button.textContent = "Guardar como Word";
      button.disabled = false;
    } else {
      renderMessages();
    }
  }
}

async function downloadAsTex(message, button = null) {
  if (button) {
    button.disabled = true;
    button.textContent = "Guardando .tex…";
  } else {
    message.savingTex = true;
    renderMessages();
  }
  try {
    const filename = (message.filename || "").replace(/\.docx$/i, ".tex");
    const response = await fetch("/api/latex", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: message.content, filename }),
    });
    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || "No pude crear el documento LaTeX.");
    }
    const result = await response.json();
    message.savingTex = false;
    message.savedTexFile = result;
    if (button) {
      button.textContent = "Guardado .tex";
      button.title = result.location;
    } else {
      renderMessages();
    }
  } catch (error) {
    showError(error instanceof Error ? error.message : "No pude crear el documento LaTeX.");
    message.savingTex = false;
    if (button) {
      button.textContent = "Guardar .tex";
      button.disabled = false;
    } else {
      renderMessages();
    }
  }
}

async function downloadAsPdf(message, button = null) {
  if (button) {
    button.disabled = true;
    button.textContent = "Guardando PDF…";
  } else {
    message.savingPdf = true;
    renderMessages();
  }
  try {
    const filename = (message.filename || "").replace(/\.(docx|tex)$/i, ".pdf");
    const response = await fetch("/api/pdf", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ content: message.content, filename, image: message.chart || undefined }),
    });
    if (!response.ok) {
      const result = await response.json();
      throw new Error(result.error || "No pude crear el PDF.");
    }
    const result = await response.json();
    message.savingPdf = false;
    message.savedPdfFile = result;
    if (button) {
      button.textContent = "Guardado PDF";
      button.title = result.location;
    } else {
      renderMessages();
    }
  } catch (error) {
    showError(error instanceof Error ? error.message : "No pude crear el PDF.");
    message.savingPdf = false;
    if (button) {
      button.textContent = "Guardar PDF";
      button.disabled = false;
    } else {
      renderMessages();
    }
  }
}

async function playVoice(text) {
  const response = await fetch("/api/speak", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    const result = await response.json();
    throw new Error(result.error || "No pude generar la voz.");
  }
  const audioUrl = URL.createObjectURL(await response.blob());
  const audio = new Audio(audioUrl);
  try {
    await audio.play();
    await new Promise((resolve, reject) => {
      audio.onended = resolve;
      audio.onerror = () => reject(new Error("No pude reproducir el audio."));
    });
  } finally {
    URL.revokeObjectURL(audioUrl);
  }
}

async function streamChat(path, body, onDelta, signal) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
  if (!response.ok) {
    let message = "Ocurrió un error.";
    try { const err = await response.json(); message = err.error || message; } catch {}
    throw new Error(message);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let answer = "";
  while (true) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let nl;
    while ((nl = buffer.indexOf("\n")) >= 0) {
      const line = buffer.slice(0, nl).trim();
      buffer = buffer.slice(nl + 1);
      if (!line) continue;
      let chunk;
      try { chunk = JSON.parse(line); } catch { continue; }
      if (chunk.content) { answer += chunk.content; onDelta(answer); }
      if (chunk.done) return { answer, model: chunk.model || null };
    }
  }
  return { answer, model: null };
}

async function send(rawText) {
  const text = rawText.trim();
  if (!text || status === "thinking" || status === "speaking") return;
  showError("");
  draft.value = "";
  messages.push({ role: "user", content: text });
  renderMessages({ forceScroll: true });
  setStatus("thinking");
  const controller = new AbortController();
  activeRequest = controller;
  const startedAt = performance.now();
  const useAgent = agentMode?.checked && !documentMode.checked;
  const useStream = !useAgent && !researchMode.checked && !documentMode.checked && !briefMode.checked;
  try {
    let answer = "";
    let sources = [];
    if (useAgent) {
      const result = await postJson("/api/agent", {
        question: text,
        messages: messages.filter((m) => m.role === "user" || m.role === "assistant").slice(-20),
      }, controller.signal);
      answer = result.answer || "";
      const steps = Array.isArray(result.steps) ? result.steps : [];
      const memoryHits = Array.isArray(result.memory) ? result.memory : [];
      const memoryNote = memoryHits.length ? `\n\n_Memoria usada:_ ${memoryHits.slice(0, 3).join(" · ")}` : "";
      messages.push({
        role: "assistant",
        content: answer + memoryNote,
        sources: [],
        filename: suggestedDocxName(text, answer),
        model: result.model || researchModel,
        elapsed: (performance.now() - startedAt) / 1000,
        agentSteps: steps,
        modeLabel: "agente",
      });
      renderMessages();
    } else if (useStream) {
      const assistantMessage = { role: "assistant", content: "", sources: [], filename: suggestedDocxName(text, ""), model: fastModel, modeLabel: "chat" };
      messages.push(assistantMessage);
      renderMessages();
      const streamResult = await streamChat("/api/chat-stream", { messages: messages.slice(0, -1), brief: briefMode.checked }, (partial) => {
        assistantMessage.content = partial;
        renderStreamingMessage(assistantMessage);
      }, controller.signal);
      if (streamResult.model) assistantMessage.model = streamResult.model;
      answer = streamResult.answer;
      assistantMessage.elapsed = (performance.now() - startedAt) / 1000;
      assistantMessage.filename = suggestedDocxName(text, answer);
      renderMessages();
    } else {
      const result = await postJson("/api/chat", {
        messages: messages.filter((m) => m.role === "user" || m.role === "assistant"),
        research: researchMode.checked,
        document_mode: documentMode.checked,
        brief: briefMode.checked,
      }, controller.signal);
      answer = result.answer;
      sources = result.sources || [];
      const modeLabel = documentMode.checked ? "documento" : researchMode.checked ? "investigación" : briefMode.checked ? "directo" : "chat";
      messages.push({
        role: "assistant",
        content: answer,
        sources,
        filename: suggestedDocxName(text, answer),
        model: result.model || (researchMode.checked ? researchModel : fastModel),
        elapsed: (performance.now() - startedAt) / 1000,
        modeLabel,
      });
      renderMessages();
    }
    if (!answer.trim()) throw new Error("Jarvis no devolvió texto. Intenta de nuevo.");
    const assistantMessage = messages[messages.length - 1];
    if (sources.length && !assistantMessage.sources?.length) { assistantMessage.sources = sources; renderMessages(); }
    if (documentMode.checked) await downloadAsWord(assistantMessage);
    const spokenAnswer = makeSpeechText(answer).slice(0, 3600);
    if (voiceEnabled && !documentMode.checked && spokenAnswer) {
      setStatus("speaking");
      try {
        await playVoice(spokenAnswer);
      } catch (error) {
        showError(error instanceof Error ? `La respuesta está lista, pero no pude reproducir la voz: ${error.message}` : "La respuesta está lista, pero no pude reproducir la voz.");
      }
    }
  } catch (error) {
    const last = messages[messages.length - 1];
    const aborted = error?.name === "AbortError";
    if (last?.role === "assistant" && !last.content.trim()) {
      messages.pop();
    } else if (aborted && last?.role === "assistant") {
      last.elapsed = (performance.now() - startedAt) / 1000;
      last.modeLabel = `${last.modeLabel || "chat"} · detenido`;
    }
    if (!aborted) {
      showError(error instanceof Error ? error.message : "Jarvis no pudo responder.");
    }
    renderMessages();
  } finally {
    if (activeRequest === controller) activeRequest = null;
    setStatus("idle");
    saveConversation();
  }
}

let researchBeforeDocumentMode = false;

function syncComposerPlaceholder() {
  if (documentMode.checked) draft.placeholder = "Describe el documento que quieres crear…";
  else if (agentMode?.checked) draft.placeholder = "Pídele al agente que revise archivos, busque, calcule o recuerde…";
  else if (briefMode.checked) draft.placeholder = "Pregunta rápida: solo quiero el dato…";
  else draft.placeholder = "Escribe un mensaje…";
}

documentMode.addEventListener("change", () => {
  if (documentMode.checked) {
    researchBeforeDocumentMode = researchMode.checked;
    researchMode.checked = true;
    researchMode.disabled = true;
    briefMode.checked = false;
    briefMode.disabled = true;
    if (agentMode) { agentMode.checked = false; agentMode.disabled = true; }
    warmModel("research");
  } else {
    researchMode.disabled = false;
    researchMode.checked = researchBeforeDocumentMode;
    briefMode.disabled = false;
    if (agentMode) agentMode.disabled = false;
  }
  syncComposerPlaceholder();
  syncModeChips();
});

researchMode?.addEventListener("change", () => {
  if (researchMode.checked) warmModel("research");
  syncModeChips();
});
briefMode.addEventListener("change", () => {
  if (briefMode.checked) warmModel("brief");
  syncComposerPlaceholder();
  syncModeChips();
});
agentMode?.addEventListener("change", () => {
  if (agentMode.checked) {
    briefMode.checked = false;
    warmModel("agent");
  }
  syncComposerPlaceholder();
  syncModeChips();
});

clearChatButton.addEventListener("click", () => {
  messages.splice(0, messages.length);
  showError("");
  renderMessages();
  window.clearTimeout(saveTimer);
  try { localStorage.removeItem(STORAGE_KEY); } catch {}
  draft.focus();
});

function dataUrlToBase64(dataUrl) {
  return dataUrl.split(",", 2)[1];
}

async function finishRecording(stream) {
  stream.getTracks().forEach((track) => track.stop());
  const audio = new Blob(recordingChunks, { type: recorder?.mimeType || "audio/webm" });
  if (!audio.size) {
    setStatus("idle");
    showError("No se capturó audio. Intenta otra vez.");
    return;
  }
  setStatus("thinking");
  try {
    const dataUrl = await new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result));
      reader.onerror = () => reject(new Error("No pude leer la grabación."));
      reader.readAsDataURL(audio);
    });
    const result = await postJson("/api/transcribe", { audio: dataUrlToBase64(dataUrl), mime: audio.type });
    setStatus("idle");
    if (!result.text?.trim()) {
      showError("No entendí lo que dijiste. Intenta otra vez.");
      return;
    }
    await send(result.text);
  } catch (error) {
    setStatus("idle");
    showError(error instanceof Error ? error.message : "Falló la transcripción.");
  }
}

async function startRecording() {
  showError("");
  warmModel("stt");
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordingChunks = [];
    recorder = new MediaRecorder(stream);
    recorder.ondataavailable = (event) => {
      if (event.data.size) recordingChunks.push(event.data);
    };
    recorder.onstop = () => void finishRecording(stream);
    recorder.start();
    setStatus("recording");
  } catch {
    setStatus("idle");
    showError("No pude acceder al micrófono. Revisa los permisos del navegador.");
  }
}

// VOZ (#talk): marca el núcleo con .edm mientras se presiona y al grabar.
talkButton.addEventListener("pointerdown", () => { if (!talkButton.disabled) core.classList.add("edm"); });
for (const ev of ["pointerup", "pointercancel", "pointerleave", "blur"]) {
  talkButton.addEventListener(ev, () => core.classList.remove("edm"));
}
talkButton.addEventListener("click", () => {
  if (status === "recording") recorder?.stop();
  else if (status === "idle") void startRecording();
});

function syncVoiceButton() {
  voiceButton.querySelector(".control-caption").textContent = voiceEnabled ? "AUDIO ON" : "AUDIO OFF";
  voiceButton.setAttribute("aria-label", voiceEnabled ? "Desactivar audio de respuesta" : "Activar audio de respuesta");
  voiceButton.classList.toggle("voice-off", !voiceEnabled);
  syncModeChips();
}
syncVoiceButton();

function toggleVoiceOutput() {
  voiceEnabled = !voiceEnabled;
  syncVoiceButton();
  if (!voiceEnabled) {
    showError("");
  }
}

voiceButton.addEventListener("click", toggleVoiceOutput);

draft.addEventListener("input", () => {
  sendButton.disabled = !draft.value.trim() || draft.disabled;
});

composer.addEventListener("submit", (event) => {
  event.preventDefault();
  if (status === "thinking") {
    activeRequest?.abort();
    return;
  }
  void send(draft.value);
});

for (const button of document.querySelectorAll(".quick-prompt")) {
  button.addEventListener("click", () => {
    const mode = button.dataset.mode || "chat";
    if (mode === "document") {
      documentMode.checked = true;
      documentMode.dispatchEvent(new Event("change"));
    } else {
      if (documentMode.checked) {
        documentMode.checked = false;
        documentMode.dispatchEvent(new Event("change"));
      }
      researchMode.checked = mode === "research";
      briefMode.checked = false;
    }
    syncComposerPlaceholder();
    draft.value = button.dataset.prompt || "";
    draft.dispatchEvent(new Event("input"));
    draft.focus();
  });
}

whatsappForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const phone = document.querySelector("#wa-phone").value.replace(/\D/g, "");
  const message = document.querySelector("#wa-message").value.trim();
  if (phone.length < 8 || phone.length > 15 || !message) {
    showError("Revisa el teléfono internacional y escribe un mensaje.");
    return;
  }
  showError("");
  const link = `https://wa.me/${phone}?text=${encodeURIComponent(message)}`;
  window.open(link, "_blank", "noopener,noreferrer");
});

async function loadProfile() {
  const response = await fetch("/api/profile", { cache: "no-store" });
  if (!response.ok) return;
  const { profile } = await response.json();
  for (const [key, value] of Object.entries(profile || {})) {
    const field = profileForm.elements.namedItem(key);
    if (field) field.value = value;
  }
  applyCompanyProfile(profile);
}

function formatMemoryTime(ts) {
  if (!ts) return "";
  try {
    return new Intl.DateTimeFormat("es-MX", { dateStyle: "short", timeStyle: "short" }).format(new Date(ts * 1000));
  } catch {
    return "";
  }
}

async function loadMemory() {
  if (!memoryList || !memoryStatus) return;
  memoryStatus.textContent = "Cargando memoria…";
  try {
    const response = await fetch("/api/memory", { cache: "no-store" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "No pude cargar la memoria.");
    const entries = Array.isArray(result.entries) ? result.entries : [];
    memoryList.replaceChildren();
    if (!entries.length) {
      const emptyItem = document.createElement("li");
      emptyItem.className = "memory-empty";
      emptyItem.textContent = "No hay recuerdos guardados.";
      memoryList.append(emptyItem);
    } else {
      for (const entry of entries) {
        const item = document.createElement("li");
        item.className = "memory-item";
        const text = document.createElement("p");
        text.className = "memory-text";
        text.textContent = entry.text || "";
        const meta = document.createElement("div");
        meta.className = "memory-meta";
        const time = document.createElement("span");
        time.textContent = formatMemoryTime(entry.ts);
        const del = document.createElement("button");
        del.type = "button";
        del.className = "memory-delete";
        del.textContent = "Borrar";
        del.addEventListener("click", async () => {
          del.disabled = true;
          try {
            await postJson("/api/memory", { action: "delete", text: entry.text });
            await loadMemory();
          } catch (error) {
            memoryStatus.textContent = error instanceof Error ? error.message : "No pude borrar el recuerdo.";
            del.disabled = false;
          }
        });
        meta.append(time, del);
        item.append(text, meta);
        memoryList.append(item);
      }
    }
    memoryStatus.textContent = `${result.count ?? entries.length} recuerdo(s) guardado(s).`;
  } catch (error) {
    memoryStatus.textContent = error instanceof Error ? error.message : "No pude cargar la memoria.";
  }
}

function applyCompanyProfile(profile) {
  companyName = typeof profile?.company === "string" ? profile.company.trim() : "";
  companySector = typeof profile?.sector === "string" ? profile.sector.trim() : "";
  if (companyStrip) companyStrip.hidden = !companyName;
  if (companyNameLabel) companyNameLabel.textContent = companyName;
  if (companySectorLabel) companySectorLabel.textContent = companySector;
  syncModeChips();
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || "").split(",", 2)[1] || "");
    reader.onerror = () => reject(new Error("No pude leer el archivo."));
    reader.readAsDataURL(file);
  });
}

async function analyzeSelectedFile() {
  const file = analysisFile?.files?.[0];
  if (!file) {
    analysisStatus.textContent = "Elige un archivo CSV o Excel.";
    return;
  }
  if (!/\.(csv|tsv|txt|tab|xlsx|xlsm)$/i.test(file.name)) {
    analysisStatus.textContent = "Formato no soportado. Usa CSV, TSV o Excel (.xlsx/.xlsm).";
    return;
  }
  if (file.size > 5_000_000) {
    analysisStatus.textContent = "El archivo supera los 5 MB. Divídelo en partes.";
    return;
  }
  const currency = document.querySelector("#profile-currency")?.value.trim() || "";
  showError("");
  analyzeButton.disabled = true;
  analysisStatus.textContent = "Leyendo y analizando el archivo…";
  const startedAt = performance.now();
  try {
    const data = await readFileAsBase64(file);
    const result = await postJson("/api/analysis", { filename: file.name, data, currency });
    const answer = typeof result.answer === "string" ? result.answer : "Análisis completado.";
    messages.push({ role: "user", content: `Analiza el archivo ${file.name}.` });
    messages.push({
      role: "assistant",
      content: answer,
      chart: result.chart || null,
      sources: [],
      filename: suggestedDocxName("", answer),
      model: "análisis local",
      elapsed: (performance.now() - startedAt) / 1000,
      modeLabel: "análisis",
    });
    renderMessages();
    saveConversation();
    analysisStatus.textContent = `Listo: ${result.rows} filas y ${result.columns} columnas.`;
    analysisFile.value = "";
  } catch (error) {
    const message = error instanceof Error ? error.message : "No pude analizar el archivo.";
    analysisStatus.textContent = message;
    showError(message);
  } finally {
    analyzeButton.disabled = false;
  }
}

async function loadTemplates() {
  if (!templateSelect) return;
  try {
    const response = await fetch("/api/templates", { cache: "no-store" });
    if (!response.ok) return;
    const result = await response.json();
    templates = Array.isArray(result.templates) ? result.templates : [];
    templateSelect.replaceChildren();
    for (const template of templates) {
      if (!template || typeof template.id !== "string") continue;
      const option = document.createElement("option");
      option.value = template.id;
      option.textContent = template.name || template.id;
      option.title = template.description || "";
      templateSelect.append(option);
    }
  } catch {
    // El panel queda vacío; el resto de Jarvis sigue funcionando.
  }
}

function useSelectedTemplate() {
  const template = templates.find((item) => item.id === templateSelect?.value);
  if (!template || typeof template.prompt !== "string") return;
  draft.value = template.prompt;
  draft.dispatchEvent(new Event("input"));
  draft.focus();
  void postJson("/api/metrics", { action: "increment", kind: "plantillas" }).catch(() => {});
}

const METRIC_LABELS = {
  consultas: "Consultas",
  documentos: "Documentos",
  analisis: "Análisis",
  plantillas: "Plantillas",
  agente: "Agente",
  voces: "Voces",
};

async function loadMetrics() {
  if (!metricGrid || !metricsStatus) return;
  metricsStatus.textContent = "Cargando métricas…";
  try {
    const response = await fetch("/api/metrics", { cache: "no-store" });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error || "No pude cargar las métricas.");
    metricGrid.replaceChildren();
    for (const [kind, value] of Object.entries(result.counters || {})) {
      const card = document.createElement("div");
      card.className = "metric-card";
      const number = document.createElement("strong");
      number.textContent = new Intl.NumberFormat("es-MX").format(Number(value) || 0);
      const label = document.createElement("span");
      label.textContent = METRIC_LABELS[kind] || kind;
      card.append(number, label);
      metricGrid.append(card);
    }
    const minutes = Number(result.estimate?.minutes) || 0;
    metricsStatus.textContent = `Tiempo estimado ahorrado: ${new Intl.NumberFormat("es-MX").format(minutes)} min (${(minutes / 60).toFixed(1)} h).`;
  } catch (error) {
    metricsStatus.textContent = error instanceof Error ? error.message : "No pude cargar las métricas.";
  }
}

analyzeButton?.addEventListener("click", () => void analyzeSelectedFile());
analysisFile?.addEventListener("change", () => {
  const file = analysisFile.files?.[0];
  if (file) analysisStatus.textContent = `Archivo listo: ${file.name}`;
});
useTemplateButton?.addEventListener("click", useSelectedTemplate);
refreshMetricsButton?.addEventListener("click", () => void loadMetrics());
resetMetricsButton?.addEventListener("click", async () => {
  if (!window.confirm("¿Reiniciar los contadores de uso? No borra conversaciones, perfil ni memoria.")) return;
  try {
    await postJson("/api/metrics", { action: "reset" });
    await loadMetrics();
  } catch (error) {
    metricsStatus.textContent = error instanceof Error ? error.message : "No pude reiniciar las métricas.";
  }
});

clearProfileButton?.addEventListener("click", async () => {
  if (!window.confirm("¿Borrar todo tu perfil guardado localmente? Esto no borra .env, secretos ni conversaciones, solo .jarvis-profile.json.")) return;
  profileStatus.textContent = "Borrando…";
  try {
    await postJson("/api/profile", { clear: true });
    profileForm.reset();
    for (const field of profileForm.elements) {
      if (field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement) field.value = "";
    }
    applyCompanyProfile({});
    profileStatus.textContent = "Perfil borrado. No queda memoria personal guardada.";
  } catch (error) {
    profileStatus.textContent = error instanceof Error ? error.message : "No pude borrar el perfil.";
  }
});

testVoiceButton?.addEventListener("click", async () => {
  const previous = profileStatus.textContent;
  testVoiceButton.disabled = true;
  profileStatus.textContent = "Reproduciendo voz JARVIS…";
  try {
    await playVoice("Buenas noches, señor. Todos los sistemas están operativos. ¿En qué puedo ayudarle?");
    profileStatus.textContent = "Voz JARVIS reproducida.";
  } catch (error) {
    profileStatus.textContent = error instanceof Error ? error.message : "No pude reproducir la voz.";
  } finally {
    testVoiceButton.disabled = false;
    window.setTimeout(() => { profileStatus.textContent = previous; }, 4000);
  }
});

profileForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const profile = Object.fromEntries(new FormData(profileForm).entries());
  profileStatus.textContent = "Guardando…";
  try {
    const saved = await postJson("/api/profile", profile);
    applyCompanyProfile(saved.profile || profile);
    profileStatus.textContent = "Perfil guardado solo en esta laptop. Jarvis lo usará en tus próximas respuestas.";
  } catch (error) {
    profileStatus.textContent = error instanceof Error ? error.message : "No pude guardar el perfil.";
  }
});

refreshMemoryButton?.addEventListener("click", () => { void loadMemory(); });
clearMemoryButton?.addEventListener("click", async () => {
  if (!window.confirm("¿Borrar todos los recuerdos locales de Jarvis? Esto no borra tu perfil ni .env.")) return;
  try {
    await postJson("/api/memory", { action: "clear" });
    await loadMemory();
  } catch (error) {
    if (memoryStatus) memoryStatus.textContent = error instanceof Error ? error.message : "No pude borrar la memoria.";
  }
});

/* --------------------------- JARVIS · Gestos --------------------------- */
const gesturesButton = document.querySelector("#gestures");
const jarvisStage = document.querySelector(".stage");
const jarvisPanel = document.querySelector("#jarvis-panel");
const jarvisCenterOrb = document.querySelector("#jarvis-center-orb");
const jarvisVideo = document.querySelector("#jarvis-video");
const jarvisOverlay = document.querySelector("#jarvis-overlay");
const jarvisCamera = document.querySelector(".jarvis-camera");
const jarvisCameraToggle = document.querySelector("#jarvis-camera-toggle");
const jarvisFace = document.querySelector("#jarvis-face");
const jarvisFaceStatus = document.querySelector("#jarvis-face-status");
const jarvisFaceEnroll = document.querySelector("#jarvis-face-enroll");
const jarvisFaceToggle = document.querySelector("#jarvis-face-toggle");
const jarvisFaceForget = document.querySelector("#jarvis-face-forget");
const jarvisStatus = document.querySelector("#jarvis-status");
const jarvisSignal = document.querySelector("#jarvis-signal");
const jarvisSignalText = document.querySelector("#jarvis-signal-text");
const jarvisHandCount = document.querySelector("#jarvis-hand-count");
const jarvisCloseButton = document.querySelector("#jarvis-close");
const jarvisResetButton = document.querySelector("#jarvis-reset");
const JARVIS_BUNDLE_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/vision_bundle.mjs";
const JARVIS_WASM_URL = "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.35/wasm";
const JARVIS_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";
let jarvisSession = null;
let jarvisGeneration = 0;
let jarvisCenterOrbApi = null;
let jarvisCenterOrbPromise = null;
const JARVIS_FACE_STORAGE_KEY = "jarvis.face.descriptor.v1";
const JARVIS_FACE_MATCH_THRESHOLD = 0.5;
const JARVIS_FACE_INTERVAL_MS = 650;
let jarvisFaceApiPromise = null;
let jarvisFaceSamples = loadStoredJarvisFace();
let jarvisFaceActive = false;
let jarvisFaceBusy = false;
let jarvisFaceTimer = 0;
let jarvisFaceGeneration = 0;
let jarvisFaceDetection = null;
let jarvisFaceLastMatchAt = 0;
let jarvisFaceErrors = 0;

function setJarvisStatus(message) {
  if (jarvisStatus) jarvisStatus.textContent = message;
}

function setJarvisSignalVisible(visible) {
  if (!jarvisSignal) return;
  jarvisSignal.hidden = !visible;
  if (!visible) {
    jarvisSignal.classList.remove("is-detecting", "is-pinching");
    if (jarvisHandCount) jarvisHandCount.textContent = "0/2";
    if (jarvisSignalText) jarvisSignalText.textContent = "Esperando manos…";
  }
}

function setJarvisCameraVisible(visible, { announce = true } = {}) {
  const isVisible = Boolean(visible);
  jarvisCamera?.classList.toggle("is-visible", isVisible);
  if (jarvisCameraToggle) {
    jarvisCameraToggle.setAttribute("aria-pressed", String(isVisible));
    jarvisCameraToggle.setAttribute("aria-label", isVisible ? "Ocultar vista de la cámara" : "Mostrar vista de la cámara");
    jarvisCameraToggle.title = isVisible ? "Ocultar vista de cámara (V)" : "Mostrar vista de cámara (V)";
  }
  if (announce && jarvisSession?.phase === "ready") {
    setJarvisStatus(isVisible ? "Vista de gestos activada · cámara visible." : "Gestos activos · cámara oculta.");
  }
}

function setJarvisFaceStatus(message) {
  if (!jarvisFaceStatus || jarvisFaceStatus.textContent === message) return;
  jarvisFaceStatus.textContent = message;
}

function loadStoredJarvisFace() {
  try {
    const raw = localStorage.getItem(JARVIS_FACE_STORAGE_KEY);
    if (!raw) return [];
    const values = JSON.parse(raw);
    if (!Array.isArray(values) || !values.length) return [];
    // Formato actual: varias muestras de 128 valores. También acepta el formato antiguo de un solo vector.
    const rows = Array.isArray(values[0]) ? values : [values];
    return rows
      .filter((row) => Array.isArray(row) && row.length >= 64)
      .map((row) => Float32Array.from(row));
  } catch {
    return [];
  }
}

function saveStoredJarvisFace(samples) {
  try {
    localStorage.setItem(JARVIS_FACE_STORAGE_KEY, JSON.stringify(samples.map((sample) => Array.from(sample))));
    return true;
  } catch {
    return false;
  }
}

function updateJarvisFaceUi() {
  const ready = Boolean(jarvisSession && jarvisSession.phase === "ready" && jarvisVideo?.readyState >= 2);
  const hasFace = jarvisFaceSamples.length > 0;
  if (jarvisFaceEnroll) {
    jarvisFaceEnroll.disabled = !ready || jarvisFaceBusy;
    jarvisFaceEnroll.textContent = hasFace ? "REGISTRAR DE NUEVO" : "REGISTRAR";
  }
  if (jarvisFaceToggle) {
    jarvisFaceToggle.disabled = !ready || !hasFace || jarvisFaceBusy;
    jarvisFaceToggle.setAttribute("aria-pressed", String(jarvisFaceActive));
    jarvisFaceToggle.textContent = jarvisFaceActive ? "DETENER" : "RECONOCER";
  }
  if (jarvisFaceForget) jarvisFaceForget.hidden = !hasFace;
}

async function loadJarvisFaceApi() {
  if (!jarvisFaceApiPromise) {
    jarvisFaceApiPromise = (async () => {
      if (!window.faceapi) {
        await new Promise((resolve, reject) => {
          const script = document.createElement("script");
          script.src = "/vendor/face-api/face-api.js";
          script.async = true;
          script.onload = resolve;
          script.onerror = () => reject(new Error("No se pudo cargar el reconocimiento facial."));
          document.head.appendChild(script);
        });
      }
      const api = window.faceapi;
      if (!api) throw new Error("El reconocimiento facial no está disponible.");
      await Promise.all([
        api.nets.tinyFaceDetector.isLoaded ? null : api.nets.tinyFaceDetector.loadFromUri("/vendor/face-api/models"),
        api.nets.faceLandmark68Net.isLoaded ? null : api.nets.faceLandmark68Net.loadFromUri("/vendor/face-api/models"),
        api.nets.faceRecognitionNet.isLoaded ? null : api.nets.faceRecognitionNet.loadFromUri("/vendor/face-api/models"),
      ]);
      return api;
    })().catch((error) => {
      jarvisFaceApiPromise = null;
      throw error;
    });
  }
  return jarvisFaceApiPromise;
}

async function detectJarvisFace({ inputSize = 224, descriptor = false } = {}) {
  const api = await loadJarvisFaceApi();
  if (!jarvisVideo || jarvisVideo.readyState < 2) return null;
  const options = new api.TinyFaceDetectorOptions({ inputSize, scoreThreshold: 0.45 });
  let task = api.detectSingleFace(jarvisVideo, options);
  if (descriptor) task = task.withFaceLandmarks().withFaceDescriptor();
  return task;
}

function jarvisFaceDistance(a, b) {
  if (!a || !b || a.length !== b.length) return Infinity;
  let sum = 0;
  for (let i = 0; i < a.length; i += 1) {
    const diff = a[i] - b[i];
    sum += diff * diff;
  }
  return Math.sqrt(sum);
}

function matchJarvisFace(descriptor) {
  if (!descriptor || !jarvisFaceSamples.length) return Infinity;
  let best = Infinity;
  for (const sample of jarvisFaceSamples) {
    best = Math.min(best, jarvisFaceDistance(descriptor, sample));
  }
  return best;
}

function applyJarvisFaceResult(result) {
  if (!result) {
    jarvisFaceDetection = null;
    setJarvisFaceStatus(jarvisFaceSamples.length ? "Sin rostro a la vista." : "Sin rostro · registra el tuyo.");
    return;
  }
  const videoWidth = jarvisVideo?.videoWidth || 1;
  const videoHeight = jarvisVideo?.videoHeight || 1;
  const box = result.detection?.box;
  const recognized = Boolean(
    jarvisFaceSamples.length &&
    result.descriptor &&
    matchJarvisFace(result.descriptor) < JARVIS_FACE_MATCH_THRESHOLD
  );
  jarvisFaceDetection = box
    ? {
        x: box.x / videoWidth,
        y: box.y / videoHeight,
        w: box.width / videoWidth,
        h: box.height / videoHeight,
        recognized,
        at: performance.now(),
      }
    : null;
  if (recognized) {
    setJarvisFaceStatus("CARA RECONOCIDA · ERES TÚ");
    const now = performance.now();
    if (now - jarvisFaceLastMatchAt > 10000) {
      jarvisFaceLastMatchAt = now;
      jarvisSession?.orbApi?.pulse?.(0.7);
    }
  } else if (jarvisFaceSamples.length) {
    setJarvisFaceStatus("CARA DISTINTA A LA REGISTRADA");
  } else {
    setJarvisFaceStatus("CARA DETECTADA · REGISTRA LA TUYA");
  }
}

function stopJarvisFaceRecognition({ silent = false } = {}) {
  jarvisFaceGeneration += 1;
  jarvisFaceActive = false;
  jarvisFaceBusy = false;
  jarvisFaceDetection = null;
  if (jarvisFaceTimer) {
    clearTimeout(jarvisFaceTimer);
    jarvisFaceTimer = 0;
  }
  updateJarvisFaceUi();
  if (!silent && jarvisSession?.phase === "ready") {
    setJarvisFaceStatus(jarvisFaceSamples.length ? "Rostro registrado · en pausa." : "Sin registrar.");
  }
}

function startJarvisFaceRecognition() {
  if (!jarvisSession || jarvisSession.phase !== "ready" || !jarvisFaceSamples.length || jarvisFaceActive) return;
  jarvisFaceActive = true;
  jarvisFaceErrors = 0;
  const generation = ++jarvisFaceGeneration;
  setJarvisFaceStatus("Buscando tu rostro…");
  updateJarvisFaceUi();
  const tick = async () => {
    jarvisFaceTimer = 0;
    if (!jarvisFaceActive || generation !== jarvisFaceGeneration || !jarvisSession || jarvisSession.phase !== "ready") return;
    if (!document.hidden && jarvisVideo?.readyState >= 2) {
      jarvisFaceBusy = true;
      try {
        const result = await detectJarvisFace({ inputSize: 224, descriptor: true });
        jarvisFaceErrors = 0;
        if (generation === jarvisFaceGeneration) applyJarvisFaceResult(result);
      } catch (error) {
        console.warn("No se pudo analizar el rostro:", error);
        jarvisFaceErrors += 1;
        if (generation === jarvisFaceGeneration) {
          if (jarvisFaceErrors >= 3) {
            stopJarvisFaceRecognition({ silent: true });
            setJarvisFaceStatus("No se pudo analizar el rostro. Vuelve a intentarlo.");
          } else {
            setJarvisFaceStatus("No se pudo analizar el rostro.");
          }
        }
      } finally {
        jarvisFaceBusy = false;
        updateJarvisFaceUi();
      }
    }
    if (jarvisFaceActive && generation === jarvisFaceGeneration) {
      jarvisFaceTimer = setTimeout(tick, JARVIS_FACE_INTERVAL_MS);
    }
  };
  jarvisFaceTimer = setTimeout(tick, 120);
}

async function enrollJarvisFace() {
  if (!jarvisSession || jarvisSession.phase !== "ready" || jarvisFaceBusy) return;
  stopJarvisFaceRecognition({ silent: true });
  jarvisFaceBusy = true;
  const generation = ++jarvisFaceGeneration;
  updateJarvisFaceUi();
  setJarvisFaceStatus("Cargando modelo facial…");
  try {
    const api = await loadJarvisFaceApi();
    if (generation !== jarvisFaceGeneration || !jarvisSession) return;
    // La primera inferencia compila los shaders de la red y puede tardar:
    // se hace aparte para que no consuma el tiempo de captura.
    setJarvisFaceStatus("Calibrando el detector de rostros…");
    try {
      const warmupOptions = new api.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.45 });
      await api.detectSingleFace(jarvisVideo, warmupOptions).withFaceLandmarks().withFaceDescriptor();
    } catch (error) {
      console.warn("No se pudo calibrar el detector de rostros:", error);
    }
    if (generation !== jarvisFaceGeneration || !jarvisSession) return;
    const samples = [];
    let misses = 0;
    const startedAt = performance.now();
    setJarvisFaceStatus("Mira a la cámara · mantén la cara centrada");
    while (samples.length < 8 && performance.now() - startedAt < 30000) {
      if (generation !== jarvisFaceGeneration || !jarvisSession || jarvisSession.phase !== "ready") return;
      const options = new api.TinyFaceDetectorOptions({ inputSize: 224, scoreThreshold: 0.45 });
      try {
        const result = await api.detectSingleFace(jarvisVideo, options).withFaceLandmarks().withFaceDescriptor();
        if (result?.descriptor) {
          samples.push(result.descriptor);
          misses = 0;
          setJarvisFaceStatus(`Capturando rostro… ${samples.length}/8`);
        } else {
          misses += 1;
          if (misses >= 3) setJarvisFaceStatus("No veo tu cara · acércate y busca luz");
        }
      } catch (error) {
        console.warn("Fallo al capturar el rostro:", error);
      }
      await new Promise((resolve) => setTimeout(resolve, 200));
    }
    if (generation !== jarvisFaceGeneration) return;
    if (samples.length < 4) throw new Error("No se pudo capturar tu cara con claridad. Busca más luz y vuelve a intentarlo.");
    jarvisFaceSamples = samples.map((sample) => Float32Array.from(sample));
    const saved = saveStoredJarvisFace(jarvisFaceSamples);
    setJarvisFaceStatus(saved ? "Rostro registrado · local." : "Rostro registrado en memoria.");
    jarvisSession?.orbApi?.pulse?.(0.7);
  } catch (error) {
    console.warn("No se pudo registrar el rostro:", error);
    if (generation === jarvisFaceGeneration) {
      setJarvisFaceStatus(error.message || "No se pudo registrar el rostro.");
    }
  } finally {
    if (generation === jarvisFaceGeneration) {
      jarvisFaceBusy = false;
      updateJarvisFaceUi();
    }
  }
}

function updateJarvisSignal({ hands = 0, pinched = 0 } = {}) {
  if (!jarvisSignal || jarvisSignal.hidden) return;
  jarvisSignal.classList.toggle("is-detecting", hands > 0);
  jarvisSignal.classList.toggle("is-pinching", pinched > 0);
  if (jarvisHandCount) jarvisHandCount.textContent = `${Math.min(hands, 2)}/2`;
  if (!jarvisSignalText) return;
  if (pinched >= 2) jarvisSignalText.textContent = "2 MANOS · ZOOM";
  else if (pinched === 1) jarvisSignalText.textContent = "1 MANO · GIRO";
  else if (hands > 0) jarvisSignalText.textContent = hands > 1 ? "2 MANOS · HAZ UNA PINZA" : "MANO DETECTADA · HAZ UNA PINZA";
  else jarvisSignalText.textContent = "ESPERANDO MANOS";
}

function clampNumber(value, minimum, maximum) {
  return Math.min(maximum, Math.max(minimum, value));
}

function distance2d(a, b) {
  return Math.hypot(a.x - b.x, a.y - b.y);
}

function toggleResearchMode() {
  if (!researchMode || researchMode.disabled) return false;
  researchMode.checked = !researchMode.checked;
  researchMode.dispatchEvent(new Event("change", { bubbles: true }));
  return true;
}

async function createJarvisOrb(container) {
  const THREE = await import("./vendor/three/three.module.min.js");
  const [{ EffectComposer }, { RenderPass }, { ShaderPass }, { UnrealBloomPass }] = await Promise.all([
    import("./vendor/three/addons/EffectComposer.js"),
    import("./vendor/three/addons/RenderPass.js"),
    import("./vendor/three/addons/ShaderPass.js"),
    import("./vendor/three/addons/UnrealBloomPass.js"),
  ]);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x020617);
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
  const view = { radius: 5.4, theta: 0.65, phi: 1.28 };
  const motionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  let reducedMotion = motionQuery.matches;
  let needsRender = true;

  function applyCamera() {
    const x = view.radius * Math.sin(view.phi) * Math.sin(view.theta);
    const y = view.radius * Math.cos(view.phi);
    const z = view.radius * Math.sin(view.phi) * Math.cos(view.theta);
    camera.position.set(x, y, z);
    camera.lookAt(0, 0, 0);
  }
  applyCamera();

  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 0.85;
  container.appendChild(renderer.domElement);

  const composer = new EffectComposer(renderer);
  composer.setPixelRatio(renderer.getPixelRatio());
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 1.15, 0.7, 0.25);
  composer.addPass(bloom);
  const chromaticPass = new ShaderPass({
    uniforms: { tDiffuse: { value: null }, uTime: { value: 0 }, uIntensity: { value: 0.004 } },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform sampler2D tDiffuse;
      uniform float uTime;
      uniform float uIntensity;
      varying vec2 vUv;
      void main() {
        vec2 dir = vUv - vec2(0.5);
        float offset = uIntensity * length(dir);
        float flicker = 1.0 + 0.015 * sin(uTime * 24.0) * sin(uTime * 6.7);
        vec4 cr = texture2D(tDiffuse, vUv + dir * offset);
        vec4 cg = texture2D(tDiffuse, vUv);
        vec4 cb = texture2D(tDiffuse, vUv - dir * offset * 0.5);
        gl_FragColor = vec4(cr.r * 1.03, cg.g * 1.04, cb.b * 0.97, 1.0) * flicker;
      }
    `,
  });
  composer.addPass(chromaticPass);

  scene.add(new THREE.AmbientLight(0x38bdf8, 0.35));
  const orbGroup = new THREE.Group();
  scene.add(orbGroup);

  const COLORS = { bright: 0x5ee7ff, mid: 0x0ea5e9, dim: 0x075985, faint: 0x082f49, hot: 0xbfefff };
  function lineMaterial(color, opacity) {
    return new THREE.LineBasicMaterial({ color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false });
  }
  function lineFromPoints(points, color, opacity) {
    return new THREE.Line(new THREE.BufferGeometry().setFromPoints(points), lineMaterial(color, opacity));
  }
  function latitudePoints(radius, latitude, segments = 72) {
    const points = [];
    for (let i = 0; i <= segments; i += 1) {
      const angle = (i / segments) * Math.PI * 2;
      points.push(new THREE.Vector3(radius * Math.cos(latitude) * Math.cos(angle), radius * Math.sin(latitude), radius * Math.cos(latitude) * Math.sin(angle)));
    }
    return points;
  }
  function meridianPoints(radius, longitude, segments = 72) {
    const points = [];
    for (let i = 0; i <= segments; i += 1) {
      const latitude = (i / segments) * Math.PI - Math.PI / 2;
      points.push(new THREE.Vector3(radius * Math.cos(latitude) * Math.cos(longitude), radius * Math.sin(latitude), radius * Math.cos(latitude) * Math.sin(longitude)));
    }
    return points;
  }

  const outerShell = new THREE.Group();
  const R1 = 1.8;
  for (let i = -8; i <= 8; i += 1) {
    const latitude = (i / 8) * (Math.PI / 2) * 0.92;
    const major = i % 4 === 0;
    outerShell.add(lineFromPoints(latitudePoints(R1, latitude), major ? COLORS.mid : COLORS.faint, major ? 0.5 : 0.14));
  }
  for (let i = 0; i < 18; i += 1) {
    const major = i % 6 === 0;
    outerShell.add(lineFromPoints(meridianPoints(R1, (i / 18) * Math.PI * 2), major ? COLORS.mid : COLORS.faint, major ? 0.45 : 0.11));
  }
  for (const offset of [-0.18, -0.1, -0.04, 0, 0.04, 0.1, 0.18]) {
    outerShell.add(lineFromPoints(latitudePoints(R1, offset, 96), Math.abs(offset) < 0.05 ? COLORS.bright : COLORS.mid, 0.55));
  }
  for (let cross = 0; cross < 4; cross += 1) {
    const base = (cross / 4) * Math.PI * 2;
    for (const offset of [-0.12, 0, 0.12]) {
      outerShell.add(lineFromPoints(meridianPoints(R1, base + offset, 96), offset === 0 ? COLORS.bright : COLORS.mid, offset === 0 ? 0.75 : 0.35));
    }
  }
  orbGroup.add(outerShell);

  const hexNodes = new THREE.Group();
  for (let i = 0; i < 10; i += 1) {
    const phi = Math.acos(2 * Math.random() - 1);
    const theta = Math.random() * Math.PI * 2;
    const radius = R1 + 0.04;
    const geometry = new THREE.EdgesGeometry(new THREE.CircleGeometry(0.07 + Math.random() * 0.03, 6));
    const node = new THREE.LineSegments(geometry, lineMaterial(COLORS.dim, 0.55));
    node.position.set(radius * Math.sin(phi) * Math.cos(theta), radius * Math.cos(phi), radius * Math.sin(phi) * Math.sin(theta));
    node.lookAt(0, 0, 0);
    hexNodes.add(node);
  }
  orbGroup.add(hexNodes);

  const shell2 = new THREE.Group();
  const R2 = 2.02;
  for (let i = 0; i < 10; i += 1) {
    const latitude = (Math.random() - 0.5) * Math.PI * 0.7;
    const start = Math.random() * Math.PI * 2;
    const length = 0.5 + Math.random();
    const points = [];
    for (let j = 0; j <= 36; j += 1) {
      const angle = start + (j / 36) * length;
      points.push(new THREE.Vector3(R2 * Math.cos(latitude) * Math.cos(angle), R2 * Math.sin(latitude), R2 * Math.cos(latitude) * Math.sin(angle)));
    }
    shell2.add(lineFromPoints(points, COLORS.mid, 0.28));
  }
  orbGroup.add(shell2);

  const orbitGroup = new THREE.Group();
  const orbitPoints = [];
  for (let i = 0; i <= 96; i += 1) {
    const angle = (i / 96) * Math.PI * 2;
    orbitPoints.push(new THREE.Vector3(Math.cos(angle) * 2.35, 0, Math.sin(angle) * 2.35));
  }
  orbitGroup.add(lineFromPoints(orbitPoints, COLORS.mid, 0.5));
  for (let i = 0; i < 4; i += 1) {
    const angle = (i / 4) * Math.PI * 2 + 0.4;
    const satellite = new THREE.Mesh(
      new THREE.OctahedronGeometry(0.045),
      new THREE.MeshBasicMaterial({ color: COLORS.bright, transparent: true, opacity: 0.85, blending: THREE.AdditiveBlending, depthWrite: false }),
    );
    satellite.position.set(Math.cos(angle) * 2.35, 0, Math.sin(angle) * 2.35);
    orbitGroup.add(satellite);
  }
  orbitGroup.rotation.z = 0.38;
  orbitGroup.rotation.x = 0.18;
  orbGroup.add(orbitGroup);

  const innerCore = new THREE.Group();
  const R3 = 0.95;
  for (let s = 0; s < 4; s += 1) {
    const points = [];
    const turns = 2.2 + s * 0.35;
    const phase = (s / 4) * Math.PI * 2;
    for (let i = 0; i <= 180; i += 1) {
      const t = i / 180;
      const latitude = t * Math.PI - Math.PI / 2;
      const longitude = t * turns * Math.PI * 2 + phase;
      points.push(new THREE.Vector3(R3 * Math.cos(latitude) * Math.cos(longitude), R3 * Math.sin(latitude), R3 * Math.cos(latitude) * Math.sin(longitude)));
    }
    innerCore.add(lineFromPoints(points, 0x38bdf8, 0.38));
  }
  for (let i = -3; i <= 3; i += 1) {
    innerCore.add(lineFromPoints(latitudePoints(R3, (i / 3) * (Math.PI / 2) * 0.8, 48), COLORS.faint, 0.22));
  }
  for (let i = 0; i < 8; i += 1) {
    innerCore.add(lineFromPoints(meridianPoints(R3, (i / 8) * Math.PI * 2, 48), COLORS.faint, 0.16));
  }
  orbGroup.add(innerCore);

  const icoWire = new THREE.LineSegments(
    new THREE.EdgesGeometry(new THREE.IcosahedronGeometry(0.32, 0)),
    lineMaterial(0x7dd3fc, 0.85),
  );
  orbGroup.add(icoWire);
  const coreMaterial = new THREE.MeshBasicMaterial({ color: 0x0284c7, transparent: true, opacity: 0.18, blending: THREE.AdditiveBlending, depthWrite: false });
  const coreSphere = new THREE.Mesh(new THREE.SphereGeometry(0.18, 16, 16), coreMaterial);
  orbGroup.add(coreSphere);
  const glowMaterial = new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.05, blending: THREE.AdditiveBlending, depthWrite: false });
  const glowSphere = new THREE.Mesh(new THREE.SphereGeometry(0.55, 16, 16), glowMaterial);
  orbGroup.add(glowSphere);

  const CODE_SNIPPETS = ["sys.init()", "0xFF3A", "malloc()", ">> SCAN", "ACK", "SYNC OK", "exec()", "hash256", "core.0", ">>> RDY", "HEAP 4K", "TCP/SYN", "kernel.d", "fork()", "AES-256", "TLS 1.3", "200 OK", "fn main", "async {}", "spawn()"];
  function makeTextSprite(text) {
    const canvas = document.createElement("canvas");
    canvas.width = 256;
    canvas.height = 32;
    const ctx = canvas.getContext("2d");
    const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, opacity: 0.8 }));
    if (!ctx) return sprite;
    ctx.font = "700 15px ui-monospace, monospace";
    ctx.fillStyle = `rgba(125, 211, 252, ${0.45 + Math.random() * 0.45})`;
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(text, 128, 16);
    const texture = new THREE.CanvasTexture(canvas);
    texture.minFilter = THREE.LinearFilter;
    sprite.material.map = texture;
    sprite.material.needsUpdate = true;
    sprite.scale.set(0.82, 0.1, 1);
    return sprite;
  }
  const textSprites = [];
  for (let i = 0; i < 36; i += 1) {
    const sprite = makeTextSprite(CODE_SNIPPETS[Math.floor(Math.random() * CODE_SNIPPETS.length)]);
    const data = {
      phi: Math.acos(2 * Math.random() - 1),
      theta: Math.random() * Math.PI * 2,
      radius: 1.25 + Math.random() * 0.75,
      speed: (0.0015 + Math.random() * 0.0025) * (Math.random() > 0.5 ? 1 : -1),
    };
    sprite.userData = data;
    textSprites.push(sprite);
    orbGroup.add(sprite);
  }

  function makeDotTexture() {
    const canvas = document.createElement("canvas");
    canvas.width = canvas.height = 64;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    const gradient = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    gradient.addColorStop(0, "rgba(186,240,255,1)");
    gradient.addColorStop(0.35, "rgba(56,189,248,0.65)");
    gradient.addColorStop(1, "rgba(2,132,199,0)");
    ctx.fillStyle = gradient;
    ctx.fillRect(0, 0, 64, 64);
    return new THREE.CanvasTexture(canvas);
  }
  const dustCount = 450;
  const dustPositions = new Float32Array(dustCount * 3);
  for (let i = 0; i < dustCount; i += 1) {
    const radius = 0.5 + Math.pow(Math.random(), 0.6) * 2.8;
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(2 * Math.random() - 1);
    dustPositions[i * 3] = radius * Math.sin(phi) * Math.cos(theta);
    dustPositions[i * 3 + 1] = radius * Math.cos(phi);
    dustPositions[i * 3 + 2] = radius * Math.sin(phi) * Math.sin(theta);
  }
  const dustGeometry = new THREE.BufferGeometry();
  dustGeometry.setAttribute("position", new THREE.Float32BufferAttribute(dustPositions, 3));
  const dust = new THREE.Points(dustGeometry, new THREE.PointsMaterial({
    color: COLORS.bright,
    map: makeDotTexture(),
    size: 0.055,
    transparent: true,
    opacity: 0.45,
    blending: THREE.AdditiveBlending,
    depthWrite: false,
    sizeAttenuation: true,
  }));
  orbGroup.add(dust);

  function makeScanRing(radius, thickness) {
    const mesh = new THREE.Mesh(
      new THREE.RingGeometry(radius - thickness, radius + thickness, 96),
      new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0.15, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, depthWrite: false }),
    );
    mesh.rotation.x = Math.PI / 2;
    return mesh;
  }
  const scanRing1 = makeScanRing(R1, 0.015);
  const scanRing2 = makeScanRing(R3, 0.01);
  orbGroup.add(scanRing1, scanRing2);

  function resize() {
    const width = Math.max(1, container.clientWidth);
    const height = Math.max(1, container.clientHeight);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height, false);
    composer.setSize(width, height);
    needsRender = true;
  }

  function rotateBy(deltaTheta, deltaPhi) {
    view.theta += deltaTheta;
    view.phi = clampNumber(view.phi + deltaPhi, 0.18, Math.PI - 0.18);
    applyCamera();
    needsRender = true;
  }
  function zoomBy(factor) {
    view.radius = clampNumber(view.radius * factor, 2.8, 9);
    applyCamera();
    needsRender = true;
  }
  function resetView() {
    view.radius = 5.4;
    view.theta = 0.65;
    view.phi = 1.28;
    applyCamera();
    needsRender = true;
  }

  let dragging = false;
  let lastX = 0;
  let lastY = 0;
  function onPointerDown(event) {
    dragging = true;
    lastX = event.clientX;
    lastY = event.clientY;
    try { container.setPointerCapture(event.pointerId); } catch {}
  }
  function onPointerMove(event) {
    if (!dragging) return;
    const dx = event.clientX - lastX;
    const dy = event.clientY - lastY;
    lastX = event.clientX;
    lastY = event.clientY;
    rotateBy(dx * 0.006, dy * 0.005);
  }
  function onPointerUp(event) {
    dragging = false;
    try { container.releasePointerCapture(event.pointerId); } catch {}
  }
  function onWheel(event) {
    event.preventDefault();
    zoomBy(event.deltaY > 0 ? 1.09 : 0.92);
  }
  container.addEventListener("pointerdown", onPointerDown);
  container.addEventListener("pointermove", onPointerMove);
  container.addEventListener("pointerup", onPointerUp);
  container.addEventListener("pointercancel", onPointerUp);
  container.addEventListener("wheel", onWheel, { passive: false });
  container.addEventListener("dblclick", resetView);

  const resizeObserver = typeof ResizeObserver === "function" ? new ResizeObserver(resize) : null;
  if (resizeObserver) resizeObserver.observe(container);
  else window.addEventListener("resize", resize);

  const startedAt = performance.now();
  let animationId = 0;
  let disposed = false;
  let pulseEnergy = 0;

  function pulse(amount = 0.7) {
    pulseEnergy = Math.min(1.8, pulseEnergy + amount);
    needsRender = true;
  }

  function draw(t) {
    if (!reducedMotion) {
      orbGroup.rotation.y += 0.0035;
      orbGroup.rotation.x += 0.0011;
      outerShell.rotation.y += 0.0011;
      outerShell.rotation.x = Math.sin(t * 0.07) * 0.04;
      shell2.rotation.y -= 0.0007;
      shell2.rotation.z = Math.sin(t * 0.1) * 0.02;
      innerCore.rotation.y -= 0.005;
      innerCore.rotation.z += 0.002;
      orbitGroup.rotation.y += 0.004;
      icoWire.rotation.x += 0.008;
      icoWire.rotation.y += 0.011;
      dust.rotation.y += 0.00025;
    }
    pulseEnergy *= 0.94;
    const pulse = reducedMotion ? 0 : pulseEnergy;
    const surge = Math.pow(Math.max(0, Math.sin(t * 0.45)), 5) + pulse * 0.55;
    coreSphere.scale.setScalar(1 + surge * 0.35 + Math.sin(t * 4) * 0.03);
    coreMaterial.opacity = 0.16 + surge * 0.25;
    glowSphere.scale.setScalar(1 + surge * 0.5);
    glowMaterial.opacity = 0.04 + surge * 0.08;
    for (const sprite of textSprites) {
      const data = sprite.userData;
      if (!reducedMotion) data.theta += data.speed;
      sprite.position.set(data.radius * Math.sin(data.phi) * Math.cos(data.theta), data.radius * Math.cos(data.phi), data.radius * Math.sin(data.phi) * Math.sin(data.theta));
    }
    scanRing1.position.y = Math.sin(t * 0.35) * R1;
    const chord1 = Math.sqrt(Math.max(0.01, R1 * R1 - scanRing1.position.y * scanRing1.position.y)) / R1;
    scanRing1.scale.set(chord1, chord1, 1);
    scanRing1.material.opacity = 0.14 + Math.abs(Math.sin(t * 0.35)) * 0.1;
    scanRing2.position.y = Math.sin(t * 0.5 + 1) * R3;
    const chord2 = Math.sqrt(Math.max(0.01, R3 * R3 - scanRing2.position.y * scanRing2.position.y)) / R3;
    scanRing2.scale.set(chord2, chord2, 1);
    scanRing2.material.opacity = 0.1 + Math.abs(Math.sin(t * 0.5 + 1)) * 0.08;
    bloom.strength = 1.22 + Math.sin(t * 0.7) * 0.18 + pulse * 0.4;
    if (chromaticPass.uniforms && chromaticPass.uniforms.uTime) chromaticPass.uniforms.uTime.value = t;
    composer.render();
  }

  function animate() {
    if (disposed) return;
    animationId = requestAnimationFrame(animate);
    if (document.hidden) return;
    if (reducedMotion) {
      if (!needsRender) return;
      needsRender = false;
      draw(0);
      return;
    }
    draw((performance.now() - startedAt) / 1000);
  }

  const onMotionChange = () => {
    reducedMotion = motionQuery.matches;
    needsRender = true;
  };
  if (typeof motionQuery.addEventListener === "function") motionQuery.addEventListener("change", onMotionChange);

  resize();
  animate();

  return {
    rotateBy,
    zoomBy,
    resetView,
    pulse,
    dispose() {
      disposed = true;
      cancelAnimationFrame(animationId);
      if (resizeObserver) resizeObserver.disconnect();
      else window.removeEventListener("resize", resize);
      container.removeEventListener("pointerdown", onPointerDown);
      container.removeEventListener("pointermove", onPointerMove);
      container.removeEventListener("pointerup", onPointerUp);
      container.removeEventListener("pointercancel", onPointerUp);
      container.removeEventListener("wheel", onWheel);
      container.removeEventListener("dblclick", resetView);
      if (typeof motionQuery.removeEventListener === "function") motionQuery.removeEventListener("change", onMotionChange);
      scene.traverse((object) => {
        if (object.geometry) object.geometry.dispose();
        const materials = Array.isArray(object.material) ? object.material : (object.material ? [object.material] : []);
        for (const material of materials) {
          if (material.map) material.map.dispose();
          material.dispose();
        }
      });
      if (typeof composer.dispose === "function") composer.dispose();
      renderer.dispose();
      renderer.domElement.remove();
    },
  };
}

function ensureJarvisCenterOrb() {
  if (jarvisCenterOrbApi) return Promise.resolve(jarvisCenterOrbApi);
  if (!jarvisCenterOrb) return Promise.resolve(null);
  if (!jarvisCenterOrbPromise) {
    jarvisCenterOrbPromise = createJarvisOrb(jarvisCenterOrb)
      .then((api) => {
        jarvisCenterOrbApi = api;
        core.classList.add("jarvis-center-active");
        window.dispatchEvent(new Event("jarvis:orb-ready"));
        return api;
      })
      .catch((error) => {
        console.warn("No se pudo cargar el núcleo JARVIS del centro; se conserva la animación 2D.", error);
        jarvisCenterOrbPromise = null;
        return null;
      });
  }
  return jarvisCenterOrbPromise;
}

async function createJarvisHandLandmarker() {
  const vision = await import(JARVIS_BUNDLE_URL);
  const fileset = await vision.FilesetResolver.forVisionTasks(JARVIS_WASM_URL);
  const options = {
    baseOptions: { modelAssetPath: JARVIS_MODEL_URL, delegate: "GPU" },
    runningMode: "VIDEO",
    numHands: 2,
    minHandDetectionConfidence: 0.6,
    minHandPresenceConfidence: 0.6,
    minTrackingConfidence: 0.6,
  };
  try {
    return await vision.HandLandmarker.createFromOptions(fileset, options);
  } catch {
    options.baseOptions.delegate = "CPU";
    return vision.HandLandmarker.createFromOptions(fileset, options);
  }
}

function createJarvisGestureProcessor(orbApi, onSignal) {
  const PINCH_ON = 0.32;
  const PINCH_OFF = 0.46;
  const TAP_MIN_MS = 90;
  const TAP_MAX_MS = 420;
  const TAP_TRAVEL = 0.035;
  const states = new Map();
  let mode = "idle";
  let gesture = null;
  let previousGrab = null;
  let previousDistance = null;
  let previousAnchors = new Map();
  let cooldownUntil = 0;
  let lastSignalAt = 0;

  return {
    update(result) {
      const landmarks = result?.landmarks || [];
      const handedness = result?.handedness || [];
      const seen = new Set();
      const pinched = [];

      landmarks.forEach((landmarksForHand, index) => {
        let label = handedness[index]?.[0]?.categoryName || `hand-${index}`;
        if (seen.has(label)) label = `${label}-${index}`;
        seen.add(label);
        const wrist = landmarksForHand[0];
        const thumbTip = landmarksForHand[4];
        const indexTip = landmarksForHand[8];
        const middleMcp = landmarksForHand[9];
        if (!wrist || !thumbTip || !indexTip || !middleMcp) return;
        const handScale = distance2d(wrist, middleMcp);
        if (handScale < 1e-6) return;
        const pinchRatio = distance2d(thumbTip, indexTip) / handScale;
        let state = states.get(label);
        if (!state) {
          state = {
            pinching: false,
            grab: { x: 1 - (thumbTip.x + indexTip.x) / 2, y: (thumbTip.y + indexTip.y) / 2 },
            anchor: { x: 1 - wrist.x, y: wrist.y },
          };
          states.set(label, state);
        }
        const wasPinching = state.pinching;
        if (state.pinching && pinchRatio > PINCH_OFF) state.pinching = false;
        else if (!state.pinching && pinchRatio < PINCH_ON) state.pinching = true;
        if (!wasPinching && state.pinching) orbApi?.pulse?.(0.45);
        const rawGrab = { x: 1 - (thumbTip.x + indexTip.x) / 2, y: (thumbTip.y + indexTip.y) / 2 };
        state.grab.x += (rawGrab.x - state.grab.x) * 0.45;
        state.grab.y += (rawGrab.y - state.grab.y) * 0.45;
        const rawAnchor = { x: 1 - wrist.x, y: wrist.y };
        state.anchor.x += (rawAnchor.x - state.anchor.x) * 0.45;
        state.anchor.y += (rawAnchor.y - state.anchor.y) * 0.45;
        if (state.pinching) pinched.push({ label, grab: state.grab, anchor: state.anchor });
      });

      for (const key of [...states.keys()]) {
        if (!seen.has(key)) states.delete(key);
      }

      const nextMode = pinched.length >= 2 ? "zoom" : pinched.length === 1 ? "spin" : "idle";
      const now = performance.now();

      if (mode === "idle" && nextMode !== "idle") {
        gesture = { startedAt: now, moved: false, travel: 0, maxPinched: pinched.length };
      } else if (gesture && nextMode !== "idle") {
        gesture.maxPinched = Math.max(gesture.maxPinched, pinched.length);
      }

      if (mode !== "idle" && nextMode === "idle") {
        const duration = gesture ? now - gesture.startedAt : 0;
        const stillVisible = gesture ? landmarks.length >= gesture.maxPinched : false;
        if (gesture && !gesture.moved && stillVisible && now >= cooldownUntil && duration >= TAP_MIN_MS && duration <= TAP_MAX_MS) {
          if (gesture.maxPinched >= 2) {
            if (toggleResearchMode()) {
              orbApi?.pulse?.(1.2);
              setJarvisStatus(`Investigación ${researchMode.checked ? "activada" : "desactivada"} con ambas manos.`);
              cooldownUntil = now + 1100;
            }
          } else {
            toggleVoiceOutput();
            orbApi?.pulse?.(1.2);
            setJarvisStatus(`Audio ${voiceEnabled ? "activado" : "desactivado"} con un toque de pinza.`);
            cooldownUntil = now + 1100;
          }
        }
        gesture = null;
      }

      if (mode !== nextMode) {
        previousGrab = null;
        previousDistance = null;
        previousAnchors = new Map();
        mode = nextMode;
      }

      // El toque se mide con la muñeca, no con el punto de pinza: al cerrar
      // los dedos ese punto se mueve y cancelaría un toque válido.
      if (gesture) {
        const present = new Set();
        let travel = 0;
        for (const hand of pinched) {
          present.add(hand.label);
          const previousAnchor = previousAnchors.get(hand.label);
          if (previousAnchor) travel += distance2d(previousAnchor, hand.anchor);
          previousAnchors.set(hand.label, { ...hand.anchor });
        }
        for (const key of [...previousAnchors.keys()]) {
          if (!present.has(key)) previousAnchors.delete(key);
        }
        gesture.travel += travel;
        if (gesture.travel > TAP_TRAVEL) gesture.moved = true;
      }

      if (mode === "spin" && pinched[0]) {
        if (previousGrab) {
          const dx = pinched[0].grab.x - previousGrab.x;
          const dy = pinched[0].grab.y - previousGrab.y;
          orbApi?.rotateBy(dx * 3.2, dy * 3.2);
        }
        previousGrab = { ...pinched[0].grab };
      } else if (mode === "zoom" && pinched.length >= 2) {
        const distance = distance2d(pinched[0].grab, pinched[1].grab);
        if (previousDistance && distance > 1e-4) {
          orbApi?.zoomBy(clampNumber(previousDistance / distance, 0.92, 1.09));
        }
        previousDistance = distance;
      }

      if (now - lastSignalAt > 120) {
        lastSignalAt = now;
        onSignal?.({ hands: landmarks.length, pinched: pinched.length, mode });
      }
      return landmarks;
    },
  };
}

const JARVIS_HAND_CONNECTIONS = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20],
  [0, 17],
];

function syncJarvisCameraGeometry() {
  if (!jarvisVideo || !jarvisOverlay) return;
  if (!jarvisVideo.videoWidth || !jarvisVideo.videoHeight) return;
  if (jarvisOverlay.width === jarvisVideo.videoWidth && jarvisOverlay.height === jarvisVideo.videoHeight) return;
  jarvisOverlay.width = jarvisVideo.videoWidth;
  jarvisOverlay.height = jarvisVideo.videoHeight;
  if (jarvisCamera) jarvisCamera.style.aspectRatio = `${jarvisVideo.videoWidth} / ${jarvisVideo.videoHeight}`;
}

function drawJarvisOverlay(landmarks) {
  if (!jarvisOverlay) return;
  const ctx = jarvisOverlay.getContext("2d");
  if (!ctx) return;
  const { width, height } = jarvisOverlay;
  ctx.clearRect(0, 0, width, height);
  for (const hand of landmarks || []) {
    if (!hand || hand.length < 21) continue;
    const points = hand.map((point) => ({ x: (1 - point.x) * width, y: point.y * height }));
    const scale = distance2d(hand[0], hand[9]);
    const pinched = scale > 1e-6 && distance2d(hand[4], hand[8]) / scale < 0.32;

    ctx.save();
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.shadowColor = pinched ? "#7dd3fc" : "rgba(56, 189, 248, 0.75)";
    ctx.shadowBlur = pinched ? 12 : 6;
    ctx.strokeStyle = pinched ? "rgba(186, 230, 253, 0.95)" : "rgba(85, 217, 245, 0.72)";
    ctx.lineWidth = pinched ? 3 : 2.2;
    ctx.beginPath();
    for (const [from, to] of JARVIS_HAND_CONNECTIONS) {
      ctx.moveTo(points[from].x, points[from].y);
      ctx.lineTo(points[to].x, points[to].y);
    }
    ctx.stroke();

    if (pinched) {
      ctx.shadowBlur = 14;
      ctx.strokeStyle = "#e0f2fe";
      ctx.lineWidth = 3.4;
      ctx.beginPath();
      ctx.moveTo(points[4].x, points[4].y);
      ctx.lineTo(points[8].x, points[8].y);
      ctx.stroke();
    }

    ctx.shadowBlur = 0;
    ctx.fillStyle = pinched ? "#bae6fd" : "#9beaff";
    points.forEach((point, index) => {
      const fingertip = index === 4 || index === 8;
      ctx.beginPath();
      ctx.arc(point.x, point.y, fingertip ? (pinched ? 6 : 4.6) : 3.2, 0, Math.PI * 2);
      ctx.fill();
    });
    ctx.restore();
  }

  const face = jarvisFaceDetection;
  if (face && performance.now() - face.at < 2200) {
    const x = (1 - face.x - face.w) * width;
    const y = face.y * height;
    const w = face.w * width;
    const h = face.h * height;
    const color = face.recognized ? "#4ade80" : "#facc15";
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2.4;
    ctx.shadowColor = color;
    ctx.shadowBlur = 10;
    ctx.strokeRect(x, y, w, h);
    ctx.shadowBlur = 0;
    const label = face.recognized ? "TÚ" : "CARA";
    ctx.font = "600 16px monospace";
    const labelWidth = ctx.measureText(label).width + 12;
    const labelY = Math.max(0, y - 22);
    ctx.fillStyle = face.recognized ? "rgba(20, 83, 45, 0.88)" : "rgba(69, 26, 3, 0.88)";
    ctx.fillRect(x, labelY, labelWidth, 22);
    ctx.fillStyle = face.recognized ? "#bbf7d0" : "#fde68a";
    ctx.fillText(label, x + 6, labelY + 16);
    ctx.restore();
  }
}

function closeJarvisPanel() {
  jarvisGeneration += 1;
  const session = jarvisSession;
  jarvisSession = null;
  if (session) {
    session.disposed = true;
    if (session.loopId) cancelAnimationFrame(session.loopId);
    try { session.landmarker?.close(); } catch {}
    session.stream?.getTracks().forEach((track) => track.stop());
    // El núcleo del centro es compartido por la página: cerrar Gestos solo detiene cámara/modelo.
  }
  if (jarvisVideo) {
    jarvisVideo.pause();
    jarvisVideo.srcObject = null;
  }
  stopJarvisFaceRecognition({ silent: true });
  drawJarvisOverlay([]);
  if (jarvisPanel) jarvisPanel.hidden = true;
  if (jarvisFace) jarvisFace.hidden = true;
  jarvisStage?.classList.remove("gestures-open");
  setJarvisCameraVisible(false, { announce: false });
  setJarvisSignalVisible(false);
  if (gesturesButton) {
    gesturesButton.disabled = false;
    gesturesButton.setAttribute("aria-expanded", "false");
  }
  setJarvisStatus("Listo para activar la cámara.");
  gesturesButton?.focus({ preventScroll: true });
}

async function openJarvisPanel() {
  if (!jarvisPanel || !jarvisCenterOrb || !jarvisVideo || !gesturesButton) return;
  const generation = ++jarvisGeneration;
  const session = { orbApi: null, stream: null, landmarker: null, loopId: 0, disposed: false, phase: "orb" };
  jarvisSession = session;
  jarvisPanel.hidden = false;
  jarvisStage?.classList.add("gestures-open");
  setJarvisCameraVisible(false, { announce: false });
  setJarvisSignalVisible(true);
  if (jarvisFace) jarvisFace.hidden = false;
  setJarvisFaceStatus(jarvisFaceSamples.length ? "Rostro registrado." : "Sin registrar.");
  updateJarvisFaceUi();
  updateJarvisSignal({ hands: 0, pinched: 0 });
  if (jarvisSignalText) jarvisSignalText.textContent = "PREPARANDO CÁMARA OCULTA";
  gesturesButton.disabled = true;
  gesturesButton.setAttribute("aria-expanded", "true");
  setJarvisStatus("Preparando el núcleo…");
  // En móviles bajos el panel puede quedar bajo el pliegue: lo acercamos.
  requestAnimationFrame(() => {
    if (!jarvisPanel || jarvisPanel.hidden) return;
    const bounds = jarvisPanel.getBoundingClientRect();
    if (bounds.bottom > window.innerHeight + 1) {
      const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      jarvisPanel.scrollIntoView({ block: "nearest", behavior: reduceMotion ? "auto" : "smooth" });
    }
  });

  try {
    session.orbApi = await ensureJarvisCenterOrb();
    if (generation !== jarvisGeneration) return;
    session.phase = "camera";
    setJarvisStatus("Solicitando acceso a la cámara…");
    if (!navigator.mediaDevices?.getUserMedia) throw new Error("Este navegador no permite acceso a la cámara.");

    const stream = await navigator.mediaDevices.getUserMedia({
      video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: "user" },
      audio: false,
    });
    if (generation !== jarvisGeneration) {
      stream.getTracks().forEach((track) => track.stop());
      return;
    }
    session.stream = stream;
    jarvisVideo.srcObject = stream;
    await jarvisVideo.play();
    if (generation !== jarvisGeneration) return;

    session.phase = "model";
    setJarvisStatus("Cargando seguimiento de manos…");
    const landmarker = await createJarvisHandLandmarker();
    if (generation !== jarvisGeneration) {
      landmarker.close();
      return;
    }
    session.landmarker = landmarker;
    const processor = createJarvisGestureProcessor(session.orbApi, updateJarvisSignal);
    updateJarvisSignal({ hands: 0, pinched: 0 });
    let lastVideoTime = -1;
    let lastDetectAt = 0;
    const loop = (now) => {
      if (session.disposed || generation !== jarvisGeneration) return;
      session.loopId = requestAnimationFrame(loop);
      if (document.hidden || jarvisVideo.readyState < 2 || jarvisVideo.currentTime === lastVideoTime) return;
      // 30 fps bastan para gestos y reducen CPU/batería frente a 60 fps.
      if (now - lastDetectAt < 33) return;
      lastDetectAt = now;
      lastVideoTime = jarvisVideo.currentTime;
      try {
        const result = landmarker.detectForVideo(jarvisVideo, performance.now());
        syncJarvisCameraGeometry();
        drawJarvisOverlay(processor.update(result));
      } catch (error) {
        console.warn("No se pudo procesar un fotograma de gestos; se reintentará con el siguiente.", error);
      }
    };
    session.loopId = requestAnimationFrame(loop);
    session.phase = "ready";
    gesturesButton.disabled = false;
    setJarvisStatus("Gestos activos · cámara oculta.");
    setJarvisFaceStatus(jarvisFaceSamples.length ? "Rostro registrado · listo." : "Sin registrar.");
    updateJarvisFaceUi();
  } catch (error) {
    console.error("No se pudo iniciar el panel de gestos:", error);
    if (generation !== jarvisGeneration) return;
    session.stream?.getTracks().forEach((track) => track.stop());
    session.stream = null;
    try { session.landmarker?.close(); } catch {}
    session.landmarker = null;
    if (jarvisVideo) jarvisVideo.srcObject = null;
    stopJarvisFaceRecognition({ silent: true });
    setJarvisCameraVisible(false, { announce: false });
    setJarvisSignalVisible(false);
    if (jarvisFace) jarvisFace.hidden = true;
    gesturesButton.disabled = false;
    if (session.phase === "camera") {
      setJarvisStatus("No se pudo acceder a la cámara. Revisa el permiso del navegador.");
    } else if (session.phase === "model") {
      setJarvisStatus("No se pudo cargar el modelo de manos. Revisa la conexión e inténtalo de nuevo.");
    } else {
      setJarvisStatus(session.orbApi
        ? "Sin cámara o modelo de manos. El núcleo sigue con mouse, tacto o teclado."
        : "No se pudo iniciar el panel de gestos; Jarvis sigue funcionando.");
    }
  }
}

gesturesButton?.addEventListener("click", () => {
  if (jarvisSession) closeJarvisPanel();
  else void openJarvisPanel();
});
jarvisCloseButton?.addEventListener("click", closeJarvisPanel);
jarvisCameraToggle?.addEventListener("click", () => {
  setJarvisCameraVisible(!jarvisCamera?.classList.contains("is-visible"));
});
jarvisFaceEnroll?.addEventListener("click", () => {
  void enrollJarvisFace();
});
jarvisFaceToggle?.addEventListener("click", () => {
  if (jarvisFaceActive) stopJarvisFaceRecognition();
  else startJarvisFaceRecognition();
});
jarvisFaceForget?.addEventListener("click", () => {
  jarvisFaceSamples = [];
  try {
    localStorage.removeItem(JARVIS_FACE_STORAGE_KEY);
  } catch {}
  stopJarvisFaceRecognition({ silent: true });
  setJarvisFaceStatus("Rostro olvidado de este navegador.");
  updateJarvisFaceUi();
});
jarvisResetButton?.addEventListener("click", () => {
  const orbApi = jarvisSession?.orbApi || jarvisCenterOrbApi;
  if (!orbApi) return;
  orbApi.resetView();
  orbApi.pulse?.(0.5);
  setJarvisStatus("Vista del núcleo centrada.");
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape" && jarvisSession) {
    closeJarvisPanel();
    return;
  }
  const target = event.target;
  if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT" || target.isContentEditable)) return;
  if (event.ctrlKey || event.metaKey || event.altKey || event.repeat) return;
  if (event.key.toLowerCase() === "g") {
    if (jarvisSession) closeJarvisPanel();
    else void openJarvisPanel();
    return;
  }
  if (jarvisSession && event.key.toLowerCase() === "v") {
    setJarvisCameraVisible(!jarvisCamera?.classList.contains("is-visible"));
    return;
  }
  const orbApi = jarvisSession?.orbApi || jarvisCenterOrbApi;
  if (!orbApi) return;
  if (event.key === "r" || event.key === "R") orbApi.resetView();
  else if (event.key === "+" || event.key === "=") orbApi.zoomBy(0.88);
  else if (event.key === "-") orbApi.zoomBy(1.14);
});

void ensureJarvisCenterOrb();
restoreConversation();
void loadProfile();
void loadMemory();
void loadTemplates();
void loadMetrics();
