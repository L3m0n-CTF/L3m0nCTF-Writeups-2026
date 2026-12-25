# No Return Address — solution

## Overview and starting point

The participant receives a photograph of a residential street and a message saying the address was lost “somewhere between the square named for freedom and that street corner.” The task is to recover the house number and street name. The photograph is the only attachment; no account or website is part of the challenge setup.

## Investigation

1. **Reverse-search the photograph.** Upload `No Return Address.png` to Google Lens (or use Google Images’ “Search by image”). Use the whole image first, then focus on the street-sign area if the results are broad. A search result for the supplied image identifies **Hedgedale Way** in the **Liberty Branch** neighborhood of **The Woodlands (Spring), Texas**. A user-supplied capture of that result is in `reverse-search-reference.png`. This result supplies a candidate location, not the house number.

2. **Verify the location on a map.** Search Google Maps for `Hedgedale Way Woodborough Way Spring TX`. Open the junction of **Hedgedale Way** and **Woodborough Way**. In Street View, compare the street sign on the left, the road and sidewalk layout, the red-brick houses on the left, and the light-colored tile-roof house on the right with the challenge image. These features tie the photo to the junction. If Street View imagery has changed, compare the road geometry and houses in satellite view and use the supplied photograph as the fixed reference.

3. **Resolve the wording clue.** Search the nearby map for `Liberty Square Place`. East and West Liberty Square Place connect to Hedgedale Way in the same neighborhood. “Liberty” is the word for freedom; “square” points to Liberty Square Place. This confirms the area identified from the image rather than providing a starting city on its own. [The Woodlands community map](https://www.thewoodlands.com/wp-content/uploads/2020/03/woodlands_maptomodelhomes_2020.pdf) also labels Hedgedale Way and both Liberty Square Place streets.

4. **Determine and check the address.** Follow Woodborough Way from the matched corner and inspect the map's address pins or available property records for the relevant house. Verify the full address as **47 Woodborough Way, Spring, TX 77389**. The [HAR public address record](https://www.har.com/homedetail/47-woodborough-way-spring-tx-77389/12378607) provides an independent check of the number and street. The reverse-search summary and the clue alone do not establish `47`; this address check is necessary.

## Flag derivation

The challenge specifies `L3m0n{house_number_street_name}` with lowercase letters and underscores. Substitute `47` for the house number and `woodborough_way` for the street name.

**Final flag:** `L3m0n{47_woodborough_way}`

No private account access, interaction with residents, or visit to the location is needed.
