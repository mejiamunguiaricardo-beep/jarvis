const messages = [];
let status = "idle";
let voiceEnabled = true;
let recorder = null;
let recordingChunks = [];
let fastModel = "qwen3:0.6b";
let researchModel = "qwen3.5:4b";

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
};

function syncModeChips() {
  if (modeChips.audio) modeChips.audio.classList.toggle("active", voiceEnabled);
  if (modeChips.brief) modeChips.brief.classList.toggle("active", !!briefMode?.checked);
  if (modeChips.research) modeChips.research.classList.toggle("active", !!researchMode?.checked);
  if (modeChips.document) modeChips.document.classList.toggle("active", !!documentMode?.checked);
  if (modeChips.agent) modeChips.agent.classList.toggle("active", !!agentMode?.checked);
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
}).catch(() => {});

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
  if (!reducedMotion) {
    const frame = (time) => {
      paint(time);
      requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
  }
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
  sendButton.disabled = !draft.value.trim() || draft.disabled;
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

function renderMessages() {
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
  const conversationBody = document.querySelector(".conversation-body");
  conversationBody.scrollTop = conversationBody.scrollHeight;
}

async function postJson(path, body) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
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
      body: JSON.stringify({ content: message.content, filename }),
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

async function streamChat(path, body, onDelta) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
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
  renderMessages();
  setStatus("thinking");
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
      });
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
        renderMessages();
      });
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
      });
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
    if (last?.role === "assistant" && !last.content) messages.pop();
    showError(error instanceof Error ? error.message : "Jarvis no pudo responder.");
    renderMessages();
  } finally {
    setStatus("idle");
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
  } else {
    researchMode.disabled = false;
    researchMode.checked = researchBeforeDocumentMode;
    briefMode.disabled = false;
    if (agentMode) agentMode.disabled = false;
  }
  syncComposerPlaceholder();
  syncModeChips();
});

researchMode?.addEventListener("change", syncModeChips);
briefMode.addEventListener("change", () => { syncComposerPlaceholder(); syncModeChips(); });
agentMode?.addEventListener("change", () => {
  if (agentMode.checked) {
    briefMode.checked = false;
  }
  syncComposerPlaceholder();
  syncModeChips();
});

clearChatButton.addEventListener("click", () => {
  messages.splice(0, messages.length);
  showError("");
  renderMessages();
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

voiceButton.addEventListener("click", () => {
  voiceEnabled = !voiceEnabled;
  syncVoiceButton();
  if (!voiceEnabled) {
    showError("");
  }
});

draft.addEventListener("input", () => {
  sendButton.disabled = !draft.value.trim() || draft.disabled;
});

composer.addEventListener("submit", (event) => {
  event.preventDefault();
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

clearProfileButton?.addEventListener("click", async () => {
  if (!window.confirm("¿Borrar todo tu perfil guardado localmente? Esto no borra .env, secretos ni conversaciones, solo .jarvis-profile.json.")) return;
  profileStatus.textContent = "Borrando…";
  try {
    await postJson("/api/profile", { clear: true });
    profileForm.reset();
    for (const field of profileForm.elements) {
      if (field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement) field.value = "";
    }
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
    await postJson("/api/profile", profile);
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

void loadProfile();
void loadMemory();
