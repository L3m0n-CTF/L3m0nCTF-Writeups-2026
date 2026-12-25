#!/usr/bin/env python3
"""Hidden in Harmonics — FFT sideband extraction with Otsu thresholding.

Usage:
  python solve.py challenge.png

Outputs recovered.png and recovered_mask.png.
Install: pip install numpy pillow
"""
import sys
import numpy as np
from PIL import Image

CARRIER_BIN = 170
BAND_RADIUS_X = 75
BAND_RADIUS_Y = 145

def otsu_threshold(values):
    hist, edges = np.histogram(values, bins=256, range=(0.0, 1.0))
    p = hist.astype(np.float64) / max(hist.sum(), 1)
    centers = (edges[:-1] + edges[1:]) / 2
    omega = np.cumsum(p)
    mean = np.cumsum(p * centers)
    total = mean[-1]
    between = (total * omega - mean) ** 2 / (omega * (1 - omega) + 1e-12)
    return centers[int(np.argmax(between))]

def main(path):
    original = Image.open(path).convert("RGB")
    rgb = np.asarray(original, dtype=np.float64)
    blue = rgb[:, :, 2]
    h, w = blue.shape

    spectrum = np.fft.fftshift(np.fft.fft2(blue))
    cy, cx = h // 2, w // 2
    yy, xx = np.ogrid[:h, :w]
    sideband = (((xx - (cx + CARRIER_BIN)) / BAND_RADIUS_X) ** 2
                + ((yy - cy) / BAND_RADIUS_Y) ** 2) <= 1.0
    isolated = spectrum * sideband

    # Inverse FFT of the isolated sideband, then shift it to baseband.
    band_image = np.fft.ifft2(np.fft.ifftshift(isolated))
    x = np.arange(w)[None, :]
    baseband = band_image * np.exp(-2j * np.pi * CARRIER_BIN * x / w)
    magnitude = np.abs(baseband)

    low, high = np.percentile(magnitude, [1.0, 99.8])
    normalized = np.clip((magnitude - low) / (high - low + 1e-12), 0, 1)
    threshold = otsu_threshold(normalized)
    text_mask = normalized > threshold

    recovered = rgb.copy()
    recovered[text_mask, :] = 0
    Image.fromarray(np.uint8(np.clip(recovered, 0, 255)), "RGB").save("recovered.png")
    Image.fromarray(np.uint8(text_mask * 255), "L").save("recovered_mask.png")
    print(f"Otsu threshold: {threshold:.4f}")
    print("Wrote recovered.png and recovered_mask.png")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python solve.py challenge.png")
    main(sys.argv[1])
