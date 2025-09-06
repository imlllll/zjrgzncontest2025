import httpx
import json
from app.core.logger import logger
from app.core.config import Config


class OllamaClient:

    async def stream_generate(self, prompt: str, model: str = "mistral"):     
        url = f"{Config.OLLAMA_HOST}/api/generate"
        payload = {
            "model": model,
            "prompt": prompt,
            "stream": True
        }
        async with httpx.AsyncClient(timeout=None) as client:
            async with client.stream(
                "POST", 
                url, 
                json=payload
            ) as response:
                if response.status_code != 200:
                    body = await response.aread()
                    logger.error(f"Ollama error, please check if Ollama is running")
                async for line in response.aiter_lines():
                    if line:
                        data = json.loads(line)
                        yield data.get("response", "")

    def check_ollama_available(self):
        if not Config.OLLAMA_HOST:
            logger.error("Ollama host is not configured. Please set OLLAMA_HOST in your environment variables.")
            return False
        
        try:
            response = httpx.get(f"{Config.OLLAMA_HOST}/api/tags")
            if response.status_code == 200:
                return True
            else:
                logger.error(f"Ollama API returned status code {response.status_code}")
                return False
        except httpx.RequestError as e:
            logger.error(f"Request to Ollama failed: {e}")
            return False
