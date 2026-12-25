# Timmy on Wheels: Writeup

**Category:** Reverse Engineering / Game Hacking
**Tools:** dnSpy (or dnSpyEx), Python 3

## Overview

You get a Unity game: a Happy Wheels-style bike with a ragdoll rider. There's a ramp, and high above it a platform with the flag. However hard you ride, the bike can't get anywhere near it. Your best jump tops out around 5–8 units, and the platform is at 20. The game is rigged so it can't be won by playing fairly.

## Recon

The game folder contains `<Game>_Data/Managed/Assembly-CSharp.dll`, so this is a **Mono** build. All the game logic is compiled .NET code, which means dnSpy can decompile it into readable C#.

Open `Assembly-CSharp.dll` in dnSpy and expand the `-` (global) namespace. There are five classes:

- `BikeController`: movement, hop, physics limits
- `FlagZone`: the trigger on the platform
- `RiderHead`: crash detection
- `CameraFollow`: the camera
- `GameInput`: input helper

## Reading FlagZone

`FlagZone.OnTriggerEnter2D` decides what you get when you reach the platform:

```csharp
if (bike.crashed) flag = DebugFlag;
else if (bike.Slip > 1f) flag = Decode(F0);
else if (Physics2D.gravity.y > -9.8f) flag = Decode(F1);
else flag = Decode(EncodedFlag);
```

So there are four possible outcomes:

1. **Crashed:** the plain-text `DebugFlag`, the same decoy `strings` finds. Fake.
2. **`Slip > 1`:** `F0`. Fake.
3. **Gravity weaker than normal:** `F1`. Fake.
4. **Otherwise:** `EncodedFlag`, which is the real one.

`Decode` XORs the bytes with an xorshift32 keystream. The seed is built from the static fields `A = 20`, `B = 1337` and `Salt = 0xB1CEB1CE`.

## Reading BikeController

**The hop**, in `Update`:

```csharp
if (!crashed && !jumped && Grounded() && GameInput.Down(KeyCode.Space))
{
    jumped = true;
    rb.AddForce(Vector2.up * 6f, ForceMode2D.Impulse);
}
```

`JumpForce` is declared as a `const`, so the compiler wrote the literal `6f` into the code. **Editing the const field in dnSpy does nothing**, because the method has to be patched. You only get one hop, and only from the ground, so resetting `jumped` in Cheat Engine doesn't help either.

**`FixedUpdate`** re-applies the limits every physics step:

- It forces gravity back to `-9.81` (which kills Cheat Engine edits to gravity).
- It resets `gravityScale` to 1 on every body.
- It clamps horizontal speed.
- It contains the check that sets `Slip`:

```csharp
if (!crashed && v.y > 13f) slip = 1.7f;
```

If the bike ever moves upward faster than 13 m/s, `slip` gets set and you'll receive fake flag `F0`.

To reach y = 20 you need roughly 18 m/s of upward speed, so a bigger jump alone always trips this check.

## Traps

| What you did | What you get |
|---|---|
| Patched only the jump force | Reach the platform, trip the `Slip` check, get `F0` |
| Patched gravity | `FlagZone` notices the weaker gravity, get `F1` |
| Ran `strings` on the build | The `DebugFlag` decoy |
| Crashed and got flung onto the platform | The `DebugFlag` decoy |

## Solution 1: Patch the game (intended)

### Step 1: Increase the jump force

In `BikeController.Update`, right-click → **Edit Method (C#)…** and change `6f` to something like `40f`. Click **Compile**.

> If dnSpy's C# compiler complains about missing references, use **Edit IL Instructions** instead. Find `ldc.r4 6` just before the `AddForce` call and change the operand to `40`.

### Step 2: Remove the slip check

In `BikeController.FixedUpdate`, delete the line:

```csharp
if (!crashed && v.y > 13f) slip = 1.7f;
```

Or change `13f` to `1000f`. Compile.

> In the IL, this is the `ldc.r4 13` comparison followed by a store to `slip`. You can NOP the store, or change `13` to `1000`.

### Step 3: Save

Go to **File → Save Module…** and overwrite `Assembly-CSharp.dll`. Make a backup first.

### Step 4: Play

Ride up the ramp, hop at the lip, and land on the platform without crashing. Don't touch gravity.

```
you made the leap
L3m0n{gr4v1ty_1s_ju5t_4_sugg3st10n}
```

## Flag

```
L3m0n{gr4v1ty_1s_ju5t_4_sugg3st10n}
```
