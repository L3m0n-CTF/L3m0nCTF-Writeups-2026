#!/usr/bin/env python3
"""Flappy Lemon live MITM proxy solver (mirrors the Burp Suite solve).

Run this proxy, open http://localhost:8888 in your browser, set
`tuneMhz = 1567; wasm.set_tune(1567);` in DevTools Console, and play!
  * S->C: replaces every enemy row in "spawn" with 16 (off-screen, ignored by
          wasm.spawn_row) while keeping len(spawn) identical so wasm.on_tick's
          hash chain stays valid.
  * At 250: with tuneMhz == 1567, cartridge.wasm sends the valid token over /ws
            and unlocks the 3x5 dot-matrix flag marquee broadcast.
"""
import asyncio, json, sys
from aiohttp import web, ClientSession, WSMsgType

UPSTREAM = (sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080").rstrip("/")
PORT     = int(sys.argv[2]) if len(sys.argv) > 2 else 8888

FONT = "75557 26227 71747 71717 55711 74717 74757 71111 75757 75717 75755 65656 74447 65556 74647 74644".split()
GLYPH = {tuple(int(c) for c in g): "0123456789abcdef"[i] for i, g in enumerate(FONT)}


def decode_marquee(columns):
    bits = [sum(1 << (r - 5) for r in col if 5 <= r <= 9) for col in columns]
    while bits and not bits[0]: bits.pop(0)
    out = ""
    for i in range(0, len(bits) - 2, 4):
        glyph = tuple(sum(((bits[i + c] >> r) & 1) << (2 - c) for c in range(3)) for r in range(5))
        if glyph in GLYPH: out += GLYPH[glyph]
    return out


async def proxy_http(request):
    body = await request.read()
    url = UPSTREAM + request.rel_url.path_qs
    async with request.app["http"].request(request.method, url, data=body or None) as resp:
        return web.Response(status=resp.status, body=await resp.read(), content_type=resp.content_type)


async def proxy_ws(request):
    client_ws = web.WebSocketResponse()
    await client_ws.prepare(request)
    ws_url = UPSTREAM.replace("http", "ws", 1) + request.rel_url.path_qs
    print(f"[*] player connected -> proxying {ws_url} (set tuneMhz = 1567; wasm.set_tune(1567) in Console!)")

    async with request.app["http"].ws_connect(ws_url) as server_ws:
        cols = []

        async def s2c():
            async for msg in server_ws:
                if msg.type != WSMsgType.TEXT:
                    continue
                f = json.loads(msg.data)
                t = f.get("t")
                if t == "hello":
                    print(f"[*] hello captured  seed={f['seed']}")
                elif t == "tick" and "spawn" in f:
                    n = len(f["spawn"])
                    f["spawn"] = [16] * n
                    if n >= 16:
                        print(f"[!] score {f['seq']:3d}: moved {n}-row SWARM off-screen to row 16")
                elif t == "ready":
                    print("[+] score 250 reached! waiting for cartridge.wasm WS token redeem...")
                elif t == "reject":
                    print(f"[-] {f.get('msg')}")
                elif t == "flag":
                    cols.append(f.get("spawn", []))
                elif t == "end" and cols:
                    print(f"[+] DECODED FLAG: L3MON{{{decode_marquee(cols)}}}")
                await client_ws.send_str(json.dumps(f))

        async def c2s():
            async for msg in client_ws:
                if msg.type == WSMsgType.TEXT:
                    f = json.loads(msg.data)
                    if f.get("t") == "redeem":
                        print(f"[+] forwarding WASM WS redeem token={f.get('token')}")
                    await server_ws.send_str(json.dumps(f))

        done, pending = await asyncio.wait(
            [asyncio.create_task(s2c()), asyncio.create_task(c2s())],
            return_when=asyncio.FIRST_COMPLETED,
        )
        for task in pending:
            task.cancel()

    print("[*] session closed")
    return client_ws


async def on_startup(app):
    app["http"] = ClientSession()


async def on_cleanup(app):
    await app["http"].close()


app = web.Application()
app.on_startup.append(on_startup)
app.on_cleanup.append(on_cleanup)
app.router.add_get("/ws", proxy_ws)
app.router.add_route("*", "/{path:.*}", proxy_http)

if __name__ == "__main__":
    print(f"[*] Flappy Lemon MITM proxy listening on http://localhost:{PORT} -> {UPSTREAM}")
    print(f"[*] Open http://localhost:{PORT}, run `tuneMhz = 1567; wasm.set_tune(1567)` in Console, and play!")
    web.run_app(app, host="127.0.0.1", port=PORT, print=None)
