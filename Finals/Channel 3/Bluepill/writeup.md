# Bluepill

**Zion chain · Stage 3 of 4**

Previous: [Redpill](../Redpill/writeup.md). Next: [The one](../The%20one/writeup.md).

```text
Stage 3 — Layered XOR and weak RSA
===================================

1. Access the operator account
-----------------------------
Use the credential supplied by Stage 2 to enter the trinity account. The protected artifacts are:

    /opt/zion/stage3/release/archive.dat
    /opt/zion/stage3/release/public.pem

Recorded permissions and ownership:

    root:trinity
    mode 640

The files are readable by trinity. For local analysis, copies were made in the operator's home directory:

    cp /opt/zion/stage3/release/archive.dat ~/archive.dat
    cp /opt/zion/stage3/release/public.pem ~/public.pem

2. Validate artifact identity
----------------------------
The hashes recorded from the imported VM matched the author-side artifacts.

archive.dat SHA-256:

    b3a4b573ab7dd1bd583fcd55fe295bf485caf1f65c40101bd277effc0b96dbb

public.pem SHA-256:

    c0b015ce2f3439d532f476e5a83e9e04a6f9c82897328d563698db502609a326

The public key parses successfully as a 2048-bit RSA key.

3. Understand the cryptographic layers
-------------------------------------
The intended analysis consists of layered decoding followed by RSA cryptanalysis:

* The archive has a password-based XOR layer. The recorded password is:

      iloveyou

* A second XOR layer uses a key derived from SHA-256.
* After reversing the XOR layers, the underlying RSA ciphertext is available.
* The RSA public key is intentionally weak and the private exponent can be recovered using a Wiener-style attack.
* The recovered RSA operation yields the plaintext used to complete Stage 3.

XOR background:
XOR is reversible: applying the same key bytes again to the XOR-transformed data restores the original bytes. A repeating-key XOR uses the key cyclically. In this challenge, the first layer uses the recorded password and the second layer is keyed through a SHA-256-derived value. Correctly undoing the layers exposes the RSA ciphertext.

RSA/Wiener background:
RSA uses public parameters (typically n and e) and a private exponent d. If d is unusually small relative to the modulus, continued-fraction approximations of e/n can reveal d under the conditions of Wiener's attack. The challenge deliberately uses a weak RSA construction to make this recovery feasible.

4. Stage 3 flag and transition
------------------------------
The intended author-side recovery produced the Stage 3 flag:

    L3m0n{7h3_rsa_wa5_50_w3ak_3v3n_ag3n7_5mi7h_c0uld_crack_i7}

The Stage 3 artifact identity and access checks were confirmed on the imported OVA, and the cryptographic solve was confirmed against the author-side artifacts.

Verification limitation:
A player-side diagnostic script attempt failed because PyCryptodome (the Crypto module) was not installed in the Trinity environment. No dependency was installed during the player-side test. The full crypto solve was not rerun on the imported OVA in this session. This is a verification limitation, not evidence that the artifacts differed: the hashes matched the author-side artifacts.
```

## Solver

- Solver script: [solve.py](solve.py) (`python3 solve.py`, requires `pycryptodome`, `archive.dat`, and `public.pem`)
