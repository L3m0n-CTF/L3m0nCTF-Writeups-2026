# Solution — 03-logs: Sensitive Logs

> **Spoilers:** This file contains the solution and original flag from the supplied write-up PDF.

- **Package:** `com.ctf.vulnlab.logs`
- **Difficulty:** Easy
- **Estimated solve time:** 10–15 min
- **Weakness:** Tapping Sync now logs the flag at debug level under the `VulnLab` tag.

## Steps

1. Launch the app and tap **Sync now**.
2. In jadx, open `com.ctf.vulnlab.logs > LogActivity`. The click handler calls `Log.d("VulnLab", "sync complete, debug_token=" + FlagVault.INSTANCE.flag())`.
3. Clear logcat, tap the button, and read the tagged output:

   ```bash
   adb logcat -c
   # Tap Sync now on the device
   adb logcat -d -s VulnLab
   ```

   Or use the broader filter:

   ```bash
   adb logcat -d | grep -iE 'CTF\{|flag|secret|token|vulnlab'
   ```

## Flag

```text
L3m0n{b0bd7a374b62fd00477b7d93e364a37a}
```

## Mitigation

Never log secrets, and strip debug logging from release builds.
