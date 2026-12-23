# bin_of's contract, copied into a small crate

`bin_of` in Rattle's heap library picks a bin for a size. Each bin has blocks of one size, 16 bytes to 256 KiB.
How many bins does its contract allow for the same size?

Couplet can't check the library's own crate. Rattle reserves the name `heap`, so it refuses the copy that Couplet
makes of a crate. So this crate has one function, with the contract of the library's `bin_of` word for word and
the library's own specs. The body is a simpler one, so the verdict says nothing about the library's code.

## Result

| bin_of's contract, copied into a small crate | Verdict | Why |
|---|---|---|
| `bin_of` | DRAFT | AnTT refused Couplet's proof that two results pass |

The specs mark `bin_size` as `unfoldable`, so a tactic doesn't look inside it unless the proof says so. AnTT asks for
the line `unfolding Rattle.heap.specs.Sizes.bin_size`. Couplet doesn't write that line, and
[a saved attempt](attempts/bin_of.toml) with two results can't add it. Two pairs were refused for this: bins 1 and 0
for 0 bytes, which `omega` found, and bins 65 and 96 for 1025 bytes, which the attempt gives.

## What Rattle says about 1025 bytes

This is not a Couplet verdict. Rattle proves two bodies with this contract that differ at 1025 bytes. The one here
gives bin 96. Another one, in [run.sh](run.sh), gives bin 65. So the contract allows both.

- Bin 65 has blocks of 1280 bytes, the smallest that fit. The library's own code gives this one.
- Bin 96 has the largest blocks, 262144 bytes. That is safe, but it wastes most of the block.

It looks deliberate, though no comment says so. Up to 1024 bytes the contract also asks for the smallest block that
fits. One of the library's four callers needs that, and it never passes a larger size. Above 1024 the contract only
asks for a block with room, and Rattle proves the callers with no more than that. The library's README says "No
proof bounds memory or time."

For 0 to 16 bytes, bins 0 and 1 both pass too, since each has blocks of 16 bytes. That is worked out by hand from the
specs. Neither Rattle nor Couplet checked it here.

## Run it

In a copy of this repo inside a built Rattle checkout:

```bash
experiments/heap_bin/run.sh
```

[check_contract.py](check_contract.py) compares the contract with the library's source. Only the import's name may
differ. Then Rattle gets this body and two others, one of them wrong, and the last step is Couplet's verdict.

## Limits

- One function, built only for `x86_64-linux`.
- The rest of `library/heap` wasn't checked.
- The source of this contract and of its specs is the same as in
  [rattle-foundation/rattle](https://github.com/rattle-foundation/rattle) at
  `70034266a1c8ea2a80da42d839d00df0379486c5`. The compiler that built it isn't from that commit.
