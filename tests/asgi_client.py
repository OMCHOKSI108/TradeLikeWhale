"""Exercise the ASGI app directly; no listening socket or background server."""

import asyncio

import httpx


class ASGIClient:
    def __init__(self, app):
        self.app = app
        self.headers = {}
        # Reusing one runner avoids closing an asyncio loop while AnyIO's
        # threadpool still owns request cleanup work (Python 3.14).
        self._runner = asyncio.Runner()

    def request(self, method, path, **kwargs):
        headers = {**self.headers, **kwargs.pop("headers", {})}

        async def send():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(self.app), base_url="http://test"
            ) as client:
                return await client.request(method, path, headers=headers, **kwargs)

        return self._runner.run(send())

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)

    def delete(self, path, **kwargs):
        return self.request("DELETE", path, **kwargs)
