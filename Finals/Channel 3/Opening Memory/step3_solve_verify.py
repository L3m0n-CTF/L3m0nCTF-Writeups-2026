import base64
import io
import zipfile
from PIL import Image

CHALLENGE_FILE = "Opening_Memory.gif"
CAESAR_SHIFT = 3


def caesar_shift(text: str, shift: int) -> str:
  out = []
  for ch in text:
    if "A" <= ch <= "Z":
      out.append(chr((ord(ch) - 65 + shift) % 26 + 65))
    elif "a" <= ch <= "z":
      out.append(chr((ord(ch) - 97 + shift) % 26 + 97))
    else:
      out.append(ch)
  return "".join(out)


def rc4(data: bytes, key: bytes) -> bytes:
  S = list(range(256))
  j = 0
  for i in range(256):
    j = (j + S[i] + key[i % len(key)]) % 256
    S[i], S[j] = S[j], S[i]
  i = j = 0
  out = bytearray()
  for byte in data:
    i = (i + 1) % 256
    j = (j + S[i]) % 256
    S[i], S[j] = S[j], S[i]
    out.append(byte ^ S[(S[i] + S[j]) % 256])
  return bytes(out)


# 1. Extract the appended ZIP directly from Opening_Memory.gif
with zipfile.ZipFile(CHALLENGE_FILE, "r") as zf:
  zip_start_offset = zf.infolist()[0].header_offset
  png_name = zf.namelist()[0]
  png_bytes = zf.read(png_name)

print(f"[1] Extracted from trailing ZIP : {png_name}")

# 2. Extract the null-terminated Red-channel LSB payload from the PNG
with Image.open(io.BytesIO(png_bytes)) as src:
  img = src.convert("RGBA")

pixels = img.load()
out_bytes = bytearray()
cur_byte = 0
bit_count = 0
done = False

for y in range(img.height):
  for x in range(img.width):
    r, g, b, a = pixels[x, y]
    cur_byte = (cur_byte << 1) | (r & 1)
    bit_count += 1
    if bit_count == 8:
      if cur_byte == 0:
        done = True
        break
      out_bytes.append(cur_byte)
      cur_byte = 0
      bit_count = 0
  if done:
    break

lsb_ciphertext = out_bytes.decode("ascii")
print(f"[2] Extracted PNG LSB Clue      : {lsb_ciphertext}")

# 3. Reverse the +3 Caesar shift to recover the passphrase
passphrase = caesar_shift(lsb_ciphertext, -CAESAR_SHIFT)
print(f"[3] Recovered Passphrase        : {passphrase}")

# 4. Read the GIF89a Comment Extension metadata (before the appended ZIP offset)
with open(CHALLENGE_FILE, "rb") as f:
  gif_portion = f.read(zip_start_offset)

idx = gif_portion.rfind(b"\x21\xfe")
length = gif_portion[idx + 2]
metadata_comment = gif_portion[idx + 3 : idx + 3 + length].decode("ascii")
print(f"[4] GIF Metadata Comment        : {metadata_comment}")

# 5. RC4-decrypt the Base64 payload to recover the flag
b64_payload = metadata_comment.split("Data: ")[1].strip()
flag = rc4(base64.b64decode(b64_payload), passphrase.encode("ascii")).decode(
    "utf-8"
)
print(f"[5] Final Decoded Flag          : {flag}")