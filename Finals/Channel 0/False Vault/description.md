# False Vault

**Category** ESP

**Difficulty label in the board export** Medium

We intercepted an over-the-air (OTA) update image for an ESP gateway:
firmware.bin. The image is not signed.

A proprietary header at the start of the file describes its contents (magic,
offsets, lengths). A configuration section at the end of the image was
"obfuscated" before it was shipped. The gateway's secret is inside it.

Offline analysis: everything you need is in the file. No service to contact.

Flag format: L3m0n{...}

-- Challenge by Espilon --

[Local setup and handout](build/README.md).

[Solution](writeup.md).
