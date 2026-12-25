# CTF Writeup: DEADLOCK: The Final Approach

| Challenge | DEADLOCK: The Final Approach |
|---|---|
| **Category** | OSINT / Aviation Geolocation |
| **Difficulty** | Hard |
| **Artifact** | `flights_collide.png` |
| **Flag** | `L3m0n{24062026_AMD_AI2493_6E5160_1830}` |

---

## 1. Executive Summary

Competitors are provided an un-geotagged photograph (`flights_collide.png`) showing two commercial aircraft in close ground proximity at an airport, with an Air India jet facing another aircraft on a taxiway.

The challenge objective is to reconstruct the complete verifiable timeline:
- **Date (`DDMMYYYY`)**
- **Airport IATA code (`IATA`)**
- **First Aircraft Flight Number (`FLIGHT1`)**
- **Second Aircraft Flight Number (`FLIGHT2`)**
- **Time in 24-hour HHMM format (`HHMM`)**

Flag format: `L3m0n{DDMMYYYY_IATA_FLIGHT1_FLIGHT2_HHMM}`

---

## 2. Visual Analysis & Clues

Inspecting `flights_collide.png`:
1. **Aircraft Liveries & Types:**
   - Foreground: An Air India aircraft tail fin bearing the Hindi text "एयर इंडिया" and red swan/sun logo.
   - Middleground: An Air India narrow-body aircraft (Airbus A320 series) with red belly and tail emblem.
   - Background: Multiple aircraft parked on aprons/hangars, including IndiGo aircraft with dark blue tails and business/corporate jets.
2. **Context:**
   - Two Indian air carriers encountering each other on an active runway/taxiway.
   - The scene represents an averted ground collision (near miss) under DGCA investigation.

---

## 3. Open-Source Intelligence (OSINT) Correlation

### Step 1: News Query
Searching for Indian aviation ground proximity incidents:
`"Air India" "IndiGo" face to face taxiway airport incident`

Results highlight a major incident at **Sardar Vallabhbhai Patel International Airport** in **Ahmedabad (IATA: AMD)**:
- **Date:** Wednesday, **June 24, 2026** $\to$ `24062026`
- **Location:** Sardar Vallabhbhai Patel International Airport, Ahmedabad $\to$ `AMD`
- **Aircraft 1:** Air India flight **AI 2493** (Airbus A320 arriving from Mumbai BOM to Ahmedabad AMD)
- **Aircraft 2:** IndiGo flight **6E 5160** (Airbus A320 preparing for departure from Ahmedabad AMD to Mumbai BOM)
- **Incident Time:** Approximately **6:30 PM IST** (18:30 hrs) $\to$ `1830`

### Step 2: Ground Movement Breakdown
1. Air India Flight AI 2493 landed on Runway 23 and vacated via Taxiway "C".
2. Cleared to taxi via Taxiways "P" and "G" to the apron, the crew inadvertently missed the turn into Taxiway "G" and continued down active Taxiway "P".
3. Outbound IndiGo Flight 6E 5160 was taxiing out on Taxiway "P".
4. Both aircraft came to a halt approximately 200 metres apart, averting a collision.
5. The Air India plane was subsequently towed away, and IndiGo 6E 5160 departed.

---

## 4. Flag Formulation

Applying the required format: `L3m0n{DDMMYYYY_IATA_FLIGHT1_FLIGHT2_HHMM}`

- `DDMMYYYY`: `24062026` (June 24, 2026)
- `IATA`: `AMD` (Ahmedabad Airport)
- `FLIGHT1`: `AI2493`
- `FLIGHT2`: `6E5160`
- `HHMM`: `1830` (6:30 PM)

**Final Flag:**
`L3m0n{24062026_AMD_AI2493_6E5160_1830}`

## Solver

- [solve.py](solve.py)
