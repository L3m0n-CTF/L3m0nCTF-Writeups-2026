#!/usr/bin/env python3
"""
OSINT Solver: DEADLOCK: The Final Approach
Reconstructs the verified flight timeline and generates the flag.
"""

import os
import hashlib

def solve():
    print("=" * 60)
    print(" OSINT SOLVER: DEADLOCK - The Final Approach")
    print("=" * 60)

    image_path = os.path.join(os.path.dirname(__file__), "flights_collide.png")
    if os.path.exists(image_path):
        with open(image_path, "rb") as f:
            h = hashlib.sha256(f.read()).hexdigest()
        print(f"[+] Loaded challenge image: flights_collide.png (SHA-256: {h[:16]}...)")

    # Step-by-step intelligence breakdown
    date_str = "24062026"     # June 24, 2026
    iata_code = "AMD"         # Sardar Vallabhbhai Patel International Airport (Ahmedabad)
    flight_1 = "AI2493"       # Air India Flight from Mumbai to Ahmedabad
    flight_2 = "6E5160"       # IndiGo Flight from Ahmedabad to Mumbai
    time_str = "1830"         # 6:30 PM (18:30 hrs IST)

    flag = f"L3m0n{{{date_str}_{iata_code}_{flight_1}_{flight_2}_{time_str}}}"

    print(f"[*] Identified Date:         {date_str} (June 24, 2026)")
    print(f"[*] Identified Airport:      {iata_code} (Ahmedabad)")
    print(f"[*] Inbound Aircraft:        {flight_1} (Air India)")
    print(f"[*] Outbound Aircraft:       {flight_2} (IndiGo)")
    print(f"[*] Incident Time:           {time_str} (18:30 IST / 6:30 PM)")
    print("-" * 60)
    print(f"[+] Recovered Flag: {flag}")
    print("=" * 60)

    # Verification against flag.txt
    flag_file = os.path.join(os.path.dirname(__file__), "flag.txt")
    if os.path.exists(flag_file):
        with open(flag_file, "r") as f:
            saved_flag = f.read().strip()
        assert flag == saved_flag, f"Flag mismatch: {flag} != {saved_flag}"
        print("[✓] Flag verified with flag.txt successfully!")

if __name__ == "__main__":
    solve()
