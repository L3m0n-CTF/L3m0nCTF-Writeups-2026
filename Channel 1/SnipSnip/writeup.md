# Snip Snip - Writeup

**Category:** Forensics  
**Difficulty:** Insane  
**Flag:** `L3m0n{31342dd6b4e3ebab5e4ef4f436884823}`

---

### Initial Inspection
We get `shared_screenshot.png`. It opens fine: a 720x300 crop of a chat app showing one
struck-out card, "SHARD A · REVOKED", with the value `L3m0n{r3v0k3d_sh4rd_`. Half a
flag, revoked, and not even hex. Bait.

```bash
file shared_screenshot.png
# PNG image data, 720 x 300, 8-bit/color RGB, non-interlaced
ls -l shared_screenshot.png
# ~2 MB
strings -n 6 shared_screenshot.png | grep L3m0n
# L3m0n Snip 2.3 (build 0918)
# L3m0n{m3t4d4t4_1s_n0t_th3_f1l3}
```

The `tEXt` Comment flag isn't 32 hex like a real flag - decoy. The interesting part is the
size: a 720x300 RGB screenshot should be ~135 KB, not 2 MB. `pngcheck` complains about data after `IEND`, and searching
for the `IEND` chunk shows it **three** times.

### What happened to the file
This is aCropalypse (CVE-2023-21036 on the Pixel's Markup tool, CVE-2023-28303 on the
Windows Snipping Tool). The editor opened the existing file for writing *without*
truncating it, so saving a smaller crop over a bigger image leaves the tail of the old
image sitting after the new `IEND`.

The description says it was cropped twice, and that matches the three `IEND`s:

```
[ crop #2, 720x300 (visible) ][ tail of crop #1 ... IEND ][ tail of the original ... IEND ]
```

Each tail is the end of a different PNG, with its own size and pixel format, and none of
them match the visible header. So we recover them separately.

### Step 1 - strip the chunk framing
The leftovers are still chunked: the encoder wrote 8192-byte `IDAT` chunks, so each tail
is a partial chunk followed by `[len]["IDAT"][data][crc]` repeats and finally `IEND`.
Find the first `IDAT` tag whose length/CRC chain walks cleanly to the `IEND`, keep the
partial bytes before it (minus the previous chunk's 4-byte CRC), and concatenate the
chunk bodies. That gives a raw zlib stream that starts somewhere in the middle.

### Step 2 - get back into the deflate stream
We can't inflate from the start of a tail: we're in the middle of a block and we've lost
the 32 KiB history that back-references point into. But deflate restarts its Huffman
tables at every block, so:

1. try every **bit** offset (blocks aren't byte aligned) where the 3-bit header says
   "dynamic Huffman block" (`BTYPE=10`);
2. shift the data right by that many bits so it's byte aligned;
3. raw-inflate (`wbits=-15`) with `zdict = 32 KiB of filler` standing in for the history.

The right offset inflates all the way to the end, leaving only the 4-byte adler32.
Running it twice with two different fillers (`0x00` and `0xFF`) shows which output bytes
came from the lost history - those are the ones that differ.

```
[layer1] block boundary at bit 4348,  2057870 raw bytes
[layer2] block boundary at bit 54365, 3906149 raw bytes
```

### Step 3 - work out the geometry (this is where it bites)
The output is filtered scanlines, and it ends exactly at the end of the last row. Every
scanline starts with a filter byte in `0..4`, so counting back from the end in steps of
the stride should only ever hit bytes `<= 4`.

- **Layer 1:** stride 2965. `2964` divides by both 3 and 4, so this is either 988-wide
  RGB or 741-wide RGBA. Unfilter both: 741 RGBA is visibly sheared garbage, **988 RGB**
  is clean.
- **Layer 2:** the first stride that passes the last 200 rows is **4125**, and it's
  wrong. The image is RGBA with a constant alpha channel, which filters to all zeros, and
  a stride off by a multiple of 4 keeps landing on alpha bytes until the drift wraps
  around a whole row. Checking *every* row gives the real stride **4145 = 1036 x 4 + 1**,
  1036-wide RGBA.

None of these match the visible 720x300 RGB header or any phone preset, which is why the
public aCropalypse tools don't work out of the box. A Pixel preset (1080 RGBA) gives a
valid filter byte on only about three quarters of the rows here, i.e. garbage.

### Step 4 - unfilter and look
Undo the PNG filters (None/Sub/Up/Average/Paeth) row by row starting from the first
complete row. The top of each recovered image is smeared: anything that depended on the
lost history is wrong, and Up/Paeth carry the error down the columns as a colour shift.
Further down it settles into a clean image.

- `layer1.png` (bottom 694 rows of the 988x884 crop) shows the chat with
  **SHARD A · ACTIVE: `L3m0n{31342dd6b4e3ebab`**
- `layer2.png` (bottom 942 rows of the 1036x1724 original) shows a struck-out
  **SHARD B · REVOKED: `d0_n0t_us3_th1s}`** and below it
  **SHARD B · ACTIVE: `5e4ef4f436884823}`**

The two revoked halves join into `L3m0n{r3v0k3d_sh4rd_d0_n0t_us3_th1s}`, which is
clearly not the flag. Only the two **ACTIVE** shards count, and together they give the
32-hex flag.

Shard A isn't recoverable from layer 2 (the original's tail starts at row 782, below it),
and shard B was never inside crop #1, so you really do need both leftovers.

Flag: `L3m0n{31342dd6b4e3ebab5e4ef4f436884823}`

### Automated
`solution/solve.py` does all of the above with only the standard library and infers the
geometry itself (it isn't told the sizes):

```bash
cd solution
python solve.py ../dist/shared_screenshot.png .
# -> layer1.png, layer2.png (+ *_mask.png showing which pixels touched lost history)
```

It runs in a few seconds. The shards are pixels, so the last step is reading them off
the two images.
