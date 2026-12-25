#!/usr/bin/env python3
"""Recover the flag using only the supplied MP4 and standard local tools."""

from __future__ import annotations

import argparse
import struct
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


DEFAULT_MEDIA = Path(__file__).resolve().with_name("yolo.mp4")
CLUE_FORMAT = ">4sB16sIIHHHHH"


def boxes(data: bytes, start: int = 0, end: int | None = None):
    end = len(data) if end is None else end
    offset = start
    while offset + 8 <= end:
        size, kind = struct.unpack_from(">I4s", data, offset)
        header = 8
        if size == 1:
            size = struct.unpack_from(">Q", data, offset + 8)[0]
            header = 16
        elif size == 0:
            size = end - offset
        if size < header or offset + size > end:
            raise ValueError(f"invalid MP4 box {kind!r}")
        yield kind, data[offset + header : offset + size]
        offset += size
    if offset != end:
        raise ValueError("malformed MP4 box list")


def read_clue(path: Path):
    data = path.read_bytes()
    moov = next(payload for kind, payload in boxes(data) if kind == b"moov")
    udta = next(payload for kind, payload in boxes(moov) if kind == b"udta")
    clue = next(payload for kind, payload in boxes(udta) if kind == b"ctfd")
    if len(clue) != struct.calcsize(CLUE_FORMAT):
        raise ValueError("unexpected challenge clue size")
    (
        magic,
        version,
        uuid,
        start,
        sample_rate,
        bit_samples,
        f0,
        f1,
        preamble,
        key_bits,
    ) = struct.unpack(CLUE_FORMAT, clue)
    if magic != b"SBH1" or version != 1 or key_bits != 256 or sample_rate != 48000:
        raise ValueError("unsupported challenge clue")
    return uuid, start, sample_rate, bit_samples, f0, f1, preamble, key_bits


def unescape_rbsp(data: bytes) -> bytes:
    out = bytearray()
    zeros = 0
    i = 0
    while i < len(data):
        byte = data[i]
        if zeros >= 2 and byte == 3:
            i += 1
            zeros = 0
            continue
        out.append(byte)
        zeros = zeros + 1 if byte == 0 else 0
        i += 1
    return bytes(out)


def annexb_nals(data: bytes):
    starts = []
    i = 0
    while i < len(data) - 3:
        if data[i : i + 4] == b"\x00\x00\x00\x01":
            starts.append((i, 4))
            i += 4
        elif data[i : i + 3] == b"\x00\x00\x01":
            starts.append((i, 3))
            i += 3
        else:
            i += 1
    for index, (offset, prefix) in enumerate(starts):
        end = starts[index + 1][0] if index + 1 < len(starts) else len(data)
        nal = data[offset + prefix : end]
        if nal:
            yield nal


def find_sei(media: Path, uuid: bytes) -> bytes:
    with tempfile.TemporaryDirectory(prefix="sherubhai-solve-") as temp:
        elementary = Path(temp) / "video.h264"
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(media),
                "-map", "0:v:0", "-c:v", "copy", "-bsf:v", "h264_mp4toannexb",
                "-f", "h264", str(elementary),
            ],
            check=True,
        )
        for nal in annexb_nals(elementary.read_bytes()):
            if nal[0] & 0x1F != 6:
                continue
            rbsp = unescape_rbsp(nal[1:])
            offset = 0
            while offset < len(rbsp):
                if rbsp[offset] == 0x80:
                    break
                payload_type = 0
                while offset < len(rbsp) and rbsp[offset] == 255:
                    payload_type += 255
                    offset += 1
                if offset >= len(rbsp):
                    break
                payload_type += rbsp[offset]
                offset += 1
                payload_size = 0
                while offset < len(rbsp) and rbsp[offset] == 255:
                    payload_size += 255
                    offset += 1
                if offset >= len(rbsp):
                    break
                payload_size += rbsp[offset]
                offset += 1
                payload = rbsp[offset : offset + payload_size]
                offset += payload_size
                if payload_type == 5 and payload.startswith(uuid):
                    return payload[len(uuid) :]
    raise ValueError("matching H.264 user-data SEI not found")


def decode_key(
    media: Path,
    start: int,
    sample_rate: int,
    bit_samples: int,
    f0: int,
    f1: int,
    preamble: int,
    key_bits: int,
) -> bytes:
    with tempfile.TemporaryDirectory(prefix="sherubhai-audio-") as temp:
        raw_audio = Path(temp) / "audio.pcm"
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y", "-i", str(media),
                "-map", "0:a:0", "-ac", "2", "-ar", str(sample_rate),
                "-f", "s16le", str(raw_audio),
            ],
            check=True,
        )
        pcm = np.fromfile(raw_audio, dtype="<i2")
    stereo = pcm.reshape(-1, 2).astype(np.float64)
    bits = []
    for slot in range(16 + key_bits):
        begin = start + slot * bit_samples
        end = begin + bit_samples
        if end > len(stereo):
            raise ValueError("audio ended before the complete key signal")
        signal = stereo[begin:end, 0] - stereo[begin:end, 1]
        window = np.hanning(bit_samples)
        spectrum = np.abs(np.fft.rfft(signal * window))
        frequencies = np.fft.rfftfreq(bit_samples, d=1 / sample_rate)

        def magnitude(target: int) -> float:
            mask = np.abs(frequencies - target) <= 100
            return float(np.max(spectrum[mask]))

        bits.append(int(magnitude(f1) > magnitude(f0)))

    preamble_bits = bits[:16]
    recovered_preamble = sum(bit << (15 - i) for i, bit in enumerate(preamble_bits))
    if recovered_preamble != preamble:
        raise ValueError(
            f"audio preamble mismatch ({recovered_preamble:04x}); "
            "signal may have been transcoded"
        )
    key = bytearray()
    for offset in range(16, 16 + key_bits, 8):
        value = sum(bits[offset + i] << (7 - i) for i in range(8))
        key.append(value)
    return bytes(key)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("media", nargs="?", type=Path, default=DEFAULT_MEDIA)
    args = parser.parse_args()
    uuid, start, sample_rate, bit_samples, f0, f1, preamble, key_bits = read_clue(
        args.media
    )
    payload = find_sei(args.media, uuid)
    if not payload.startswith(b"SBH2") or len(payload) < 4 + 12 + 16:
        raise ValueError("malformed encrypted SEI payload")
    nonce = payload[4:16]
    ciphertext = payload[16:]
    key = decode_key(
        args.media, start, sample_rate, bit_samples, f0, f1, preamble, key_bits
    )
    flag = AESGCM(key).decrypt(nonce, ciphertext, None)
    print(flag.decode("utf-8"))


if __name__ == "__main__":
    main()
