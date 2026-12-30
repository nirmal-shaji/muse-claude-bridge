"""Drives a running bridge over MCP the way Muse would. Uses real Claude runs."""
import asyncio
import json
import os
import sys

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from server import LAPTOP_NAME, PORT, TOKEN_FILE

URL = os.environ.get("MUSE_BRIDGE_URL", f"http://127.0.0.1:{PORT}/mcp")


async def call(session, name, **arguments):
    response = await session.call_tool(name, arguments)
    text = "\n".join(block.text for block in response.content)
    print(f"\n{name} error={response.is_error}\n{text[:1500]}")
    return response


async def finish(session, response):
    task = json.loads(response.content[0].text)
    while task["status"] == "running":
        task = json.loads((await call(session, "check_task", task_id=task["task_id"])).content[0].text)
    return task


async def main(workdir):
    async with httpx2.AsyncClient(timeout=5) as anonymous:
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            assert (await anonymous.post(URL, json={}, headers=headers)).status_code == 401
    headers = {"Authorization": f"Bearer {TOKEN_FILE.read_text().strip()}"}
    async with httpx2.AsyncClient(headers=headers, timeout=90) as http:
        async with streamable_http_client(URL, http_client=http) as streams:
            async with ClientSession(streams[0], streams[1]) as session:
                await session.initialize()
                tools = {tool.name: tool.description for tool in (await session.list_tools()).tools}
                print(tools)
                assert LAPTOP_NAME in tools["ask_claude"] and LAPTOP_NAME in tools["list_sessions"]
                await call(session, "list_sessions", limit=3)
                first = await finish(session, await call(
                    session, "ask_claude", cwd=workdir,
                    prompt="Run `hostname > proof.txt` in the shell, then tell me the file's content. The codeword is mango."))
                assert first["status"] == "done" and first["laptop"] == LAPTOP_NAME
                second = await finish(session, await call(
                    session, "ask_claude", session_id=first["session_id"], prompt="What was the codeword? One word."))
                assert "mango" in second["result"].lower() and second["session_id"] == first["session_id"]
                assert (await call(session, "ask_claude", prompt="hi", cwd="/nope")).is_error
                assert (await call(session, "check_task", task_id="zzz")).is_error
    print("\nPASS")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
