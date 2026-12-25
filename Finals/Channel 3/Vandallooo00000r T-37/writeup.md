# Vandallooor T37 Tiger - Write-up

**Category:** Crypto / Stego  **Flag format:** `L3m0n{...}`

## Challenge text
> Vandallooor Zoo, 5:40 a.m.: tiger T37 is missing from her enclosure. The keeper found no blood, only a half-eaten rasher of bacon and a ball of yarn tangled in the railway fence behind the cage. Sixteen cats came to look, seven to a row, in the order they were born. Read what they saw in two voices first, then mend the fence, and you will find where T37 went.

Players receive no files. The emoji string is part of the challenge description itself (no script, no password).

## How it was built (author side)
flag -> **rail fence (2 rails)** -> **Baconian (26-letter)** -> `secret.txt`
-> chained XOR (key `T37`) -> 2 cat emojis per byte -> 7-column grid -> emoji string in the description

## Solution (player side, in order)

### 1. Read the grid (seven to a row)
The emojis are one flat string. "Seven to a row" is a hint at a 7-column grid. Fill 7 columns top to bottom, left to right, or equivalently: split the string into 7 equal columns, then read row by row. The yarn emoji 🧶 is only padding at the end and is discarded.

### 2. Cats to bytes (the order they were born)
There are exactly 16 distinct cat emojis besides the yarn. Sort them by Unicode codepoint (their "birth order"). The first is 0, the last is 15, so each emoji is one hex digit. Each byte is two emojis, **low nibble first**: `byte = first + 16 * second`.

### 3. Undo the chain (every step leaned on the last, key = T37)
The tag `T37` from the story is the key. Each ciphertext byte `c[i]` gives:

`p[i] = c[i] ^ key[i mod 3] ^ c[i-1]`   with `c[-1] = 0`, key = `T37`

This produces readable text made of the letters A and B, in groups of five, mixed with some digits and the characters `{` `}`.

### 4. Baconian ("the bacon", "two voices")
Each group of five A/B letters is one letter: A = 0, B = 1, read as a 5-bit number (AAAAA = A, AAAAB = B, ...). Use the **26-letter** alphabet. Digits and braces were never encoded and appear unchanged in the text.

Result: `LMN68344C5E747EC126}30{EE9EA1683CA18CB2`

### 5. Rail fence ("mend the fence")
Decode with **2 rails**. (3 and 4 rails give garbage.)

Result: `L3M0N{6E8E394E4AC156E8734C7AE1C81C2B62}`

Baconian gives capitals only, so the flag is submitted as `L3m0n{...}` with the original case.

## Flag
`L3m0n{6E8E394E4AC156E8734C7AE1C81C2B62}`

## Hints
1. Line the cats up by birth, the oldest as zero. Each byte is two cats, the younger one first. The yarn is only padding.
2. Seven across, read down the columns. Lean each byte on the one before it, with her tag as the key. Then the bacon, then the fence.

## Solver (CyberChef-style summary)
No script is needed. In Python: de-grid with 7 columns, map cats to nibbles in codepoint order, undo the chain with key `T37`, decode Baconian (26 letters), then rail fence with 2 rails.

## Notes
- The emojis are pasted in the description as text. Do not use an image or screenshot; some fonts make the cats look alike.
- Baconian drops case and leaves digits and braces in plain sight, which reveals the flag format.
- Two non-obvious points: the nibble order (low first) and the chain (each byte also XORs with the previous cipher byte).
