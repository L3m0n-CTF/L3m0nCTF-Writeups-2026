# Redpill

**Zion chain · Stage 2 of 4**

Previous: [There is no file](../There%20is%20no%20file/writeup.md). Next: [Bluepill](../Bluepill/writeup.md).

```text
Stage 2 — Unlock gate and reverse engineering
============================================

1. Stage 2 entry point
---------------------
The protected checkpoint binary is:

    /opt/zion/stage2/release/maintenance_release_checkpoint

The unlock helper is:

    /usr/local/sbin/stage2-unlock

The helper is the narrow sudo-authorized entry point for unlocking the checkpoint.

2. Unlock the checkpoint
-----------------------
Run the helper with sudo:

    sudo /usr/local/sbin/stage2-unlock

Supply the credential recovered from Stage 1:

    Zion!Archive_7F3A#RedPill

Recorded result:

    Stage 2 access granted. Maintenance checkpoint unlocked.

After unlocking, the checkpoint binary was observed with executable permissions (mode 555), owned by root:root.

3. Reverse-engineer the checkpoint
---------------------------------
The unlocked executable validates a sequence. The challenge requires inspecting the program's validation logic and reconstructing the accepted input rather than guessing blindly.

The sequence observed to be accepted during player verification was:

    Z10n!RedPill#42_Th3M47r1xH45Y0u

4. Stage 2 result
-----------------
The checkpoint accepted the reconstructed sequence and returned:

Stage 2 flag:

    L3m0n{7h3_ma7rix_ha5_7augh7_y0u_gdb_101}

Next-stage operator:

    trinity

Next-stage credential:

    Zion_Operators#731

Why this works:
The unlock helper enforces the credential gate, while the checkpoint itself implements a separate input-validation challenge. The reverse-engineering step is to recover the accepted sequence from the program's logic and supply it after the checkpoint has been made executable.

Verification:
The helper, credential, unlocked binary state and accepted sequence were verified on the imported player OVA. The checkpoint returned the Stage 2 flag and Trinity credentials.
```
