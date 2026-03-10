"""AI client with Gemini primary and Groq fallback on quota errors."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator


class GeminiClient:
    SYSTEM_PROMPT = (
        "You are the Basecamp Operator — a concise, technically sharp AI assistant "
        "embedded in a terminal dashboard. Keep answers tight, accurate, and useful. "
        "Never invent or fabricate data such as weather, location, or sensor readings. "
        "Only state facts you are sure about. Be brief — every word counts."
    )

    def __init__(
        self,
        api_key: str,
        model: str = "gemini-2.0-flash",
        history_window: int = 10,
        system_prompt: str = "",
        groq_api_key: str = "",
        groq_model: str = "llama-3.1-8b-instant",
    ):
        self._api_key = api_key
        self._model_name = model
        self._history_window = history_window
        self._custom_prompt = system_prompt
        self._model = None
        self._chat = None

        # Groq fallback
        self._groq_api_key = groq_api_key
        self._groq_model = groq_model
        self._groq_client = None
        self._groq_history: list[dict] = []
        self._using_fallback = False
        self.switched_to_fallback = False  # set True on first auto-switch

    @property
    def _prompt(self) -> str:
        return self._custom_prompt or self.SYSTEM_PROMPT

    # ── Gemini ──────────────────────────────────────────────

    def _ensure_gemini(self):
        if self._model is not None:
            return
        import google.generativeai as genai

        genai.configure(api_key=self._api_key)
        self._model = genai.GenerativeModel(
            model_name=self._model_name,
            system_instruction=self._prompt,
        )
        self._chat = self._model.start_chat(history=[])

    async def _stream_gemini(self, user_input: str) -> AsyncGenerator[str, None]:
        self._ensure_gemini()
        response = await self._chat.send_message_async(user_input, stream=True)
        async for chunk in response:
            if chunk.text:
                yield chunk.text
        if len(self._chat.history) > self._history_window * 2:
            self._chat.history = self._chat.history[-(self._history_window * 2) :]

    # ── Groq ────────────────────────────────────────────────

    def _ensure_groq(self):
        if self._groq_client is not None:
            return
        try:
            from groq import Groq
        except ImportError:
            raise RuntimeError(
                "Groq fallback requires the groq package: pip install basecamp[groq]"
            )
        self._groq_client = Groq(api_key=self._groq_api_key)
        self._groq_history = []

    async def _stream_groq(self, user_input: str) -> AsyncGenerator[str, None]:
        self._ensure_groq()
        self._groq_history.append({"role": "user", "content": user_input})
        messages = [{"role": "system", "content": self._prompt}] + self._groq_history

        loop = asyncio.get_event_loop()
        stream = await loop.run_in_executor(
            None,
            lambda: self._groq_client.chat.completions.create(
                model=self._groq_model,
                messages=messages,
                stream=True,
            ),
        )

        full_reply = []
        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta.content:
                full_reply.append(delta.content)
                yield delta.content

        self._groq_history.append({"role": "assistant", "content": "".join(full_reply)})
        if len(self._groq_history) > self._history_window * 2:
            self._groq_history = self._groq_history[-(self._history_window * 2) :]

    # ── Public API ──────────────────────────────────────────

    async def stream_response(self, user_input: str) -> AsyncGenerator[str, None]:
        if self._using_fallback:
            async for tok in self._stream_groq(user_input):
                yield tok
            return

        try:
            async for tok in self._stream_gemini(user_input):
                yield tok
        except Exception as exc:
            err = str(exc).lower()
            if self._groq_api_key and ("429" in err or "quota" in err or "resource" in err):
                try:
                    self._using_fallback = True
                    self.switched_to_fallback = True
                    async for tok in self._stream_groq(user_input):
                        yield tok
                except RuntimeError as groq_err:
                    self._using_fallback = False
                    yield f"\n[Groq unavailable: {groq_err}]"
            else:
                raise

    def reset(self):
        """Start a new conversation."""
        if self._model is not None:
            self._chat = self._model.start_chat(history=[])
        self._groq_history = []
        self._using_fallback = False
