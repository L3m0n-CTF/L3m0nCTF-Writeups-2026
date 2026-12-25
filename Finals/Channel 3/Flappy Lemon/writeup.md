# Flappy Lemon — Official Writeup

**Category:** Misc (Web , Reverse Engineering)  
**Author:** `7hund3rb1z`  
**Flag Format:** `L3MON{<32_hex_chars>}`

---

## 1. Reconnaissance

Opening the web app presents a retro **L3MON Electronics** CRT TV:
* **CH 01:** Static noise (`NO SIGNAL`).
* **CH 02 (*LEMON POWER TIPS*):**
  * *"Rotten grapes are beamed in LIVE from the L3MON broadcast tower!"*
  * *"Every 50 points the tower sends a SWARM. Nobody survives one... the normal way."*
  * *"Reach 250 and the tower sends a reward, but only to a receiver it trusts."*
* **CH 04 (*HALL OF FAME*):** Top score is `250` (`1. 7hund3rb1z .... 250`).
* **CH 03 (*Flappy Lemon*):** After the `3 → 2 → 1 → HOSTILE SIGNAL INCOMING...` intro, WebSocket frames drive enemy spawns on a `16 × 16` grid. At `seq = 50, 100, 150, 200`, the server spawns a solid 16-row **SWARM** column (`rows 0..15`), making normal survival impossible.

Inspecting `/ws` in Browser DevTools or **Burp Suite → Proxy → WebSockets history** reveals plaintext JSON messages:
```json
← {"t":"hello","seed":849201442}
← {"t":"tick","seq":3,"nonce":1182930412,"spawn":[9]}
→ {"t":"ack","seq":3}
...
← {"t":"tick","seq":50,"nonce":4019283746,"spawn":[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15]}
```

Testing naive approaches reveals two defenses:
* **Heartbeat check:** Holding packets in Burp Intercept for more than 3 ticks causes the server to close the connection (`SIGNAL LOST`).
* **Blindly deleting `"spawn"`:** Stripping `"spawn"` in Burp lets you reach `seq = 250`, but the tower rejects the token:
  ```json
  ← {"t":"reject","seq":251,"msg":"TOWER: NO REWARD FOR BAD LEMON"}
  ```

---

## 2. Inspecting `tv.js`

Reading `tv.js` in DevTools Sources reveals how the frontend bridges `/ws` and `/cartridge.wasm`:

1. **Physical `TUNE` knob limit (`0..99 MHz`):**
   ```js
   dialKnob($("tune"), 50, 99, v => {
     tuneMhz = v;
     if (wasm) wasm.set_tune(tuneMhz);
     if (on) showOsd(`TUNE ${String(v).padStart(2, "0")} MHz`);
   });
   ```
2. **Enemy spawning & tick hashing:**
   ```js
   const sp = f.spawn || [];
   if (f.t === "tick") {
     wasm.shift_grid();
     for (const r of sp) wasm.spawn_row(r);
     wasm.on_tick(f.seq, f.nonce >>> 0, sp.length);
     if (!wasm.is_alive()) { gameOver("SQUASHED"); return; }
   }
   ```
   `wasm.on_tick` receives **`sp.length`** (the *count* of spawned rows), while `wasm.spawn_row(r)` places each individual row on the grid.
3. **Token redemption at score `250` (`"ready"`):**
   ```js
   const token = (wasm.compute_token() >>> 0).toString(16).padStart(8, "0");
   ws.send(JSON.stringify({ t: "ack", seq: f.seq }));
   ws.send(JSON.stringify({ t: "redeem", token }));
   ```

---

## 3. Reverse Engineering `cartridge.wasm`

Download `/cartridge.wasm` (~1.5 KB, function names preserved) and inspect it with WABT `wasm-decompile cartridge.wasm`, `wasm2wat cartridge.wasm`, Chrome DevTools, or Ghidra. Four small functions hold all of the logic:

1. **`$decode_secrets`:**  
   Reads 6 bytes from `secret_rom` (`6a 17 69 16 45 5c`) and XORs each byte with `0x5A`:
   * Bytes `0..3`: `[0x30, 0x4d, 0x33, 0x4c]` (little-endian) → **`secret_key = 0x4C334D30`** (`"L3M0"`).
   * Bytes `4..5`: `0x45 ^ 0x5A = 0x1F`, `0x5C ^ 0x5A = 0x06` → `0x1F | (0x06 << 8) = 0x061F` → **`secret_tune = 1567` (`1567 MHz`)**.  
     *(Unreachable via the `0–99 MHz` UI dial, preventing knob brute-force.)*

2. **`$spawn_row(r)`:**
   ```c
   if (r >= 0 && r < 16) grid[15 * 16 + r] = 1;
   ```
   Any row **`>= 16`** is ignored, leaving the grid empty while keeping `sp.length` unchanged.

3. **`$on_tick(seq, nonce, count)`:**
   ```c
   chain = rotl32(chain, 5) ^ nonce ^ (count * 0x1337) ^ seq;
   ```
   Initialized at `init(seed)` with `chain = seed ^ 0x4C334D30`. Deleting `"spawn"` sets `count = 0` instead of `16`, desynchronizing `chain` on swarm ticks (`50, 100, 150, 200`). Replacing each row value with `16` preserves `count` while eliminating collisions.

4. **`$compute_token()`:**
   ```c
   if (!alive) return 0;
   if (tune_mhz != 1567) return 0;
   return (chain ^ 0x4C334D30 ^ (tune_mhz * 0x1337)) * 0x9E3779B1;
   ```

---

## 4. Exploitation

### Method 1 — Intended Solve: Burp Suite + DevTools Console

1. **Configure Burp Suite (`Proxy → Proxy settings → WebSocket match and replace rules`):**

   | Rule | Direction | Match | Replace | Regex match | Purpose |
   |---|---|---|---|---|---|
   | **1** | `Server to client` | `"spawn":\[0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15\]` | `"spawn":[16,16,16,16,16,16,16,16,16,16,16,16,16,16,16,16]` | ✅ Checked | Moves 16-row swarms off-screen while preserving `sp.length = 16` |
   | **2** | `Server to client` | `("t":"tick"[^}]*)"spawn":\[[0-9]+\]` | `$1"spawn":[16]` | ✅ Checked | Moves single-grape spawns off-screen (`sp.length = 1`) without altering `"t":"flag"` frames |

2. **Bypass the `0..99 MHz` UI dial limit in Browser DevTools Console:**  
   Power on the TV (`CH 03`), open DevTools Console, and run:
   ```js
   tuneMhz = 1567; wasm.set_tune(1567);
   ```
   *(Because `startGame()` calls `wasm.set_tune(tuneMhz)` on `"hello"`, setting `tuneMhz` persists across restarts.)*

3. **Play to `250`:**  
   Press `SPACE` and keep the lemon off the floor for ~45 seconds until score `250`. `cartridge.wasm` computes the valid token and sends `"redeem"`, and the tower streams `"flag"` frames containing 3×5 dot-matrix coordinates (`spawn`), rendering the golden 32-hex marquee directly across the CRT screen (wrap the 32 hex chars in `L3MON{...}`).

---

### Method 2 — Live Python MITM Proxy (`proxy_solve.py`)

Automates the exact same WebSocket `"spawn"` rewrite without Burp Suite and decodes the 3×5 dot-matrix `"flag"` frames in the terminal while also rendering them on the TV:

```sh
pip install -r solve/requirements.txt
python3 solve/proxy_solve.py http://localhost:8080 8888
```

Open `http://localhost:8888`, run `tuneMhz = 1567; wasm.set_tune(1567);` in DevTools Console, and play to `250`.

---

## Included Solver

- [proxy_solve.py](proxy_solve.py)
