"""
LLM Client - Multi-provider LLM interface supporting OpenAI, Anthropic, Google, Mistral, Local, and Custom.
"""

import json
import base64
from typing import Optional, Protocol
from abc import ABC, abstractmethod
from loguru import logger


class LLMClient(ABC):
    """Abstract LLM client interface."""

    @abstractmethod
    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        """
        Send messages to LLM and return response.
        
        Args:
            messages: List of {role, content} dicts
            screenshot_b64: Optional base64 screenshot for multimodal
            
        Returns:
            dict with "content" key containing response text
        """
        pass


def create_llm_client(config: dict) -> LLMClient:
    """Factory to create the appropriate LLM client from config."""
    provider = config.get("provider", "").upper()
    api_key = config.get("apiKey", "")
    model = config.get("model", "")
    base_url = config.get("baseUrl", "")
    
    if provider == "OPENAI":
        return OpenAIClient(api_key=api_key, model=model, base_url=base_url)
    elif provider == "ANTHROPIC":
        return AnthropicClient(api_key=api_key, model=model)
    elif provider == "GOOGLE":
        return GoogleClient(api_key=api_key, model=model)
    elif provider == "MISTRAL":
        return MistralClient(api_key=api_key, model=model)
    elif provider == "LOCAL":
        return LocalClient(model=model, base_url=base_url or "http://localhost:11434")
    elif provider == "CUSTOM":
        return OpenAIClient(api_key=api_key, model=model, base_url=base_url)
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


class OpenAIClient(LLMClient):
    """OpenAI / OpenAI-compatible client."""

    def __init__(self, api_key: str, model: str = "gpt-4o", base_url: str = ""):
        self.model = model
        try:
            from openai import AsyncOpenAI
            kwargs = {"api_key": api_key}
            if base_url:
                kwargs["base_url"] = base_url
            self.client = AsyncOpenAI(**kwargs)
        except ImportError:
            raise RuntimeError("openai package not installed")

    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        formatted_messages = []
        
        for msg in messages:
            if msg["role"] == "user" and screenshot_b64 and msg == messages[-1]:
                # Multimodal message with screenshot — use HIGH detail for accurate coordinate recognition
                content = [
                    {"type": "text", "text": msg["content"]},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{screenshot_b64}",
                            "detail": "high",
                        },
                    },
                ]
                formatted_messages.append({"role": "user", "content": content})
            else:
                formatted_messages.append(msg)

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted_messages,
            max_tokens=4096,
            temperature=0.2,
        )

        return {"content": response.choices[0].message.content or ""}


class AnthropicClient(LLMClient):
    """Anthropic Claude client."""

    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        self.model = model
        try:
            from anthropic import AsyncAnthropic
            self.client = AsyncAnthropic(api_key=api_key)
        except ImportError:
            raise RuntimeError("anthropic package not installed")

    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        # Separate system message
        system = ""
        chat_messages = []
        
        for msg in messages:
            if msg["role"] == "system":
                system = msg["content"]
            elif msg["role"] == "user" and screenshot_b64 and msg == messages[-1]:
                content = [
                    {"type": "text", "text": msg["content"]},
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": screenshot_b64,
                        },
                    },
                ]
                chat_messages.append({"role": "user", "content": content})
            else:
                chat_messages.append(msg)

        response = await self.client.messages.create(
            model=self.model,
            system=system,
            messages=chat_messages,
            max_tokens=4096,
            temperature=0.2,
        )

        content = ""
        for block in response.content:
            if hasattr(block, "text"):
                content += block.text

        return {"content": content}


class GoogleClient(LLMClient):
    """Google Gemini client."""

    def __init__(self, api_key: str, model: str = "gemini-2.5-flash"):
        self.model = model
        self.api_key = api_key
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            self.genai = genai
            self.gmodel = genai.GenerativeModel(model)
        except ImportError:
            raise RuntimeError("google-generativeai package not installed")

    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        import asyncio

        # Build proper multi-turn contents with roles for Gemini
        # Gemini expects: role="user" or role="model", with "parts" list
        contents = []
        system_text = ""
        for msg in messages:
            if msg["role"] == "system":
                system_text = msg["content"]
            elif msg["role"] == "user":
                contents.append({"role": "user", "parts": [msg["content"]]})
            elif msg["role"] == "assistant":
                contents.append({"role": "model", "parts": [msg["content"]]})

        # Prepend system prompt to first user message (Gemini has no system role)
        if system_text and contents and contents[0]["role"] == "user":
            contents[0]["parts"][0] = system_text + "\n\n" + contents[0]["parts"][0]

        # Ensure conversation alternates user/model (Gemini requires this)
        # Merge consecutive same-role messages
        merged = []
        for c in contents:
            if merged and merged[-1]["role"] == c["role"]:
                merged[-1]["parts"].extend(c["parts"])
            else:
                merged.append(c)
        contents = merged

        # Ensure conversation starts with user
        if contents and contents[0]["role"] != "user":
            contents.insert(0, {"role": "user", "parts": ["Continue."]})
        
        # Ensure conversation ends with user (Gemini requires last message to be user)
        if contents and contents[-1]["role"] != "user":
            contents.append({"role": "user", "parts": ["Continue with your next action."]})

        # Add screenshot to the last user message if available
        if screenshot_b64 and contents:
            img_bytes = base64.b64decode(screenshot_b64)
            # Find last user message
            for i in range(len(contents) - 1, -1, -1):
                if contents[i]["role"] == "user":
                    contents[i]["parts"].append({
                        "mime_type": "image/jpeg",
                        "data": img_bytes,
                    })
                    break

        try:
            response = await self.gmodel.generate_content_async(
                contents,
                generation_config={"temperature": 0.2, "max_output_tokens": 4096},
            )
            return {"content": response.text or ""}
        except Exception as e:
            # Fallback: try synchronous call in executor
            logger.warning(f"Async Gemini call failed, trying sync: {e}")
            try:
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(
                    None,
                    lambda: self.gmodel.generate_content(
                        contents,
                        generation_config={"temperature": 0.2, "max_output_tokens": 4096},
                    )
                )
                return {"content": response.text or ""}
            except Exception as e2:
                raise RuntimeError(f"Google Gemini API error: {e2}")


class MistralClient(LLMClient):
    """Mistral AI client using OpenAI-compatible API."""

    def __init__(self, api_key: str, model: str = "mistral-large-latest"):
        self.model = model
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(
                api_key=api_key,
                base_url="https://api.mistral.ai/v1",
            )
        except ImportError:
            raise RuntimeError("openai package not installed (used for Mistral)")

    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        # Mistral doesn't support vision yet in most models, skip screenshots
        formatted = [{"role": m["role"], "content": m["content"]} for m in messages]

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted,
            max_tokens=4096,
            temperature=0.2,
        )

        return {"content": response.choices[0].message.content or ""}


class LocalClient(LLMClient):
    """Local/Ollama client using OpenAI-compatible API."""

    def __init__(self, model: str = "llama3", base_url: str = "http://localhost:11434"):
        self.model = model
        self.base_url = base_url
        try:
            from openai import AsyncOpenAI
            self.client = AsyncOpenAI(
                api_key="ollama",
                base_url=f"{base_url}/v1",
            )
        except ImportError:
            raise RuntimeError("openai package not installed (used for local/Ollama)")

    async def chat(self, messages: list[dict], screenshot_b64: Optional[str] = None) -> dict:
        formatted = [{"role": m["role"], "content": m["content"]} for m in messages]

        response = await self.client.chat.completions.create(
            model=self.model,
            messages=formatted,
            max_tokens=4096,
            temperature=0.2,
        )

        return {"content": response.choices[0].message.content or ""}
