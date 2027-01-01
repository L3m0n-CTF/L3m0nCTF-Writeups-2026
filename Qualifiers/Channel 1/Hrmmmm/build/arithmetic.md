---
title: Arithmetic Reference
classification: public
owner: Reference Desk
updated: 2025-11-20
summary: A short reference for the arithmetic Citrus can do, including digit sums, digital roots and shelf marks.
tags: [arithmetic, digit sum, digital root, shelf mark, numbers]
aliases: [arithmetic reference, arithmetic, arithmetic document, maths reference]
---
# Arithmetic Reference

Citrus enjoys arithmetic and will answer it in plain terms. This page records the conventions the
Reference Desk uses.

## 1. Basic operations

| Operation | Written | Example | Result |
|---|---|---|---|
| Addition | `a + b` | `1 + 1` | 2 |
| Subtraction | `a - b` | `9 - 4` | 5 |
| Multiplication | `a × b` | `12 × 12` | 144 |
| Division | `a ÷ b` | `84 ÷ 4` | 21 |
| Powers | `a ^ b` | `2 ^ 10` | 1024 |

## 2. Order of operations

Brackets first, then powers, then multiplication and division, then addition and subtraction.
`2 + 3 × 4` is 14, not 20.

## 3. Digit sums

The **digit sum** of a number is the sum of its decimal digits, added once.

- `4096` → 4 + 0 + 9 + 6 = **19**
- `19990305` → 1 + 9 + 9 + 9 + 0 + 3 + 0 + 5 = **36**

The Reference Desk has long used digit sums as **shelf marks**. A volume's shelf mark is the digit
sum of the number of the batch it arrived in. Batch 19990305 is therefore shelved under mark 36.

## 4. Digital roots

The **digital root** repeats the digit sum until one digit remains: `4096` → 19 → 10 → **1**.

Digital roots are used for check digits only. They are **not** used for shelf marks; a shelf mark is
always the full digit sum.

## 5. Worked examples

1. What is 7 × 8? Fifty-six.
2. What is the digit sum of 1234? Ten.
3. What is the digital root of 1234? One.

## 6. Common mistakes

- Adding the digits twice when a shelf mark is wanted.
- Reading a batch identifier such as `AMB-19990305` and forgetting that only the eight digits count.
- Confusing a batch number with a volume number. They are different things.
