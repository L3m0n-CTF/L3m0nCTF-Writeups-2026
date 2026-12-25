# Overflapped

## Challenge description

we are given a flappy bird style unity game (windows exe) and the description says nobody has ever seen a flag come out of it, you would need to be a very patient player, or be smarter about the score. it also warns that not everything that looks like a flag is one. so this is a memory editing challenge again and the tool is Cheat Engine.

#### Author - K4n1SH

## Recon

launched the game and played a few rounds. score goes up by 1 every time you pass a pipe, and the score is shown at the top. hitting a pipe or the ground ends the game and shows a restart button.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-1.png)

the hint says patient player, so the flag probably needs a really big score. an int is 4 bytes and tops out at 2147483647, nobody is flapping through two billion pipes. but if the score is a normal signed int, we dont need to play that long, we just need to get it to the max value and push it over by one.

## Finding the score in memory

1. open Cheat Engine, click the computer icon and pick the game process

2. score is 0 right now, first scan: value `0`, type `4 Bytes`, scan type `Exact Value`, First Scan. huge list, normal

3. pass one pipe so the score says `1`, type `1` in CE and hit Next Scan

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image.png)

4. repeat for 2, 3, 4. after 3 or 4 rounds you are down to one or two addresses. add them to the bottom table and the one that follows your score is the real one
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-2.png)
5. dont restart the game after this, restarting reloads the scene and the address moves

## The overflow

first thing most people try is a big number, and heres the trap. setting the score to something negative like `-5` and passing a pipe does pop up a flag, but its the fake one. the game only gives the real flag if the value was exactly the int max right before the increment.

so double click the value in the table and set it to:

2147483647
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-3.png)
that is `7FFFFFFF`, the biggest positive signed 32 bit int. now just pass one more pipe. the game does `score + 1`, which wraps around to `-2147483648` (`80000000`), and the check for the overflow fires.

## Flag
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-4.png)
L3m0n{2147483647_p1p3s_l4t3r}



## Unintended solves/ fake flag
After realising its a classic BoF, ppl tend to spam a large number, which might not work, since i have added a second layer to check if the overflow is controlled or spam. which can be viewed in the code using DNSPY (since its mono build).
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-6.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-7.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-8.png)
this check makes sure the over flow is as intended INT_MAX-1, or gives another fake flag which is 
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/overflapped-%20Finals/img/image-5.png)
