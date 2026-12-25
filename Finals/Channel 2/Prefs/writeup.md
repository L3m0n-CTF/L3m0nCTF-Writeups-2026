# Solution — 02-prefs: Insecure Prefs

> **Spoilers:** This file contains the solution and original flag from the supplied write-up PDF.

- **Package:** `com.ctf.vulnlab.prefs`
- **Difficulty:** Easy
- **Estimated solve time:** 10–20 min
- **Weakness:** The app stores its auth token (the flag) in plaintext SharedPreferences.

## Steps

1. Launch the app once. It displays **Account settings saved.** and writes the preferences file.
2. The preferences file is `vulnlab_prefs`; the app stores `auth_token` and `is_premium` there.
3. Because the APK is debuggable, run:

   ```bash
   adb shell monkey -p com.ctf.vulnlab.prefs 1
   adb shell run-as com.ctf.vulnlab.prefs cat shared_prefs/vulnlab_prefs.xml
   ```

4. The `auth_token` value is the flag.

## Flag

```text
L3m0n{740beff8f497dfb3a3718c500390030e}
```

## Mitigation

Use EncryptedSharedPreferences or Android Keystore, and never store secrets unencrypted.
