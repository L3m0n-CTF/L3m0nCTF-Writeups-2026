# Shed Happens

## Challenge

we get a snake game (unity, windows). the description says this snake has been stuck in the same green box forever eating the same apples, and that there is a vault out there somewhere. so the flag is in a vault we cant normally reach, and the green box is what keeps us in.

#### Author - K4n1SH

## Recon

played a few rounds. the snake lives in a green safe box in the middle of the screen. eat apples and the box slowly shrinks. if the head leaves the box there is a red timer that drains, and when it hits zero you die with "the void got you". the outer border of the arena is a hard wall, touching it says "you hit the wall". there is also a gold apple that gives bonus points, but its just a distraction.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-1.png)

nothing in the normal game ever shows a vault, so its time to read the code. its a unity mono build so dnSpy opens it directly.

## Reading the code

opened `Snakess_Data/Managed/Assembly-CSharp.dll` in dnSpy, only one real class, `SnakeGame`. three things matter.

1. two static fields, `VaultX = 61` and `VaultY = 45`. in `Step` the game checks if the head lands on that exact cell, and if so it switches to the vault state and decodes the flag
2. the arena is `size = safeSize + margin * 2`, which is 20 + 4 * 2 = 28. so the grid is 28 x 28 and the vault is nowhere near inside it
3. two things stop us from going out there:
   - the wall: in `Step`, if the new head position is outside the grid the game calls `Die("you hit the wall")`
   - the counter: in `Update`, `voidLeft` drains while the head is outside the green box, and when it hits 0 the game calls `Die("the void got you")`

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-2.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-3.png)

side note, there are a few fake `L3m0n{...}` flags lying around as plain strings in the dll. dont bother with strings, the real one is stored encoded and only decoded when you hit the vault.

## Removing the two checks

we dont need to touch any values, just stop the game from killing us. two edits:

1. back up the dll first. right click `SnakeGame.Step` > Edit Method (C#) and comment out the bounds check:

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-4.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-5.png)
2. then `SnakeGame.Update` > Edit Method (C#) and comment out the void check:
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-6.png)


compile each one, then File > Save Module.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-7.png)

## Finding the vault

launch the game and drive the snake out of the box and straight through the border, it doesnt die anymore. the timer just counts into negatives, nothing happens.
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-9.png)
once the head is outside the arena the camera follows it, and a `signal: N%` shows up on the hud. the code works it out as 100 minus the distance to the vault (steps across plus steps up), so it goes up the closer you get and hits 100% when you are standing on it. from the start the vault is far up and to the right, so steer to keep that number climbing. no need for the exact coordinates, but they are x=61, y=45 if you want to count.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/Shed%20happens-%20Finals/img/image-10.png)
hit the vault cell and the screen says you found the vault and prints the flag:

L3m0n{sk1n_1s_just_4_s34s0n4l_w4ll}

## Flag

L3m0n{sk1n_1s_just_4_s34s0n4l_w4ll}

