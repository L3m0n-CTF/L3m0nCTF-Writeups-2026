# Solution — 05-crypto: Hardcoded Crypto

> **Spoilers:** This file contains the solution and original flag from the supplied write-up PDF.

- **Package:** `com.ctf.vulnlab.crypto`
- **Difficulty:** Easy–Medium
- **Estimated solve time:** 15–30 min
- **Weakness:** The app displays ciphertext, but the AES key and IV are hardcoded in the app.

## Steps

1. Launch the app. It displays **Vault contents (encrypted at rest)** and a Base64 ciphertext.
2. In `CryptoActivity`, find:
   - Key: `VulnLabSecretKey` (AES-128)
   - IV: `InitVectorForCTF`
   - Ciphertext: `uKBOf5+8pbi791P9HDQGZeOLL/DeReK0dLtvr60/0d30KcOKg8pG45W6GIij9ct3`
3. Decrypt using AES-128-CBC with PKCS#5/7 padding. The write-up gives this OpenSSL command:

   ```bash
   printf '%s' 'uKBOf5+8pbi791P9HDQGZeOLL/DeReK0dLtvr60/0d30KcOKg8pG45W6GIij9ct3' \
     | openssl enc -d -aes-128-cbc -a -A \
       -K 56756c6e4c61625365637265744b6579 \
       -iv 496e6974566563746f72435446
   ```

   The same can be done with PyCryptodome or CyberChef.

## Flag

```text
L3m0n{2c6d5240bc31ba4b21c852437442e0c4}
```
