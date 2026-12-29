"""OpenAI-compatible remote inference adapter; credentials stay server-side."""
import os
import httpx

class RemoteBrain:
    def __init__(self, client=None):
        self.base=os.environ["NEXORA_PROVIDER_URL"].rstrip("/")
        if not self.base.startswith("https://"):
            raise ValueError("Remote provider must use HTTPS")
        self.key=os.environ["NEXORA_PROVIDER_KEY"]
        self.model=os.environ["NEXORA_PROVIDER_MODEL"]
        self.client=client
    async def reply(self,messages):
        async def send(client):
            response=await client.post(self.base+"/chat/completions",
                headers={"Authorization":"Bearer "+self.key},
                json={"model":self.model,"messages":messages},timeout=60)
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        if self.client is not None:
            return await send(self.client)
        async with httpx.AsyncClient() as client:
            return await send(client)
