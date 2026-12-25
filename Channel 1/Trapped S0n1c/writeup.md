# Sonic Challenge: [challenge name]

## Challenge description

we are given a sonic game (windows exe) and in the level there's a gate (a tree) blocking the way to the flag. theres a button that opens it, but the gate only stays open while you're standing on the button. step off and it closes again. so this is a memory editing challenge and the tool is Cheat Engine.

#### Author - K4n1SH

## Recon

played around a bit first. stepping on the button makes the tree move out of the way, and stepping off makes it close. nothing else seems to change, so theres a single flag in memory like gate_open that flips between 0 and 1 depending on the button.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Trapped%20S0n1c/img/image.png)

since its just on/off, theres no counter to track like rings or score. its a boolean, which is stored as 1 byte, so thats what we scan for.

## What is Cheat Engine

cheat engine is basically a memory scanner. a running game keeps its state as numbers in RAM, CE lets you search for a value, narrow the results down while the game changes it, then overwrite it while the game is running.

## Using it

open Cheat Engine, click the computer icon top left and pick the game process

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Trapped%20S0n1c/img/image-1.png)


gate is closed right now so first scan is value `0`, type `1 Byte`, scan type `Exact Value`, hit First Scan. this gives a huge list, thats normal for a bool

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Trapped%20S0n1c/img/image-2.png)

step on the button so the gate opens. in CE switch the value to `1` and hit Next Scan. list shrinks a lot

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Trapped%20S0n1c/img/image-3.png)

step off so the gate closes, scan for `0` again. then back on the button, scan `1`. repeat this 4 or 5 times. you can also use `Changed value` and `Unchanged value` while standing still to throw out random junk

once you're down to a few addresses, double click them to push them into the bottom table. toggle the button a couple more times and watch which one flips between 0 and 1 in sync with the gate

standing away from the button, set that value to `1`. if the game keeps resetting it back to 0, tick the checkbox next to the address to freeze it at 1

alt tab back and the gate should be open with you nowhere near the button
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Trapped%20S0n1c/img/Solve.bmp)

## Getting the flag

walked through the open gate and reached [flag location], flag shows up:

L3m0n{sp1n_d4sh_thr0ugh_th3_b00l34n}

## Flag

L3m0n{sp1n_d4sh_thr0ugh_th3_b00l34n}
