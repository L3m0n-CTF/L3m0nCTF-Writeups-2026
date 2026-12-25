# Knight's Gambit — Organizer Notes (L3m0n CTF 2026)

**Category:** Misc / Chess   **Difficulty:** Easy–Medium
**Give players:** only `knights_gambit` (static, stripped x86-64 Linux). No server needed.
**Flag:** `L3m0n{ch3ckm4t3_1n_th33_f0rc3d_m0v3s}`

## Suggested description
> A grandmaster locked his vault with a single game. Deliver checkmate in 3 moves and it opens.
> Run it. Play it. (No server. Just you and the board.)

## How it plays
Interactive terminal chess: prints the board, validates every move (full legal-move checking), and the
opponent replies. Moves are typed as e.g. `f1c4`. Player has 3 moves to mate.

## Intended solve
1. Run the binary, copy the board into Stockfish / lichess analysis / python-chess.
   Position: `1nb5/r1q2Bb1/p2p1pP1/2k1p1P1/4P3/P3NP2/R1P3K1/5QNr w - - 2 27`
2. Unique forced mate in 3: `Qf1-c4+` (Kc5-b6 forced), `Ra2-b2+` (Kb6-a5 forced), `Qc4-b4#`.
3. Type `f1c4`, `a2b2`, `c4b4` in the game. Flag prints on checkmate.

## Why the only route is playing chess
- The flag is encrypted; the key = stretched hash of (position + the exact game moves). It is never
  stored in plaintext and there is no compare to patch. Decompiling gives no flag.
- Key derivation only runs on a real checkmate and costs ~0.35 s per try, so blindly brute-forcing
  move strings (millions of attempts) is impractical. The only cheap path is finding the one mating line,
  which is exactly solving the chess puzzle.
- The mate is unique (exhaustively verified), so no alternative mating line exists.
- Move generator was cross-checked against python-chess on 600 random positions (0 mismatches).

## Honest caveat
Using a chess engine (Stockfish) to find the mate counts as "playing chess" here. If you want players to
out-think an engine, use a composed/longer puzzle (mate-in-5+, or a quiet-move puzzle).

## Customising
Edit FEN / HISTORY / FLAG in `gen.py` (HISTORY = every ply: your move, forced reply, ...). Your puzzle
needs a unique mate with forced replies. Then:
    python3 gen.py && gcc -O2 -static -s -o knights_gambit chess_ctf.c
Note: castling and en passant are not implemented (not needed for this puzzle).

## Solver

- [solve.py](solve.py)
