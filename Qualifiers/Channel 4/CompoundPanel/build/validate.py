#!/usr/bin/env python3
"""CompoundPanel validation server — validates 3 visual components and interlock state."""

import os
import hashlib
import hmac
import json
import http.server
import urllib.parse

SEED = os.environ.get('INSTANCE_SEED', 'test_default_seed')
DEFAULT_FLAG = 'L3m0n{eeb25137b39a774fbc86bff6d1a743ee}'
FLAG_PREFIX = os.environ.get('FLAG_PREFIX', 'L3m0n')
FLAG = os.environ.get('FLAG') or DEFAULT_FLAG

STATIONS = [
    {"name": "GRAND CENTRAL", "address": "89 E 42ND ST", "code": "GRA"},
    {"name": "PENN STATION", "address": "7TH AVE & W 32ND ST", "code": "PEN"},
    {"name": "UNION STATION", "address": "50 MASSACHUSETTS AVE", "code": "UNI"},
    {"name": "KINGS CROSS", "address": "EUSTON RD N1 9AL", "code": "KIN"},
    {"name": "GARE DU NORD", "address": "18 RUE DE DUNKERQUE", "code": "GAR"},
]


def derive(label, length=16):
    return hashlib.sha256(f"{SEED}:{label}".encode()).hexdigest()[:length]


def get_expected():
    board_digits = ''.join(str(int(c, 16) % 10) for c in derive('board', 8))
    gauge_val = int(derive('gauge', 1), 16) % 10
    station_idx = int(derive('station', 2), 16) % len(STATIONS)
    station_code = STATIONS[station_idx]["code"]
    return board_digits, str(gauge_val), station_code


EXPECTED_BOARD, EXPECTED_GAUGE, EXPECTED_STATION = get_expected()


class ValidateHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)

        if parsed.path.rstrip('/') not in ['/validate', '/api/validate']:
            self._json(404, {"error": "Not found"})
            return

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

        # Check interlock switch state first
        if switch in ['on', '1', 'true', 'engaged', 'active']:
            self._json(200, {
                "correct": False,
                "interlock_error": True,
                "message": "INTERLOCK ENGAGED: Optical trace filter switch must be toggled to OFF before authorization transmission."
            })
            return

        all_correct = (
            hmac.compare_digest(board, EXPECTED_BOARD)
            and hmac.compare_digest(gauge, EXPECTED_GAUGE)
            and hmac.compare_digest(station, EXPECTED_STATION)
        )

        if all_correct:
            self._json(200, {
                "correct": True,
                "flag": FLAG,
                "message": f"Correct! Your flag is: {FLAG}"
            })
        else:
            self._json(200, {
                "correct": False,
                "message": "Incorrect. Check the image again — one or more values are wrong."
            })

    def _json(self, status, data):
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

    def log_message(self, format, *args):
        print(f"[validate] {args[0]} {args[1]} {args[2]}")


def main():
    port = int(os.environ.get('VALIDATE_PORT', '5000'))
    server = http.server.HTTPServer(('127.0.0.1', port), ValidateHandler)
    print(f"[validate] Server running on 127.0.0.1:{port}")
    print(f"[validate] Expected: board={EXPECTED_BOARD} gauge={EXPECTED_GAUGE} station={EXPECTED_STATION}")
    server.serve_forever()


if __name__ == '__main__':
    main()
