import asyncio
import os
import ssl
import time
from typing import Any

import httpx

from host import ChatHost  # host.py גם טוען את קובץ ה-.env

API_URL = "https://generativelanguage.googleapis.com/v1beta"
MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash")
MAX_STEPS = 15
MAX_ATTEMPTS = 4


def create_ssl_context() -> ssl.SSLContext:
    """Use the operating system certificates, so it also works behind a filter."""
    context = ssl.create_default_context()
    context.verify_flags &= ~ssl.VERIFY_X509_STRICT
    return context


class GeminiChatHost(ChatHost):
    """Same host, same MCP servers. Only the LLM is different."""

    def __init__(self):
        super().__init__()
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY is missing in the .env file")

        self.gemini = httpx.Client(
            headers={"x-goog-api-key": api_key},
            verify=create_ssl_context(),
            timeout=httpx.Timeout(90, connect=20),
        )

    def ask_gemini(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> dict[str, Any]:
        """Send the conversation and the tools to Gemini, return its message."""
        response = self.post_with_retry({"contents": messages, "tools": [{"functionDeclarations": tools}]})
        if response.status_code == 404:
            raise RuntimeError(f"Model '{MODEL}' was not found. Available: {self.list_flash_models()}")
        if response.is_error:
            raise RuntimeError(f"Gemini error {response.status_code}: {response.text}")

        candidates = response.json().get("candidates", [])
        message = candidates[0].get("content", {}) if candidates else {}
        if not message.get("parts"):
            raise RuntimeError(f"Gemini returned an empty answer: {response.text}")
        return message

    def post_with_retry(self, body: dict[str, Any]) -> httpx.Response:
        """Try again when Gemini is slow, busy or unreachable."""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            print(f"Waiting for Gemini... (attempt {attempt})", flush=True)
            last_attempt = attempt == MAX_ATTEMPTS
            try:
                response = self.gemini.post(f"{API_URL}/models/{MODEL}:generateContent", json=body)
                if response.status_code not in (429, 500, 503, 504) or last_attempt:
                    return response
                print(f"Gemini is busy ({response.status_code})", flush=True)
            except httpx.TransportError as e:
                if last_attempt:
                    raise RuntimeError(f"Gemini did not answer: {e}") from e
                print(f"Connection problem: {e}", flush=True)
            time.sleep(5 * attempt)

    def list_flash_models(self) -> list[str]:
        response = self.gemini.get(f"{API_URL}/models", params={"pageSize": 1000})
        names = [model["name"].removeprefix("models/") for model in response.json().get("models", [])]
        return [name for name in names if "flash" in name]

    async def process_query(self, query: str) -> str:
        """Process a query using Gemini and available tools"""
        messages = [{"role": "user", "parts": [{"text": query}]}]
        tools = [
            {
                "name": tool["name"],
                "description": tool["description"],
                "parametersJsonSchema": tool["input_schema"],
            }
            for tool in await self.get_available_tools()
        ]
        final_text = []

        for _ in range(MAX_STEPS):
            message = self.ask_gemini(messages, tools)
            messages.append(message)
            tool_results = []

            for part in message["parts"]:
                if part.get("text") and not part.get("thought"):
                    final_text.append(part["text"])

                if "functionCall" not in part:
                    continue

                call = part["functionCall"]
                tool_name = call["name"]
                tool_args = call.get("args", {})
                if tool_name not in self.tool_clients:
                    raise RuntimeError(f"Unknown tool requested by model: {tool_name}")

                print(f"Running {tool_name} {tool_args}", flush=True)
                client, original_tool_name = self.tool_clients[tool_name]
                result = await client.session.call_tool(original_tool_name, tool_args)
                final_text.append(f"[Calling tool {tool_name} with args {tool_args}]")

                text = "\n".join(item.text for item in result.content if item.type == "text")
                function_response = {"name": tool_name, "response": {"result": text}}
                if "id" in call:
                    function_response["id"] = call["id"]
                tool_results.append({"functionResponse": function_response})

            if not tool_results:
                return "\n".join(final_text)

            messages.append({"role": "user", "parts": tool_results})

        final_text.append("Stopped: too many tool calls.")
        return "\n".join(final_text)

    async def cleanup(self):
        self.gemini.close()
        await super().cleanup()


async def main():
    host = GeminiChatHost()
    try:
        await host.chat_loop()
    finally:
        await host.cleanup()


if __name__ == "__main__":
    asyncio.run(main())