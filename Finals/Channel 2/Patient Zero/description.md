# Patient Zero

**Category** Forensics

**Difficulty label in the board export** Medium

Case OV-IR-2026-031. Evidence EV-01 is the drive from an Ostrevane Labs developer's laptop.
IR cut power on 2026-11-21 at 10:42 IST after reports that Mira, the company's coding
agent, was making changes the developer couldn't account for. The E01 container was
produced later for distribution. Use the power cut as the end of the workstation timeline.

In the intake interview, the developer put the request at about 14:05 IST on 11-12.
They asked Mira to add telemetry to `quill-web`. Mira ran `npm install` itself and read
the vendor material before reporting back. The package README on disk looks harmless, but
it is not the copy Mira read. The day shift has asked us to identify what Mira actually
saw before they contact the vendor.

Identify what delivered the attack and recover the attacker's **campaign tag**.


Password: djsg1jVaSyyYxLtJx5QufN6k

[Local setup and handout](build/README.md).

[Solution](writeup.md).
