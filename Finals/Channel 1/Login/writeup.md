# Solution — 01-login: Hardcoded Login

> **Spoilers:** This file contains the solution and original flag from the supplied write-up PDF.

- **Package:** `com.ctf.vulnlab.login`
- **Difficulty:** Easy
- **Estimated solve time:** 15–25 min
- **Weakness:** Credentials in code; the flag is AES-GCM encrypted with a key derived from the password.

## Steps

1. Launch the app and try an incorrect login; it responds **Invalid credentials**.
2. Open `01-login.apk` in jadx-gui and navigate to `com.ctf.vulnlab.login > LoginActivity`.
3. Read the hardcoded constants: `VALID_USER = "vlab_admin"` and `VALID_PASS = "Tr0ub4dor&3"`. The class also contains the salt and encrypted flag blob.
4. Log in with those credentials. The app derives the AES key from the password using PBKDF2, decrypts the blob, and displays the flag.

## Flag

```text
L3m0n{63406278fb071ffe8e519ee7d92cdb3a}
```

## Mitigation

Do not keep credentials in the client; authenticate on a server.

#
