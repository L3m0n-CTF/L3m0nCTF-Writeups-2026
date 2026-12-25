# Writeup: Thalaivar-uh Nirandharam!

**Category:** OSINT
**Difficulty:** not provided
**Author:** BabaYaga

---

## Challenge overview

A tribute site for Rajinikanth's birthday, 12 December 2026. The site never states the task. The player has to:

1. read the clue in the punch dialogue,
2. pass a six-question MCQ gate about the man,
3. then "roll the credits": type every Tamil film in which Rajinikanth plays the lead, one per line, in release order.

The flag comes from the server's `FLAG` environment variable and is sealed under a key that only the correct film sequence produces. Nothing in the page reveals it.

---

## Solution, step by step

1. **Enter.** Press **உள்ளே வா / Enter**. The music starts.
2. **The decoration is not the answer.** The hero mosaic, the reel of stills and the dissolving faces are atmosphere. The posters and stills deliberately mix in Hindi, Telugu, Kannada, English and cameo films, so the answer set cannot be read off them.
3. **The clue (vaakku section).**
   > "Naan eppo varuven, eppadi varuven-nu yaarukkum theriyaadhu… aana neenga — ovvoru thadavaiyum, naan vandha varisaiyila — therinjirukkanum."
   > (Nobody knows when or how I will come… but you must know every time I came, in the order I came.)

   Read together with the final stage ("The credits never rolled." under a pre-filled *Starring Rajinikanth*), this says: list his films, his "comings", in order.
4. **Trial: six MCQs.** One wrong answer resets to question 1.

   | # | Question | Answer |
   |---|---|---|
   | 1 | Buses he punched tickets on | B. Bangalore Transport Service |
   | 2 | Director who named him "Rajinikanth" | C. K. Balachander |
   | 3 | "Naan oru thadava sonna…" — who says it | B. Manik Baashha |
   | 4 | The robot built by Vaseegaran | A. Chitti |
   | 5 | His 100th film, as a saint | B. Sri Raghavendrar |
   | 6 | Honour conferred for the year 2019 | D. Dadasaheb Phalke Award |

5. **The OSINT.** Take English Wikipedia's *Rajinikanth filmography* and keep the rows where the language is Tamil. Drop:
   - guest appearances: Paavathin Sambalam, Thaayillamal Naan Illai, Natchathiram, Nandri Meendum Varuga, Agni Sakshi, Uruvangal Maralam, Yaar?, Kodai Mazhai, Manathil Urudhi Vendum, Periya Idathu Pillai;
   - extended cameos: Valli, Kuselan, Lal Salaam;
   - the documentary Cinema Veeran;
   - unreleased films: Dharman, the RK × KH film.

   Order the rest by Tamil release date, checking each film's own article. Result: **112 films**, from *Apoorva Raagangal* (1975) to *Jailer 2* (2026). See [answer_list.txt](answer_list.txt).
6. **Roll the credits.** Paste the list and press **Roll credits**. The credits roll and the flag appears.

---

## What the checker accepts (`source/src/lib/reel.js`)

- **Ignored:** line numbers ("12. "), bullets, a leading or trailing year ("1995 - Baashha", "Baashha (1995)"), blank lines, case and punctuation.
- **Spelling folded:** zh→l, th→t, dh→d, ph/bh/kh/gh/sh/ch→p/b/k/g/s/c, ee→i, oo→u, w→v, aiy→ay, h dropped, doubled letters collapsed. Extra aliases live in `source/research/answer.py` (`EXTRA_ALIASES`); there are 159 aliases in total.
- **Diwali 1978 tie:** *Aval Appadithan*, *Thai Meethu Sathiyam* and *Thappu Thalangal* share a release date, so any order of the three is accepted.
- **Allaudinaum Arputha Vilakkum:** its Tamil release was 8 June 1979, taken from the film's article because the filmography table has no date. It is accepted after *Ninaithale Inikkum* (its date position) or after *Kuppathu Raja* (its position in Wikipedia's table).
- **Strict on content:** an unknown, missing, extra or misplaced film fails the whole reel. There is no per-line feedback.

## Solver

- [solve.py](solve.py)
