import requests
from config import SEARCHAPI_MCP_URL


class MCPClient:
    def __init__(self, server_url):
        self.server_url = server_url
        self._id = 1
        self._initialized = False

    def _next_id(self):
        current = self._id
        self._id += 1
        return current

    def _request(self, method, params=None, notify=False):
        payload = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            payload["params"] = params
        if not notify:
            payload["id"] = self._next_id()

        resp = requests.post(self.server_url, json=payload, timeout=15)
        resp.raise_for_status()
        if notify:
            return None

        data = resp.json()
        if "error" in data and data["error"]:
            raise RuntimeError(data["error"])
        return data.get("result")

    def initialize(self):
        if self._initialized:
            return True

        protocol_versions = ["2025-06-18", "2024-11-05"]
        last_error = None

        for version in protocol_versions:
            try:
                self._request(
                    "initialize",
                    {
                        "protocolVersion": version,
                        "clientInfo": {"name": "jarvis", "version": "1.0"},
                        "capabilities": {},
                    },
                )
                self._request("initialized", {}, notify=True)
                self._initialized = True
                return True
            except Exception as exc:
                last_error = exc
                continue

        if last_error:
            raise last_error
        return False

    def list_tools(self):
        self.initialize()
        return self._request("tools/list", {})

    def call_tool(self, name, arguments):
        self.initialize()
        return self._request("tools/call", {"name": name, "arguments": arguments})


_client = None


def get_mcp_client():
    global _client
    if _client is None:
        _client = MCPClient(SEARCHAPI_MCP_URL)
    return _client
