# Resort

**Category:** OSINT

## Solution

### 1. Locate the anchor

Read the exact coordinates from the challenge's map link:

```text
34.0072746, 75.3201904
```

The clue specifies a resort about 1,180 metres away in a straight line, not by road. Search the surrounding area in a map service and compare candidate resort coordinates using great-circle distance.

### 2. Confirm the candidate

The matching resort is **Island**, at:

```text
34.0177505, 75.3183998
```

Calculate the distance with the haversine formula. For latitudes and longitudes in radians, let `a = sin^2(DeltaLat/2) + cos(lat1) * cos(lat2) * sin^2(DeltaLon/2)` and `d = 2 * R * asin(sqrt(a))`, using `R = 6,371,000 m`. The result is approximately 1,176.5 metres, consistent with the rounded 1,180-metre clue.

### 3. Calculate the flag

The challenge asks for the resort name in uppercase before hashing:

```text
MD5("ISLAND") = bffc21a7b2365fe867f5c7ca1277ea0a
```

## Flag

`L3m0n{bffc21a7b2365fe867f5c7ca1277ea0a}`
