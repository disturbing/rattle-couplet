# Nine bit contracts from Rattle's core library

How many results does each contract in core's `num/bits.rt` and `num/counting.rt` allow? Couplet won't check
`library/core` itself, because its build file sets `unproved`. So this crate has nine small wrappers for `u8`.
Each one makes a single call to the library's function and has the library's contract, word for word.

## Results

All nine contracts allow at most one result for each input.

| The library's contract, checked through a wrapper | Verdict | What proved it |
|---|---|---|
| `count_ones` | ONE-LINER | `omega`, no help needed |
| `count_zeros` | ONE-LINER | `omega`, no help needed |
| `rotate_left` | ONE-LINER | `omega`, no help needed |
| `rotate_right` | ONE-LINER | `omega`, no help needed |
| `leading_zeros` | ONE-LINER | a saved proof attempt |
| `leading_ones` | ONE-LINER | a saved proof attempt |
| `swap_bytes` | ONE-LINER | a saved proof attempt |
| `trailing_zeros` | ONE-LINER | a saved proof attempt |
| `trailing_ones` | ONE-LINER | a saved proof attempt |

Every ONE-LINER has a proof AnTT checked. Without the [saved attempts](attempts), the last five are DRAFT.
Each was accepted on the first try, except `trailing_ones`: its first try didn't import the minus sign.

`trailing_zeros` needed an idea: if two results differ, every bit below the larger one is 0, but the bit at the
smaller one is 1. `trailing_ones` is the same with the bits flipped.

## Why this says something about the library

- [check_wrappers.py](check_wrappers.py) reads the contracts from the library's source and fills in what its
  macros fill in for `u8`. That gives the only wrappers it allows, and it refuses anything else in `lib.rt`.
- Rattle proves each wrapper. So every result that the library's contract allows, the wrapper's allows too, and
  if the wrapper's allows only one, so does the library's.
- It doesn't work the other way. A COUPLET here could just mean that the wrapper promises less than the library.

Two wrong contracts show that both steps can say no. With `result ≡ 0` for `count_ones`, Rattle refuses the
wrapper. With only `result ≤ 8`, Couplet says COUPLET: at `x = 0` both 1 and 0 pass.

## Run it

In a copy of this repo inside a built Rattle checkout:

```bash
experiments/std_bits/run.sh
```

It checks the rules, tries the two wrong contracts and ends with the nine verdicts. `./couplet check` on its
own doesn't find the saved attempts, because Couplet looks for them by the crate's path.

## Limits

- Only `u8`, built only for `x86_64-linux`. The same macros write these functions for the wider types, and those
  weren't checked.
- One result isn't the right result. Couplet counts the results a contract allows. It doesn't say whether the
  library's code meets that contract.
- Uniqueness says at most one result passes, not that one always exists.
- The source of these contracts and of the specs they use is the same as in
  [rattle-foundation/rattle](https://github.com/rattle-foundation/rattle) at
  `70034266a1c8ea2a80da42d839d00df0379486c5`. The compiler and the rest of core that built them aren't all from
  that commit.
