# The Unknown Man — Writeup

## Challenge overview

This OSINT challenge asks participants to identify a man buried as “Unknown Man” and find the date on an old fingerprint card that helped confirm his identity. The submission format is `L3m0n{FIRST_LAST_YYYYMMDD}`.

## Starting point

The challenge gives three useful leads: a mother and daughter cared for the unknown man's grave; the daughter recalled that her mother “would have been 99 years old on this very day”; and an online memorial reportedly lists Alaska as the man's birthplace. The challenge draft does not preserve the memorial URL or the original search transcript, so the exact first search cannot be reproduced from the project files alone.

The author-provided screenshots document the browser trail. The first screenshot shows the broad query `unknown man found dead near Alaska`; its AI Overview lists unrelated recent cases and is a noisy lead, not evidence. The second shows a Google result titled **“Stephen Earl Boice (1936–1976) - Memorial Find a Grave”** alongside an AI-generated summary. Treat the screenshot as a record of what appeared in the browser; verify claims against the memorial and official release. The third screenshot is the participant prompt.

![Broad search for an unknown man found dead near Alaska; overview contains unrelated results](reference-screenshots/01-search-unknown-man-alaska.png)

![Search result showing a Find a Grave memorial for Stephen Earl Boice](reference-screenshots/02-search-result-boice-memorial.png)

![Participant challenge prompt](reference-screenshots/03-challenge-prompt.png)

## Investigation

1. The captured broad query is `unknown man found dead near Alaska`. Its screenshot demonstrates noisy search results; the recent Alaska cases shown are unrelated. Do not rely on the AI Overview as evidence.
2. Narrow the search around the grave-care and birthday clues, for example `"would have been 99 years old" grave daughter unknown man` or `"Unknown Man" grave daughter mother Pierre South Dakota`. These are suggested reproducible queries; the screenshot set does not capture this result page.
3. Search `Stephen Earl Boice Find a Grave 1936 1976` or search Find a Grave's memorials. The second screenshot records a result titled **“Stephen Earl Boice (1936–1976)”**. The screenshot does not show the memorial URL or its birthplace field, so verify those directly before treating the Alaska clue as confirmed.
4. Open the South Dakota state news release, **“Advanced Technology Solves 46-Year-old Missing Person Mystery.”** It explains that the unidentified man was buried at Riverside Cemetery in Pierre as “Unknown Man,” and that Gertrude Stone and later her daughter Cheryl tended the grave.
5. The same release says genetic genealogy produced a potential match for 39-year-old Stephen Earl Boice. It then states that investigators obtained his fingerprint card, collected on February 15, 1962, and that the South Dakota Forensic Laboratory found it matched the prints from the unidentified man.
6. The memorial is a cross-check clue, not the sole identity proof. The state release independently supports the identity and collection date needed for the answer.

## Sources and tools

- South Dakota state release: [Advanced Technology Solves 46-Year-old Missing Person Mystery](https://news.sd.gov/news?id=news_kb_article_view&sysparm_article=KB0040248)
- Secondary reproduction: [Forensic Magazine](https://www.forensicmag.com/597109-Genealogy-Fingerprints-Confirm-Man-s-Identity-46-Years-After-Body-Found-in-Missouri-River/)
- Search engine queries shown above; no specialized or restricted-access tool is required.

## Flag derivation

- First name: `Stephen`
- Last name: `Boice` (omit the middle name, as required by `FIRST_LAST`)
- Fingerprint-card collection date: February 15, 1962 → `19620215`

Final flag: `L3m0n{STEPHEN_BOICE_19620215}`
