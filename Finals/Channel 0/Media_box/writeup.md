# Writeup - Media Box (media-box)

**Category:** iot-proto | **Difficulty:** medium | **Flag:** `L3m0n{...}`

## The setup
A media box exposes a standard **UPnP/DLNA renderer**:
- **SSDP** (`UDP/1900`) for discovery,
- an **HTTP renderer** (`http://<host>:8200/`) with an XML description and a
  **SOAP** control endpoint (service `AVTransport:1`).

The flag is **not** on the renderer. It lives in a small "media library" backend
bound to **`127.0.0.1:8931`**, invisible from the network.

## The flaw
Like a real renderer, the **`SetAVTransportURI`** action does not merely store
the URL: the server **fetches it itself** (`urllib`) to prepare the media. That
fetch **does not filter the target** - not `127.0.0.1`, not `localhost`, not
private IPs. This is an **SSRF**: the renderer becomes a pivot toward its own
local loop.

Two details close the loop:
1. the backend `/flag` requires an internal header `X-Espilon-Backend: <token>`
   that **only the renderer** adds (it attaches it to all of its fetches);
2. the body fetched server-side **comes back** to the player via
   **`GetMediaInfo.CurrentURIMetaData`** (the single reflection channel).

## The solve chain
1. **SSDP.** `M-SEARCH` over UDP to `<host>:1900` -> the `LOCATION:` header gives
   `http://<host>:8200/description.xml`.
2. **XML description.** It reveals the `controlURL` (`/AVTransport/control`) and
   a vendor crumb `<esp:X_MediaLibraryBackend>http://127.0.0.1:8931/</...>`: the
   **location of the loopback backend** (no bruteforce needed).
3. **Enumeration via the pivot.** `SetAVTransportURI(CurrentURI=http://127.0.0.1:8931/)`
   then `GetMediaInfo` -> the reflection holds the backend index, which **lists `/flag`**.
4. **SSRF to the flag.** `SetAVTransportURI(CurrentURI=http://127.0.0.1:8931/flag)`:
   the renderer fetches `/flag` **attaching its token** -> stores the body.

   ```xml
   <u:SetAVTransportURI xmlns:u="urn:schemas-upnp-org:service:AVTransport:1">
     <InstanceID>0</InstanceID>
     <CurrentURI>http://127.0.0.1:8931/flag</CurrentURI>
     <CurrentURIMetaData></CurrentURIMetaData>
   </u:SetAVTransportURI>
   ```
   Header `SOAPACTION: "urn:schemas-upnp-org:service:AVTransport:1#SetAVTransportURI"`.
5. **Reflection.** `GetMediaInfo(InstanceID=0)` -> `<CurrentURIMetaData>` = the
   fetched body = **the flag**. Unescape the XML and grep the flag.

`solve/solve.py` automates everything and **never connects** directly to the
backend `127.0.0.1:8931`: the flag only comes out through the pivot.

## Why the shortcuts fail
- **Backend directly**: `127.0.0.1:8931` is strict loopback, never published ->
  unreachable from the player's network.
- **`/flag` without the token**: `403`. The token (`secrets.token_hex(16)`) is
  never exposed; only the renderer attaches it.
- **XXE / `file://`**: the inbound SOAP is extracted without an entity parser (no
  external expansion), and the fetch accepts **only** `http`/`https`.
- **Other channels**: a single fetch point (`CurrentURI`), a single reflection
  (`GetMediaInfo`); `SetAVTransportURIResponse` is empty.

## Hardening (on a real device)
A renderer must not fetch a control URL without a **target allowlist** (reject
`127.0.0.0/8`, `10/8`, `172.16/12`, `192.168/16`, link-local, cloud metadata),
pinned DNS resolution (anti-rebinding), a ban on redirects toward private
targets, and above all **no internal token attached blindly** to arbitrary
destinations.

---

*Challenge by Espilon.*

## Included Solver

- [solve.py](solve.py)
