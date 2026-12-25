
ZERO = "\u200b"
ONE = "\u200c"

def decode_stego(text):
    bits = ""

    for char in text:
        if char == ZERO:
            bits += "0"
        elif char == ONE:
            bits += "1"

    if len(bits) % 5 != 0:
        raise ValueError("Hidden data is corrupted or incomplete")

    result = ""

    for i in range(0, len(bits), 5):
        value = int(bits[i:i+5], 2)

        if value > 25:
            raise ValueError("Invalid encoded character")

        result += chr(value + ord('A'))

    return result


with open("secret.txt", "r", encoding="utf-8") as f:
    encoded = f.read()

decoded = decode_stego(encoded)

with open("recovered.txt", "w", encoding="utf-8") as f:
    f.write(decoded)

print("Decoding successful!")
print("Recovered message:")
print(decoded)
print("Saved as recovered.txt")
