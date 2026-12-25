#!/usr/bin/env python3
# Intended solve: transcribe the board shown by the game into python-chess / Stockfish, find the mate, play it.
import chess, subprocess
fen = "1nb5/r1q2Bb1/p2p1pP1/2k1p1P1/4P3/P3NP2/R1P3K1/5QNr w - - 2 27"   # from the board the game prints
def mate_in(b, n):
    for m in list(b.legal_moves):
        b.push(m)
        if b.is_checkmate(): b.pop(); return m.uci()
        ok = n > 1 and not b.is_stalemate()
        if ok:
            for r in list(b.legal_moves):
                b.push(r); ok = mate_in(b, n-1) is not None; b.pop()
                if not ok: break
        b.pop()
        if ok: return m.uci()
b = chess.Board(fen); moves = []
for n in (3, 2, 1):
    mv = mate_in(b, n); moves.append(mv); b.push_uci(mv)
    if n > 1: b.push(next(iter(b.legal_moves)))
print("mating moves:", moves)
print(subprocess.run(["./knights_gambit"], input="\n".join(moves)+"\n", capture_output=True, text=True).stdout[-80:])
