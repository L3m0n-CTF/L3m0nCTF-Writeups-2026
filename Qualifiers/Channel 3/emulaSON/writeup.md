# emulaSON

**Category:** Reverse engineering

## Solution

The binary validates a 32-byte input by running an instruction tape through a custom eight-register VM. Its opcodes depend on the program counter and a mutable eight-byte state, so the tape cannot be interpreted with a static opcode table. A `ptrace(PTRACE_TRACEME)` check also changes the initial state when a debugger is attached.

### 1. Recover the VM rules

For an instruction byte `op` at program counter `pc`, the VM selects a state index and decodes the operation as:

```text
idx = op & 7
real_op = (op xor state[idx] xor (pc & 0xff)) & 0x1f
```

The initial state is `[0x53, 0x4f, 0x4e, 0x11, 0x22, 0x33, 0x44, 0x55]`. The instruction handlers cover input/output, register arithmetic and bitwise operations, rotations, swaps, immediate values, comparisons, increments/decrements, masking, no-op, and halt.

After a non-halt instruction with operands `a` and `b`, update the state as follows:

```text
state[(idx + 1) & 7] ^= (real_op + a) & 0xff
state[(idx + 3) & 7] = (state[(idx + 3) & 7] + b) & 0xff
```

Reproduce these transitions exactly when interpreting the tape; avoid the anti-debugging path, which XORs `state[0]` with `0xff`.

### 2. Undo the output transformation

The VM output is passed through a four-round Feistel-style transform keyed by the bytes `SON`. Reverse the rounds in reverse order to obtain the target VM output. In each round, the bytewise round function rotates a byte by `(round + byte_index) mod 7 + 1`, then XORs the corresponding key byte.

### 3. Recover the input

Re-host the VM's instruction semantics and run the fixed tape against candidate input bytes. Because the output for position `i` depends only on the input prefix through `i`, recover the input from left to right by testing printable ASCII bytes (0x20-0x7e) against the corresponding target output byte.

Finally, submit the recovered 32-byte value to the challenge binary outside a debugger. It should print `Access Granted`.

## Flag

`L3m0n{0d2bbd654d34219219e49382f2171cea}`

## Solver

- Solver script: [solve.py](solve.py) (`python3 solve.py`)
