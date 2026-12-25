# The Missing Link — intended solution

## Overview and starting point

The player receives a courier story and `missing link.jpg`. The task is to identify the photographed building's street address and submit its number and road name. Start with the story's bakery, shopping hubs, and wordplay, then use the image to check the candidate street and entrance.

## Investigation

1. **Establish the city.** Inspect the blue sign at the left edge of the photo. Tamil script and a fragment of a Chennai postal address point to Chennai, Tamil Nadu. The image also shows a directory board at a multi-tenant commercial entrance under a dense tree canopy. Do not rely on automatic OCR alone; the sign is small and partly obscured.
2. **Find the bakery.** Interpret “fresh loaf of warm bread” as the Hot Breads bakery. A useful query is `Hot Breads Mount Road Chennai`; the [official Hot Breads store list](https://hotbreads.com/pages/store-location) lists its Mount Road branch. In the author's intended triangulation, this is the west vertex.
3. **Find the shopping hubs.** Search `Spencer Plaza Chennai` and `Express Avenue Chennai`. These are the two shopping landmarks in the story. Locate them with Hot Breads on a street map. The [public route-map PDF](https://www.sundaramhome.in/uploads/investorinfo/333/24th_AGM_Notice_-2023.pdf) also shows Spencer Plaza, Express Avenue, and the surrounding roads.
4. **Name the middle road.** Examine the corridor between the three intended landmarks. The road running through the search area is Pattullos Road. The wording “pat-down” plus “two losses” is a phonetic nudge toward *Pattullos*. A useful query is `Pattullos Road Spencer Plaza Express Avenue Chennai`; an [Express Avenue venue listing](https://in.bookmyshow.com/explore/c/venues/express-avenue-pattullos-chennai/ytro) independently places the mall on that road.
5. **Match the building.** Follow Pattullos Road using [Google Maps / Street View](https://www.google.com/maps/search/?api=1&query=20%20Pattullos%20Road%2C%20Chennai). Compare the photo's curved upper facade, white exterior, dense tree canopy, blue roadside sign, directory board, and gate/entrance. The author identified the matching entrance as number **20**, Pattullos Road, Thousand Lights, Chennai, Tamil Nadu 600002. Confirm the entrance number in current imagery rather than inferring it from nearby addresses.

## Flag derivation

Use building number `20` and road name `Pattullos Road`, lowercased with spaces replaced by underscores:

`flag{20_pattullos_road}`

## Organizer verification note

This writeup follows the supplied author solution. The local source files and public text references support the city and road search path. The exact Street View frame and door number 20 were not independently captured during packaging; recheck them before the CTF. A nearby address or another business's unit number is not a substitute for checking the pictured entrance.
