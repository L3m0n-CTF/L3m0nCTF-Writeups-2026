Challenge 8 - Off the Hook
Official solution summary (AUTHOR ONLY - do not ship)
Generated 2026-09-20

FLAG
    L3m0n{3bd33cb51e2a17349a261f84ae5fb0de}

HIDDEN TRANSFORMATION
    every DTMF frequency displaced by a single constant:
        f_transmitted = f_standard + -67 Hz

    transmitted low group   630, 703, 785, 874
    transmitted high group  1142, 1269, 1410   (1633 + -67 is never keyed)

ENCODING CHAIN
    flag -> 3-digit zero-padded decimal ASCII codepoints
         -> framed as  *  <digits>  #
         -> DTMF tone pairs
         -> + -67 Hz on every component
         -> 8000 Hz / 16-bit / mono PCM WAV

KEYPAD SEQUENCE (119 keys)
    *07605110904811012305109810005105109909805304910105009704905
    5051052057097050054049102056052097101053102098048100101125#

DIGIT PAYLOAD (117 digits = 39 characters)
    076 051 109 048 110 123 051 098 100 051 051 099 098 053 049 101 050 097 049 055 051 052 057 097 050 054 049 102 056 052 097 101 053 102 098 048 100 101 125

AUDIO
    27.24 s, 8000 Hz, mono, 16-bit PCM, 217920 samples
    peak 0.7313, rms -10.84 dBFS, 119 tone segments of 146.8-147.6 ms
    measured frequency error vs intent: 0.012 Hz

REPRODUCE
    python generator/generate.py --seed <this instance was not seeded>
    python tools/build_package.py
    python solution/solve.py

The board uses the title **Silent Echo**. Run [solve.py](solve.py) against the bundled [signal.wav](signal.wav). It requires NumPy.
