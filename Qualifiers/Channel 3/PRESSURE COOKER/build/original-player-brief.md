# PRESSURE COOKER

**Category:** Miscellaneous / Forensics  
**Flag format:** `L3m0n{...}`  

---

## Incident Brief

`03:14 UTC — Forensic Evidence Triage (Node ID: INF-8821)`

During a routine security audit of an automated ingestion host, an endpoint alert triggered on an anomalous archiving process. A staging daemon had been repeatedly packaging, unpacking, and transforming data partitions into strange directory structures.

The initial triage report from the forensic response team notes:

> *"The recovered container `pressure.zip` looks relatively small at first glance, but automated ingestion workers reported compounding expansion loops and stopped processing. The internal tree is cluttered with realistic telemetry, system logs, cache dumps, and nested staging artifacts.*
>
> *Whoever designed this pipeline built it like a pressure vessel: unpacking it blindly into an unconstrained environment is reckless. Furthermore, superficial inspection suggests the pipeline is multi-stage, with each stage handing off state downstream.*
> 
> *Do not unpack everything blindly. Inspect the container, understand how stages are linked, and determine what is hidden at the end of the chain."*

Your task is to analyze `pressure.zip`, follow the chain safely, and recover the concealed artifact.

---

## Files

- `pressure.zip` — The recovered evidence archive.

---

## Flag Format

```
L3m0n{...}
```

---

## Suggested Tools

- **Python 3** (`zipfile`, `io.BytesIO`)
- `zipinfo` / `unzip -l`
- `7-Zip` (`7z l`)
- `file`
- `strings`
- Hex editor (e.g. `xxd`, `hexdump`, ImHex)

---

## Rules & Advisory

- No network access is required. Everything is self-contained.
- Do NOT perform blind recursive extraction across your entire filesystem.
- Track your depth and handle archives safely.
