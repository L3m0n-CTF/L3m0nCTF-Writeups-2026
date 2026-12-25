# There is no file

**Zion chain · Stage 1 of 4**

Something was deleted. That doesn't mean it was gone.

A forgotten piece of evidence lies somewhere in your home directory. Someone thought deleting it was enough to bury the truth.

Investigate carefully. The filesystem may remember what its owner forgot.

**Your goal:** Recover the hidden flag.


Download the challenge VM/files here:

https://drive.google.com/drive/folders/1zHmN8V3Q_OH-NtqVB7dJW9AZIR6BVUbY?usp=sharing

The supplied artifact is an ext4 filesystem image. The organizer package records the recovered flag below.

`L3m0n{wh0_n33d5_a_r3cycl3_bin_wh3n_y0u_hav3_3x7_and_f0r3n1c5}`

Next in the chain: [Redpill](../Redpill/writeup.md).

## Recovering the deleted log

On the player VM, run `file ~/evidence/maintenance.img` to identify the filesystem. Open the image with `debugfs ~/evidence/maintenance.img` in its default read-only mode. List deleted entries with `ls -d`. The organizer found `maintenance.log` at inode 15. Inspect it with `stat <15>`, then recover it with `dump <15> /home/neo/maintenance_recovered.log`. Use an absolute destination because `debugfs` does not expand `~`. The organizer reproduced this recovery on the imported player VM.
