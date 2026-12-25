# Where Am I?

**Category:** OSINT · **Author:** Kenin

## Challenge

Players are given a single GeoGuessr Street View screenshot showing a dusty rural roadside scene under a slightly hazy warm sky with a `PLACE YOUR PIN ON THE MAP` minimap panel (`© 2023 Google`, `Map data ©2024`) covering Europe, Africa, and South America in the bottom-right corner.

## Visual & GeoGuessr identification

1. Inspecting the image metadata and PNG chunks reveals no hidden text chunks, embedded archives, or trailing bytes — this is pure GeoGuessr-style geolocation rather than file forensics.
2. Key visual clues in the frame:
   - The minimap viewport (`Map data ©2024`) centers across Africa and Europe, narrowing candidate Street View coverage.
   - The top-left sky exhibits a faint horizontal stitching tear / camera seam — a classic GeoGuessr visual signature known as the **Senegal rift** on Google Street View Gen 3/4 imagery, paired with dry reddish-tan West African vegetation and sandy verge.
3. Identifying the country as **Senegal** gives the flag.

## Flag

Recorded in the author package (`solution/flag.txt`):

```text
L3m0n{Senegal}
```
