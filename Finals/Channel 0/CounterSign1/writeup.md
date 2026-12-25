# CounterSign1 — Sealed Envelope

## Recon

Verify the supplied `countersign.apk` against its `SHA256SUMS`. The APK is the complete offline challenge for both flags. Preserve the original signature.

`jadx-gui countersign.apk`. The manifest has one activity,
`com.ostrevane.countersign.MainActivity`, with no permissions. `MainActivity` builds a small
UI and sends the typed phrase to `a.b.Q.check(context, phrase)`. The APK also carries
`assets/glyphcache.bin` (high-entropy, about 4 KB) and `lib/{arm64-v8a,x86_64}/libcountersign.so`.

## Stage 1: Sealed Envelope

`a.b.Q` hides its strings behind `K.d(bytes, k)` and `K.x(bytes, k)`: byte `i` is XORed with
`k + 7*i`. Decoding them gives `SHA-256`, `AES/GCM/NoPadding`, `AES`, `glyphcache.bin`,
`ostrevane.witness.W`, `verify`, a 16-byte salt `6f76c2a1d4093e5b88e7f01c3a92b46d`, and the tag
`cs/1`.

`Q.check` then:

1. reads the app's own signing certificate (`getPackageInfo(packageName, GET_SIGNING_CERTIFICATES)`,
   `signingInfo.getApkContentsSigners()[0].toByteArray()`);
2. derives `key = SHA-256(SHA-256(certDER) || salt || "cs/1")`;
3. decrypts the asset as `iv = blob[0:12]`, AES-256-GCM over `blob[12:]`;
4. loads the result with `InMemoryDexClassLoader`, then calls `ostrevane.witness.W.verify`.

The cert is in the APK. jadx shows it under APK signature, or run
`keytool -printcert -rfc -jarfile countersign.apk`, or pull `META-INF/CERT.RSA` and take
the first certificate from the PKCS#7. Then:

```python
import hashlib, zipfile
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.serialization import Encoding, pkcs7
z = zipfile.ZipFile("countersign.apk")
pkcs7_data = z.read("META-INF/CERT.RSA")
cert = pkcs7.load_der_pkcs7_certificates(pkcs7_data)[0].public_bytes(Encoding.DER)
salt = bytes.fromhex("6f76c2a1d4093e5b88e7f01c3a92b46d")
key = hashlib.sha256(hashlib.sha256(cert).digest() + salt + b"cs/1").digest()
blob = z.read("assets/glyphcache.bin")
open("inner.dex", "wb").write(AESGCM(key).decrypt(blob[:12], blob[12:], None))
```

`inner.dex` opens in jadx. `W.SEAL` is `L3m0n{s34l3d_3nv3l0p3_0p3n3d_beec81}`.

Dynamic route: on an emulator, hook `dalvik.system.InMemoryDexClassLoader.$init` or
`javax.crypto.Cipher.doFinal` with Frida and dump the buffer. Re-signing the APK to add logs
does not work: the cert changes, the GCM tag fails, and the app says SEAL BROKEN.

---

Next stage: [CounterSign2](../CounterSign2/writeup.md)
