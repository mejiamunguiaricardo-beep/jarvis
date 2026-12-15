import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from .prompts import creator_answer, creator_instruction, is_creator_question


class OllamaChat:
    def __init__(self, base_url="http://localhost:11434", model="llama3.2:3b"):
        self.url = base_url.rstrip("/") + "/api/chat"
        self.model = model
        self.messages = [{"role": "system", "content":
                          "Eres un asistente de voz útil. Responde en español, de forma natural y breve."
                          + creator_instruction()}]

    def respond(self, text: str) -> str:
        if is_creator_question(text):
            return creator_answer()
        self.messages.append({"role": "user", "content": text})
        payload = json.dumps({"model": self.model, "messages": self.messages,
                              "stream": False}).encode()
        request = Request(self.url, data=payload,
                          headers={"Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=180) as response:
                answer = json.loads(response.read())["message"]["content"].strip()
        except (URLError, TimeoutError) as exc:
            self.messages.pop()
            raise RuntimeError(f"No pude conectar con Ollama en {self.url}: {exc}") from exc
        except (KeyError, json.JSONDecodeError) as exc:
            self.messages.pop()
            raise RuntimeError("Ollama devolvió una respuesta inesperada.") from exc
        self.messages.append({"role": "assistant", "content": answer})
        # Keep the session bounded while retaining its system prompt.
        if len(self.messages) > 21:
            self.messages = [self.messages[0], *self.messages[-20:]]
        return answer
