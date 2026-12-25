# Solution — 04-leaky: Exported Leak

> **Spoilers:** This file contains the solution and original flag from the supplied write-up PDF.

- **Package:** `com.ctf.vulnlab.leaky`
- **Difficulty:** Easy
- **Estimated solve time:** 5–15 min
- **Weakness:** `LeakyActivity` is exported without a permission check and can be launched directly.

## Steps

1. Launch the app. The main screen is **Company Portal**; its Admin Panel button reports access denied.
2. Inspect `AndroidManifest.xml`. `LeakyActivity` has `android:exported="true"` and no `android:permission`.
3. Start the activity directly:

   ```bash
   adb shell am start -W -n com.ctf.vulnlab.leaky/.LeakyActivity
   ```

4. The admin screen opens and displays the flag.

## Flag

```text
L3m0n{7f707a9d69cdce54344b6550aeba70cb}
```

## Mitigation

Set `exported="false"` or require a signature-level permission, and check caller state in `onCreate`.
