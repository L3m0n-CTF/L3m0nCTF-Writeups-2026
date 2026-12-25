# Pac-mann

## Challenge

we get a pac-man game (unity, windows). the description says the ghosts left the walls and pac-man never got the memo, and to check the corners because they left a few things behind. so the flag is somewhere outside the maze, and pac-man cant get out by just playing.

#### Author - K4n1SH

## Recon

played it for a bit. pac-man only turns at cell edges, the dots are evenly spaced and he stops flush against walls. that smells like a tile grid, same as the original arcade game, where the maze is basically a grid of tiles and the game checks what's on the tile you're standing on.

so if the game checks "is this cell a wall" every step, the grid has to be sitting in the game files somewhere.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-5.png)

## Finding the grid

its a unity build, so the map cant be inside the exe, it has to be a data file. a grid is just rows and columns of numbers, so the easy way to store it is a csv, which unity imports as a TextAsset. it lives in `pac-man_Data/sharedassets0.assets`. there are two ways to get it out.

**Option 1: AssetRipper**

open the `pac-man_Data` folder in AssetRipper, go to `sharedassets0.assets` and look for the TextAsset called `maze_grid_big_1`. the name pretty much gives it away. export it and you have the csv.

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-1.png)

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-2.png)

```python
import re

data = open("sharedassets0.assets", "rb").read()

# the csv is stored as plain text: rows of 0/1 separated by commas
m = re.search(rb'(?:[01],){10,}[01](?:\r?\n(?:[01],)+[01])+', data)

open("maze.csv", "wb").write(m.group(0))
print(m.group(0).decode())

```
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-4.png)

## Reading the map

the real maze is only the middle bit (cols 4 to 23, rows 4 to 14) with a wall border around it. but out in the walls there are 4 sealed pockets of 0s that you cant reach from inside:

- top: cols 13-15, rows 1-3
- right: cols 24-26, rows 4-6
- left corridor: col 2, rows 3-15
- bottom room: cols 4-15, rows 15-17

thats the corners from the description. the game uses these same col and row numbers as pac-mans position, so now we know where he has to go.

## Way 1: Cheat Engine

pac-mans x and y are plain floats in grid units, starting around x=13, y=11.

1. attach CE to the game, scan Float, exact value 13
2. move around, then use changed / unchanged scans until a couple of addresses are left.  move left, change to bigger than or smaller than until u find the address.
3. the one that changes when going left and right is x, up and down is y
3. overwrite them with a cell from a pocket, like x=14 y=2 for the top one

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-6.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-7.png)

dont bother scanning the score, its stored xored with a constant so the number on screen wont match anything. also land on a 0 cell, if you put him inside a wall the game respawns him.
This is a tedious process, and might take a lot of decompiling, this is solvable using CE, but not recommended, again its a dnspy solvable challenge.

## Way 2: dnSpy

its a mono build so we can just remove the walls instead. open `Assembly-CSharp.dll` (from `pac-man_Data/Managed`) in dnSpy, go to `Maze.IsWall`, edit method and make it
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-8.png)

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-9.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-10.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-11.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-12.png)

return false;

compile, save module, run the game. now walls dont exist, so walk straight out into each pocket. (back up the dll first.)

![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-13.png)
![alt text](https://raw.githubusercontent.com/Kanish1411/L3m0n-2026-Writeups/main/pac-man%21%21%21%21%20-%20Finals/img/image-14.png)

## Flag

after getting out to the pockets and picking up what the ghosts left, the flag shows up:

L3m0n{w4kk4_w4kk4_0ut_0f_m4p}

Although its solvable using CE, to teleport the character, it is very hard, and annoying, since the script teleports the pacman to center if the location u enter is not a valid zone (ie- 0)
