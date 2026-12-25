#!/usr/bin/env python3
"""
Challenge 8 - "Off the Hook"
Official solution.

This solver is clean-room: it imports nothing from the generator and knows no
secret.  Its only prior knowledge is the public ITU-T DTMF frequency table.
The hidden offset is *measured*, never assumed.

    signal.wav
      -> energy segmentation into individual keypresses
      -> per-tone spectral peak estimation (Hann + zero-padded FFT + parabolic
         interpolation), giving the two components of each keypress
      -> clustering of the low-group and high-group components across the whole
         recording, which collapses ~119 tones into 7 distinct frequencies
      -> least-squares fit of one common additive offset against the standard
         DTMF table
      -> subtract the offset, snap to the table, read the keypad symbols
      -> unframe and decode the digits back into ASCII
      -> flag

Usage
-----

    python solution/solve.py                    # solves ../signal.wav
    python solution/solve.py path/to/signal.wav
    python solution/solve.py --quiet            # print only the flag
"""

from __future__ import annotations

import argparse
import sys
import wave
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------------------
# Public knowledge: the ITU-T Q.23 DTMF table.
# ---------------------------------------------------------------------------

LOW_FREQS = np.array([697.0, 770.0, 852.0, 941.0])
HIGH_FREQS = np.array([1209.0, 1336.0, 1477.0, 1633.0])

KEYPAD = (
    ("1", "2", "3", "A"),
    ("4", "5", "6", "B"),
    ("7", "8", "9", "C"),
    ("*", "0", "#", "D"),
)

# Analysis band. Wide enough that no assumption about the offset leaks in:
# it simply covers the telephone band where DTMF energy can live.
BAND_LO = 500.0
BAND_HI = 2200.0

# Two components of one keypress are never closer than 1209 - 941 = 268 Hz,
# so peaks within this radius belong to the same component.
PEAK_SEPARATION = 150.0

# Clustering tolerance for grouping per-tone measurements of the same tone.
CLUSTER_TOL = 20.0

NFFT = 32768


# ---------------------------------------------------------------------------
# Step A - load and segment
# ---------------------------------------------------------------------------

def load_wav(path):
    """Read a PCM WAV into a mono float64 array in [-1, 1]."""
    with wave.open(str(path), "rb") as w:
        rate = w.getframerate()
        width = w.getsampwidth()
        channels = w.getnchannels()
        raw = w.readframes(w.getnframes())

    if width == 2:
        data = np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0
    elif width == 1:
        data = (np.frombuffer(raw, dtype=np.uint8).astype(np.float64) - 128.0) / 128.0
    elif width == 4:
        data = np.frombuffer(raw, dtype="<i4").astype(np.float64) / 2147483648.0
    else:
        raise ValueError("unsupported sample width: %d bytes" % width)

    if channels > 1:
        data = data.reshape(-1, channels).mean(axis=1)
    return rate, data


def bandlimit(signal, rate, lo, hi):
    """Zero every spectral bin outside [lo, hi]. Kills mains hum and DC."""
    spec = np.fft.rfft(signal)
    freqs = np.fft.rfftfreq(signal.size, 1.0 / rate)
    spec[(freqs < lo) | (freqs > hi)] = 0.0
    return np.fft.irfft(spec, n=signal.size)


def segment_tones(signal, rate, min_ms=40.0, merge_ms=25.0):
    """Find keypress boundaries from the band-limited short-time energy."""
    band = bandlimit(signal, rate, BAND_LO, BAND_HI)
    win = max(1, int(round(0.005 * rate)))
    energy = np.convolve(band * band, np.ones(win) / win, mode="same")

    # Silence sits many dB below the tones, so any threshold well under the
    # loud percentile separates them; 15% of the 98th percentile is far from
    # both the noise floor and the tone level.
    thresh = 0.15 * float(np.percentile(energy, 98))
    active = energy > thresh

    runs = []
    start = None
    for i, flag in enumerate(active):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            runs.append([start, i])
            start = None
    if start is not None:
        runs.append([start, int(active.size)])

    merge_gap = int(round(merge_ms * 1e-3 * rate))
    merged = []
    for run in runs:
        if merged and run[0] - merged[-1][1] <= merge_gap:
            merged[-1][1] = run[1]
        else:
            merged.append(run)

    min_len = int(round(min_ms * 1e-3 * rate))
    return [(a, b) for a, b in merged if b - a >= min_len]


# ---------------------------------------------------------------------------
# Step B/C - per-tone frequency estimation
# ---------------------------------------------------------------------------

def _parabolic(mag, freqs, k):
    """Sub-bin peak location from a log-magnitude parabola through 3 bins."""
    if k <= 0 or k >= mag.size - 1:
        return float(freqs[k])
    a = np.log(mag[k - 1] + 1e-20)
    b = np.log(mag[k] + 1e-20)
    c = np.log(mag[k + 1] + 1e-20)
    denom = a - 2.0 * b + c
    delta = 0.0 if denom == 0.0 else 0.5 * (a - c) / denom
    delta = float(np.clip(delta, -0.5, 0.5))
    return float(freqs[k] + delta * (freqs[1] - freqs[0]))


def tone_frequencies(chunk, rate):
    """The two dominant components of one keypress, low first.

    Hann window (low sidelobes so the strong partner does not bias the weak
    one), zero-padded to NFFT for a fine frequency grid, then parabolic
    interpolation for sub-bin accuracy.  Typical residual: well under 1 Hz.
    """
    trim = int(0.15 * chunk.size)          # drop the amplitude ramps
    core = chunk[trim:chunk.size - trim]
    if core.size < 64:
        core = chunk
    windowed = core * np.hanning(core.size)

    mag = np.abs(np.fft.rfft(windowed, n=NFFT))
    freqs = np.fft.rfftfreq(NFFT, 1.0 / rate)

    work = np.where((freqs >= BAND_LO) & (freqs <= BAND_HI), mag, 0.0)
    picked = []
    for _ in range(2):
        k = int(np.argmax(work))
        if work[k] <= 0.0:
            break
        picked.append(_parabolic(mag, freqs, k))
        work[np.abs(freqs - freqs[k]) < PEAK_SEPARATION] = 0.0

    if len(picked) < 2:
        raise ValueError("only %d spectral peak(s) in this segment" % len(picked))

    picked.sort()
    return picked[0], picked[1]


# ---------------------------------------------------------------------------
# Step D - cluster the observed frequencies
# ---------------------------------------------------------------------------

def cluster(values, tol=CLUSTER_TOL):
    """Group scalar measurements into (centroid, count), sorted by frequency."""
    if not values:
        return []
    ordered = sorted(values)
    groups = [[ordered[0]]]
    for v in ordered[1:]:
        if v - groups[-1][-1] <= tol:
            groups[-1].append(v)
        else:
            groups.append([v])
    return [(float(np.mean(g)), len(g)) for g in groups]


# ---------------------------------------------------------------------------
# Step E/F - infer and remove the common offset
# ---------------------------------------------------------------------------

def _cost(offset, observed_groups):
    """Weighted squared distance from every de-shifted cluster to the table."""
    total = 0.0
    for centroids, table in observed_groups:
        for freq, weight in centroids:
            total += weight * float(np.min((freq - offset - table) ** 2))
    return total


def infer_offset(low_clusters, high_clusters, search=(-400.0, 400.0), step=0.25):
    """Recover the single additive offset applied to every DTMF frequency.

    The transmitted signal is  f_tx = f_std + OFFSET  for one unknown constant
    OFFSET, so every observed cluster is one table entry plus the same number.
    Define

        C(o) = sum_i w_i * min_j (obs_i - o - std_j)^2

    C(o) is zero only when o is the true offset, because the DTMF table is
    irregularly spaced: no other shift can align all seven observed clusters
    onto table entries at once.  A coarse grid search locates the basin, the
    grid winner fixes the assignment obs_i -> std_j, and the assignment is then
    solved exactly in closed form,

        o* = sum_i w_i * (obs_i - std_assigned(i)) / sum_i w_i

    which is the least-squares optimum and needs no finer grid.
    """
    groups = [(low_clusters, LOW_FREQS), (high_clusters, HIGH_FREQS)]

    grid = np.arange(search[0], search[1] + step, step)
    costs = np.array([_cost(o, groups) for o in grid])
    coarse = float(grid[int(np.argmin(costs))])

    num = 0.0
    den = 0.0
    residuals = []
    for centroids, table in groups:
        for freq, weight in centroids:
            nearest = float(table[int(np.argmin(np.abs(freq - coarse - table)))])
            num += weight * (freq - nearest)
            den += weight
            residuals.append(freq - coarse - nearest)
    refined = num / den

    rms = float(np.sqrt(np.mean(np.square(np.array(residuals)))))
    return refined, coarse, rms


def snap(freq, table):
    """Nearest table entry and the distance to it."""
    idx = int(np.argmin(np.abs(table - freq)))
    return idx, float(abs(table[idx] - freq))


# ---------------------------------------------------------------------------
# Step G/H - keypad symbols, then the payload
# ---------------------------------------------------------------------------

def symbols_from_tones(tones, offset):
    """Map every de-shifted tone pair back onto the keypad."""
    out = []
    worst = 0.0
    for low, high in tones:
        r, dr = snap(low - offset, LOW_FREQS)
        c, dc = snap(high - offset, HIGH_FREQS)
        worst = max(worst, dr, dc)
        out.append(KEYPAD[r][c])
    return "".join(out), worst


def decode_payload(symbols):
    """Unframe on the two non-digit keys, then read 3-digit ASCII codepoints.

    The stream is  START <digits> END  where START/END are the keypad's two
    non-numeric keys.  The digit count is a multiple of three and every triple
    is a printable ASCII codepoint, which is what confirms the grouping.
    """
    digits = symbols
    start = 0
    end = len(symbols)
    if symbols and not symbols[0].isdigit():
        start = 1
    if symbols and not symbols[-1].isdigit():
        end = len(symbols) - 1
    digits = symbols[start:end]

    if not digits.isdigit():
        raise ValueError("payload still contains non-digit keys: %r" % digits)
    if len(digits) % 3:
        raise ValueError("payload length %d is not a multiple of three" % len(digits))

    chars = []
    for i in range(0, len(digits), 3):
        code = int(digits[i:i + 3])
        if not 32 <= code <= 126:
            raise ValueError("triple %r is not printable ASCII" % digits[i:i + 3])
        chars.append(chr(code))
    return "".join(chars), digits


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def solve(wav_path, verbose=True):
    rate, signal = load_wav(wav_path)
    if verbose:
        print("[*] %s" % wav_path)
        print("    %d Hz mono, %d samples, %.2f s, peak %.4f"
              % (rate, signal.size, signal.size / rate, float(np.max(np.abs(signal)))))

    bounds = segment_tones(signal, rate)
    if not bounds:
        raise SystemExit("no tones found")
    lengths = [1000.0 * (b - a) / rate for a, b in bounds]
    if verbose:
        print("[*] %d tone segments, %.0f-%.0f ms each"
              % (len(bounds), min(lengths), max(lengths)))

    tones = [tone_frequencies(signal[a:b], rate) for a, b in bounds]
    low_clusters = cluster([t[0] for t in tones])
    high_clusters = cluster([t[1] for t in tones])

    if verbose:
        print("[*] distinct components observed in the recording")
        print("      low group :  " + "  ".join("%.1f (x%d)" % c for c in low_clusters))
        print("      high group:  " + "  ".join("%.1f (x%d)" % c for c in high_clusters))

    offset, coarse, rms = infer_offset(low_clusters, high_clusters)
    if verbose:
        print("[*] common offset: grid %.2f Hz -> least squares %.3f Hz "
              "(residual rms %.3f Hz)" % (coarse, offset, rms))
        print("[*] de-shifted components vs the standard DTMF table")
        for centroids, table, name in ((low_clusters, LOW_FREQS, "low "),
                                       (high_clusters, HIGH_FREQS, "high")):
            for freq, count in centroids:
                idx, dist = snap(freq - offset, table)
                print("      %s  %8.2f Hz  ->  %8.2f Hz  ~  %.0f Hz  (err %.2f, x%d)"
                      % (name, freq, freq - offset, table[idx], dist, count))

    symbols, worst = symbols_from_tones(tones, offset)
    if worst > 15.0:
        raise SystemExit("snapping error %.2f Hz is too large; the offset is wrong" % worst)
    if verbose:
        print("[*] worst snap distance after removing the offset: %.2f Hz" % worst)
        print("[*] keypad sequence (%d keys)" % len(symbols))
        for i in range(0, len(symbols), 48):
            print("      " + symbols[i:i + 48])

    text, digits = decode_payload(symbols)
    if verbose:
        print("[*] %d digits -> %d ASCII characters" % (len(digits), len(text)))
        print()
        print("FLAG: " + text)

    return {
        "sample_rate": rate,
        "duration_s": signal.size / rate,
        "n_tones": len(tones),
        "low_clusters": low_clusters,
        "high_clusters": high_clusters,
        "offset_hz": offset,
        "offset_rounded": int(round(offset)),
        "residual_rms_hz": rms,
        "max_snap_error_hz": worst,
        "symbols": symbols,
        "digits": digits,
        "flag": text,
    }


def main(argv=None):
    default_wav = Path(__file__).resolve().with_name("signal.wav")
    ap = argparse.ArgumentParser(description="Official solver for Challenge 8.")
    ap.add_argument("wav", nargs="?", default=str(default_wav),
                    help="path to signal.wav (default: ../signal.wav)")
    ap.add_argument("--quiet", action="store_true", help="print only the flag")
    args = ap.parse_args(argv)

    path = Path(args.wav)
    if not path.exists():
        print("error: %s not found" % path, file=sys.stderr)
        return 2

    result = solve(path, verbose=not args.quiet)
    if args.quiet:
        print(result["flag"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
