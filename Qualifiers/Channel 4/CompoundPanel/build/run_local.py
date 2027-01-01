#!/usr/bin/env python3
"""Local development / standalone server for CompoundPanel challenge.
Runs image generation (A-F feeds with randomized target and active row)
and serves the web frontend + validation API on a single port.
"""

import os
import sys
import secrets
import json
import urllib.parse
import hmac
import http.server
import socketserver

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PUBLIC_DIR = os.path.join(BASE_DIR, 'public')

# Ensure environment
if 'OUTPUT_DIR' not in os.environ:
    os.environ['OUTPUT_DIR'] = PUBLIC_DIR
if 'INSTANCE_SEED' not in os.environ:
    os.environ['INSTANCE_SEED'] = secrets.token_hex(16)
if 'FLAG_PREFIX' not in os.environ:
    os.environ['FLAG_PREFIX'] = 'L3m0n'
if 'FLAG' not in os.environ:
    os.environ['FLAG'] = 'L3m0n{eeb25137b39a774fbc86bff6d1a743ee}'

# Import challenge modules
import render
import validate

class LocalChallengeHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=PUBLIC_DIR, **kwargs)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        
        # Handle validation endpoint (/api/validate or /validate)
        if parsed.path.rstrip('/') in ['/api/validate', '/validate']:
            params = urllib.parse.parse_qs(parsed.query)
            board = (params.get('board') or [None])[0]
            gauge = (params.get('gauge') or [None])[0]
            station = (params.get('station') or [None])[0]
            switch = (params.get('switch') or params.get('interlock') or ['off'])[0]

            if not board or not gauge or not station:
                self._json(400, {
                    "error": "Missing parameters. Usage: /validate?board=12345678&gauge=5&station=GRA&switch=off"
                })
                return

            board = board.strip()
            gauge = str(gauge).strip()
            station = station.strip().upper()
            switch = switch.strip().lower()

            # Check interlock switch state
            if switch in ['on', '1', 'true', 'engaged', 'active']:
                self._json(200, {
                    "correct": False,
                    "interlock_error": True,
                    "message": "INTERLOCK ENGAGED: Optical trace filter switch must be toggled to OFF before authorization transmission."
                })
                return

            all_correct = (
                hmac.compare_digest(board, render.board_digits)
                and hmac.compare_digest(gauge, str(render.gauge_val))
                and hmac.compare_digest(station, render.station_code)
            )

            if all_correct:
                self._json(200, {
                    "correct": True,
                    "flag": render.FLAG,
                    "message": f"Correct! Your flag is: {render.FLAG}"
                })
            else:
                self._json(200, {
                    "correct": False,
                    "message": "Incorrect. Check the image again — one or more values are wrong."
                })
            return

        # Security: block dotfiles like nginx does (handling URL-encoding)
        unquoted = urllib.parse.unquote(parsed.path)
        if '/.' in unquoted or unquoted.startswith('/.') or '/..' in unquoted:
            self.send_error(404, "File not found")
            return

        return super().do_GET()

    def _json(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        print(f"[server] {args[0]} {args[1]} {args[2]}")


def main():
    port = int(os.environ.get('PORT', 8000))
    
    print("=" * 65)
    print("  CompoundPanel Challenge — Local Server")
    print("=" * 65)
    print(f"[*] Instance Seed:    {render.SEED}")
    print(f"[*] Target Feed:      FEED {render.target_feed} (Slot {render.target_slot})")
    print(f"[*] Active Row:       Row {render.active_row} ({'Top' if render.active_row==0 else 'Middle' if render.active_row==1 else 'Bottom'})")
    print(f"[*] Expected Board:   {render.board_digits}")
    print(f"[*] Expected Gauge:   {render.gauge_val}")
    print(f"[*] Station:          {render.station} ({render.station_address})")
    print(f"[*] Expected Station: {render.station_code}")
    print(f"[*] Expected Flag:    {render.FLAG}")
    print("-" * 65)
    print("[*] Rendering 6 challenge feeds (feed_a.jpg - feed_f.jpg)...")
    
    os.makedirs(PUBLIC_DIR, exist_ok=True)
    feed_letters = ['a', 'b', 'c', 'd', 'e', 'f']
    for i, letter in enumerate(feed_letters):
        fpath = os.path.join(PUBLIC_DIR, f'feed_{letter}.jpg')
        if i == render.target_slot:
            render.render_target().save(fpath, 'JPEG', quality=82)
            print(f"    - [TARGET] Saved: feed_{letter}.jpg (Feed {letter.upper()})")
        else:
            dseed = render.derive(f'decoy_{i}_{letter}', 16)
            render.render_decoy(dseed).save(fpath, 'JPEG', quality=82)
            print(f"    - [DECOY]  Saved: feed_{letter}.jpg (Feed {letter.upper()})")

    comp_path = os.path.join(BASE_DIR, 'flags', '.components')
    os.makedirs(os.path.dirname(comp_path), exist_ok=True)
    with open(comp_path, 'w') as f:
        f.write(f"target_feed=FEED {render.target_feed}\n")
        f.write(f"active_row={render.active_row}\n")
        f.write(f"board_digits={render.board_digits}\n")
        f.write(f"gauge_val={render.gauge_val}\n")
        f.write(f"station={render.station}\n")
        f.write(f"station_address={render.station_address}\n")
        f.write(f"station_code={render.station_code}\n")
        f.write(f"FLAG={render.FLAG}\n")
    print(f"    - Saved: flags/.components")

    print("-" * 65)
    print(f"[+] Server listening at: http://localhost:{port}/")
    print(f"[+] Press Ctrl+C to stop the server.")
    print("=" * 65)

    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(('127.0.0.1', port), LocalChallengeHandler) as httpd:
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n[*] Server stopped.")


if __name__ == '__main__':
    main()
