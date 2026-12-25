

Domain: Misc
Author: idk\_a\_good\_username
Difficulty: Mid



Challenge Title:
When the Crystal Remembers

Player Facing Description:
Some numbers are born knowing the exact second they came into existence.

Others simply wait inside the server, silent and overlooked.

A single such winter crystal still drifts through the server — precise, unchanging, carrying the breath of the moment it was forged in the old calendar of the epoch.

Only when that breath is spoken back, letter for letter, will the frost finally crack.

Feed that into \[author redacted]



Solution:
Find the correct snowflake, which is the server id's snowflake (1443953466467684465). Find the correct author (https://discord.com/users/761130642602852383). Go to the github account linked to this account. You will find a repo called snowflake wherer the link and a checker file is given. Input the snowflake into https://snowsta.mp/?l=en-us\&z=bq\&f=b9njypzbow-b5t which will give you (ISO 8601 - 2025-11-28T13:15:33.764Z). Run the checker file which will ask you for input (ISO 8601 and snowflake). If the correct details are given, the flag will be given. (L3m0n{bff59c33ab8bfa6158b8a2432909b27a}).

How the Challenge Was Created

Selecting the Snowflake
A real Discord snowflake was chosen so that its embedded timestamp would be unique and
verifiable.

The snowflake used in the final version of the challenge is:
1443953466467684465

Extracting the Timestamp
Using the public tool https://snowsta.mp (or any correct Discord snowflake decoder), the creation time
was extracted:
ISO 8601 : 2025-11-28T13:15:33.764Z

Flag Derivation Logic
The flag is generated deterministically with the following method:

payload = ISO-8601 + "|" + snowflake
flag = "L3m0n{" + SHA256(payload)\[0:32] + "}"

Example:
2025-11-28T13:15:33.764Z|1443953466467684465
→ L3m0n{bff59c33ab8bfa6158b8a2432909b27a}

The Checker Tool
A small interactive C program was written that:
• Prompts the player for an ISO-8601 timestamp and a snowflake
• Concatenates them with a pipe character
• Computes SHA-256 and prints the first 32 hex characters as the flag

The binary (or source) was placed in a public GitHub repository. The challenge description cryptically
points players toward users who have the “Author” tag, encouraging them to inspect those accounts /
repositories.

