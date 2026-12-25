#!/usr/bin/env python3
"""
Solution script for Inspect Me.
Extracts the debug token from app.js and decodes the Base64 flag.
"""
import base64
import os
import re

app_js = os.path.join(os.path.dirname(__file__), "app.js")

with open(app_js, "r", encoding="utf-8") as f:
    content = f.read()

m = re.search(r'_dbgToken\s*=\s*["\']([^"\']+)["\']', content)
if m:
    b64_token = m.group(1)
    flag = base64.b64decode(b64_token).decode("utf-8")
    print(f"[+] Flag: {flag}")
else:
    print("[-] Token not found in app.js")
