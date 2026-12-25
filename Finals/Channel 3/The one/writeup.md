# The one

**Zion chain · Stage 4 of 4**

Previous: [Bluepill](../Bluepill/writeup.md).

```text
Stage 4 — Local daemon/client boundary and final handoff
=======================================================

1. Stage 4 deployment components
-------------------------------
The recorded deployment includes:

Daemon:

    /usr/local/sbin/zion-cored

Client:

    /usr/local/bin/zion-client

Systemd unit:

    zion-core.service

Control socket:

    /run/zion/control.sock

Final protected flag file:

    /root/root.txt

2. Deployment and access observations
------------------------------------
On the imported player VM, the following were checked:

* zion-core.service was enabled and active.
* The daemon was running.
* The client was present and executable.
* The control socket existed.
* Socket ownership and mode were root:trinity, 660.
* Trinity was in the trinity and users groups.
* /root/root.txt was root:root and mode 600.

The Stage 4 challenge examines the local daemon's protocol and the trust/validation boundary around its privileged operation. The intended solve uses the supplied client and the protocol behavior to demonstrate the weakness and complete the handoff.

3. Final handoff
----------------
The final root handoff was demonstrated on the imported zion-v2 VM. The root shell was verified, and the contents of /root/root.txt were read.

Final flag:

    L3m0n{1_7ri3d_7h3_r3d_pill_7h3_blu3_pill_and_3v3ry7hing_3xc3p7_5ud0}

This document does not include the complete exploit payload sequence or turnkey privilege-escalation solver for Stage 4.

Stage 4 verification:
The deployment properties and final root-flag outcome were verified on the imported VM. This confirms the final handoff outcome, though the automated test suite was not clean.
```

---

## Protocol & Privilege-Escalation Details

## 3. Vulnerability

The daemon has two channel slots:

- `channels[0]`: diagnostic stream, which accepts a client-supplied descriptor using `SCM_RIGHTS`.
- `channels[1]`: privileged audit terminal.

During `OP_AUDIT_STAGE`, the daemon aliases the diagnostic descriptor into the audit slot without maintaining the distinction between a client-owned descriptor and a daemon-controlled terminal.

At `OP_AUDIT_COMMIT`, the privileged audit worker consumes the aliased stream as an interactive terminal. It forks a child, duplicates the descriptor to standard input/output/error and executes `/bin/bash -p -i`.

The participant's connected socket endpoint becomes the I/O channel for a root shell.

This is a deliberate confused-deputy/descriptor-aliasing defect. It is not a production-safe design.

# B. Participant's perspective

## 1. Enumeration

The participant starts as Trinity and discovers:

- `/usr/local/bin/zion-client`
- `/run/zion/control.sock`
- The root-owned `zion-core.service`

## 2. Authentication

The client displays the server nonce and session ID. The participant uses the RSA private exponent recovered from Blue Pill to produce the session proof.

A captured proof from a previous connection is invalid because the nonce and session ID change.

## 3. Protocol analysis

The participant reverse engineers the client and identifies the ZMCP v3 operations:

- `0x0010`: diagnostic session creation.
- `0x0012`: descriptor attachment with `SCM_RIGHTS`.
- `0x0020`: audit staging.
- `0x0021`: audit commit.

The key Linux concept is that `SCM_RIGHTS` passes a reference to an open file description into another process. The participant supplies one endpoint of a connected local socket pair.

## 4. Intended root-shell chain

1. Connect to the daemon.
2. Complete the Blue Pill proof.
3. Create a diagnostic session.
4. Create a local `AF_UNIX/SOCK_STREAM` socket pair.
5. Pass one endpoint to the daemon with `SCM_RIGHTS`.
6. Stage the audit transition.
7. Commit the audit.
8. Interact with the resulting root shell.
9. Verify `uid=0(root)` and read `/root/root.txt`.

---
