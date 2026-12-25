# Silent Phase — Write-up

1. **Extract the audio tracks.** The provided `yolo.jpeg` is a JPEG+ZIP polyglot. Run:
   ```bash
   unzip yolo.jpeg
   ```
   The archive contains `yolo1.mpeg` and `yolo2.mpeg`. `binwalk -e` or a ZIP-aware file manager also works.

2. **Read the track-specific instructions.** Open each MP3 in Sonic Visualiser and add a spectrogram layer. Set a 4096-point FFT window and inspect approximately 16.5–17.3 kHz:
   - `yolo1.mpeg` displays `Y1 + Y2`.
   - `yolo2.mpeg` displays `PHASE @ 17.6-20.1kHz`.

3. **Combine the tracks.** Both contain a matrix of ultrasonic tones in the indicated band. At each pixel, the tones are in phase when that pixel belongs to the message and 180 degrees apart otherwise. Addition makes message tones reinforce and background tones cancel. A convenient reference implementation is:
   ```bash
   python3 solve.py
   ```
   It extracts the tracks, mixes them, and writes `solved_mix.wav`. Alternatively, mix the extracted files with FFmpeg:
   ```bash
   ffmpeg -i yolo1.mpeg -i yolo2.mpeg \
     -filter_complex "[0:a][1:a]amix=inputs=2:duration=shortest:normalize=0" \
     solved_mix.wav
   ```

4. **Read the flag.** Open the mixed WAV in Sonic Visualiser, add a spectrogram, and zoom to about 17.6–20.1 kHz and 1.5–28 seconds. Keep the 4096-point FFT window; the two-line matrix reads:
   ```text
   L3m0n{Tung_Tung_Tung_Sahur_w1th0u7_
   a_Tung_1s_n0t_a_Tung_Tung_Tung_Sahur}
   ```

The full flag is `L3m0n{Tung_Tung_Tung_Sahur_w1th0u7_a_Tung_1s_n0t_a_Tung_Tung_Tung_Sahur}`.

[Published Triple T writeup](https://github.com/sarveshvetrivel/L3m0nCTF-2026-writeups/blob/main/writeup/triple-t.md)
