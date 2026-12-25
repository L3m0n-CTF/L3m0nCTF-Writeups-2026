# L3M0NCTF - Steal a Brainrot Challenge Writeup

## Challenge Information

- **Challenge Name**: `Steal a Brainrot`
- **Category**: `Misc`
- **Flag**: `L3m0n{fd88e5ae41acaa44}`

---

## Description
Flag Format: L3m0n{16_hex_characters}

![alt text](desc.jpg)

---

## 1. Initial Reconnaissance

The challenge provides a video containing a seemingly ordinary **Brainrot animals ranking**.

At first glance, the video appears to simply be a ranking/entertainment video. However, there are several brief cuts throughout the video that contain frames belonging to a separate Ghost Font animation.

[You may also see a subtle "Written in Ghost Font" text in those static frames]


About Ghost Font


https://www.mixfont.com/ghost-font


Ghost Font is an experimental typeface designed so that its characters are difficult for AI-based vision systems to recognize while remaining readable to humans when viewed as an animation. Instead of presenting letters as conventional visible strokes, the font uses patterns of dots whose information becomes apparent through changes between consecutive frames. As a result, looking at a single frame does not reveal the underlying text; the frames must be played back in the correct temporal sequence for the hidden message to become visible to the human eye.

---

## 2. Identifying the Hidden Frames

The important observation is that the unusual cuts are not independent images.

Each of these cuts is actually **one frame from a Ghost Font animation**.

The frames therefore need to be:

1. Extracted from the supplied video.
2. Identified as belonging to the hidden animation.
3. Put into the correct order.
4. Reconstructed into a video.


---

## 3. Determining the Correct Order

The surrounding **Brainrot animal ranking** provides the ordering mechanism.

The ranking positions of the animals are used to determine the correct order of the hidden Ghost Font frames.

In the video, Each animal gets ranked in 20 positions.Each animal is followed by their respective frames.
The player has to order these frame in the position the animal was ranked.

Once the frames are arranged according to this ordering, they can be treated as consecutive frames of the original Ghost Font animation.

---

## 4. Reconstructing the Animation

Once the 20 frames have been identified and placed in the correct order, they can be reconstructed into a video using a tool such as FFmpeg. The exact playback frame rate is not strictly mandatory; what matters is that the frames are played sequentially with sufficient temporal continuity for the Ghost Font effect to become visible. For example:

```text
frame_01.png
frame_02.png
...
frame_20.png
```

they can be reconstructed with:

```bash
ffmpeg -framerate 24 -i "frame_%02d.png" -c:v libx264 -pix_fmt yuv420p reconstructed.mp4
```

Playing the reconstructed animation causes the otherwise hidden Ghost Font message to become readable to the human eye.

---

## 5. Ghost Font Reveal

After reconstructing the frames in the correct order and playing the resulting video, the Ghost Font animation becomes readable to the human eye.

The hidden message is:

```text
fd88e5ae41acaa44
```

---

## 6. Complete Solve Flow

The intended solve can therefore be summarized as:

```text
Brainrot ranking video
        ↓
Identify unusual cuts
        ↓
Extract the Ghost Font frames
        ↓
Use the ranking to determine their order
        ↓
Arrange the 20 frames
        ↓
Reconstruct the video
        ↓
Ghost Font becomes visible
        ↓
Read the flag
```

---

## 7. Complete Solve

A player can either manually identify the frame positions and extract them or Use ffmpeg cmds like

```bash
ffmpeg -i "chall.mp4" frame_%04d.png
```

Then reconstruct:

```bash
ffmpeg -framerate 24 -i "frame_%02d.png" -c:v libx264 -pix_fmt yuv420p reconstructed.mp4
```

The reconstructed video reveals:

```text
fd88e5ae41acaa44
```

---

## Flag

```text
L3m0n{fd88e5ae41acaa44}
```

[Published author writeup](https://github.com/Sarveshwaran-R/CTF-Writeups/blob/main/L3m0nCTF2026/STEAL%20A%20BRAINROT.md)
