import React from "react";
import ReactDOM from "react-dom/client";
import "./style.css";

type Message = { role: "user" | "assistant"; content: string };

async function postJson(path: string, body: unknown) {
  const response = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const result = await response.json();
  if (!response.ok) throw new Error(result.error || "Ocurrió un error.");
  return result;
}

function JarvisApp() {
  const [messages, setMessages] = React.useState<Message[]>([]);
  const [draft, setDraft] = React.useState("");
  const [status, setStatus] = React.useState<"idle" | "recording" | "thinking" | "speaking">("idle");
  const [error, setError] = React.useState("");
  const [voiceEnabled, setVoiceEnabled] = React.useState(true);
  const recorder = React.useRef<MediaRecorder | null>(null);
  const chunks = React.useRef<Blob[]>([]);
  const messagesEnd = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    messagesEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const speak = async (text: string) => {
    if (!voiceEnabled) return;
    setStatus("speaking");
    try {
      await postJson("/api/speak", { text });
    } catch (err) {
      setError(err instanceof Error ? err.message : "No pude reproducir la voz.");
    } finally {
      setStatus("idle");
    }
  };

  const send = async (rawText: string) => {
    const text = rawText.trim();
    if (!text) return;
    setError("");
    setDraft("");
    const nextMessages: Message[] = [...messages, { role: "user", content: text }];
    setMessages(nextMessages);
    setStatus("thinking");
    try {
      const result = await postJson("/api/chat", { messages: nextMessages });
      const updated = [...nextMessages, { role: "assistant" as const, content: result.answer }];
      setMessages(updated);
      setStatus("idle");
      await speak(result.answer);
    } catch (err) {
      setStatus("idle");
      setError(err instanceof Error ? err.message : "Ollama no pudo responder.");
    }
  };

  const startRecording = async () => {
    setError("");
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunks.current = [];
      const mediaRecorder = new MediaRecorder(stream);
      recorder.current = mediaRecorder;
      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size) chunks.current.push(event.data);
      };
      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());
        const audio = new Blob(chunks.current, { type: mediaRecorder.mimeType || "audio/webm" });
        if (!audio.size) {
          setStatus("idle");
          setError("No se capturó audio. Intenta otra vez.");
          return;
        }
        setStatus("thinking");
        try {
          const dataUrl = await new Promise<string>((resolve, reject) => {
            const reader = new FileReader();
            reader.onload = () => resolve(String(reader.result));
            reader.onerror = () => reject(new Error("No pude leer la grabación."));
            reader.readAsDataURL(audio);
          });
          const encoded = dataUrl.split(",", 2)[1];
          const result = await postJson("/api/transcribe", { audio: encoded, mime: audio.type });
          setStatus("idle");
          if (!result.text?.trim()) {
            setError("No entendí lo que dijiste. Intenta otra vez.");
            return;
          }
          await send(result.text);
        } catch (err) {
          setStatus("idle");
          setError(err instanceof Error ? err.message : "Falló la transcripción.");
        }
      };
      mediaRecorder.start();
      setStatus("recording");
    } catch {
      setStatus("idle");
      setError("No pude acceder al micrófono. Revisa los permisos del navegador.");
    }
  };

  const stopRecording = () => {
    if (recorder.current?.state === "recording") {
      recorder.current.stop();
      setStatus("thinking");
    }
  };

  const label = status === "recording" ? "TE ESCUCHO" : status === "thinking" ? "PENSANDO" : status === "speaking" ? "HABLANDO" : "LISTO";
  const busy = status === "thinking" || status === "speaking";

  return (
    <main className="shell">
      <header>
        <div className="brand-mark">J</div>
        <div><p className="eyebrow">ASISTENTE LOCAL</p><h1>JARVIS</h1></div>
        <span className="connection live">OLLAMA</span>
      </header>
      <section className={`core ${status !== "idle" ? "active" : ""} ${status === "speaking" ? "speaking" : ""} ${status === "recording" ? "listening" : ""}`} aria-label={`Jarvis: ${label.toLowerCase()}`}>
        <div className="orbit orbit-one"/><div className="orbit orbit-two"/><div className="core-glow"/><div className="core-center"><span>J</span></div>
      </section>
      <p className="state">{label}</p>
      <p className="hint">Habla con el micrófono o escribe tu pregunta. El modelo corre en tu laptop con Ollama.</p>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="controls">
        {status === "recording" ? <button className="primary stop" onClick={stopRecording}>Terminar grabación</button> : <button className="primary" disabled={busy} onClick={startRecording}>{busy ? "Procesando…" : "Hablar"}</button>}
        <button className="secondary" onClick={() => setVoiceEnabled(!voiceEnabled)}>{voiceEnabled ? "Silenciar voz" : "Activar voz"}</button>
      </div>
      <section className="transcript">
        <div className="transcript-title"><span>CONVERSACIÓN</span><span>{messages.length ? `${messages.length} mensajes` : "Aún vacía"}</span></div>
        {messages.length ? <ul>{messages.map((message, index) => <li key={`${index}-${message.role}`} className={message.role}><b>{message.role === "assistant" ? "JARVIS" : "TÚ"}</b><span>{message.content}</span></li>)}</ul> : <p className="empty">Tus mensajes solo se mantienen mientras esta página está abierta.</p>}
        <div ref={messagesEnd}/>
      </section>
      <form className="composer" onSubmit={(event) => { event.preventDefault(); void send(draft); }}>
        <input value={draft} onChange={(event) => setDraft(event.target.value)} placeholder="Escribe aquí…" disabled={busy || status === "recording"} aria-label="Escribe tu mensaje" />
        <button type="submit" disabled={!draft.trim() || busy || status === "recording"}>Enviar</button>
      </form>
      <footer>Audio y conversación procesados localmente · Ollama + Faster-Whisper + espeak-ng</footer>
    </main>
  );
}

ReactDOM.createRoot(document.getElementById("root")!).render(<React.StrictMode><JarvisApp /></React.StrictMode>);
