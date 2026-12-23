# bin_of's contract, copied into a small crate

`bin_of` in Rattle's heap library picks a bin for a size. Each bin has blocks of one size, 16 bytes to 256 KiB.
How many bins does its contract allow for the same size?

Couplet can't check the library's own crate. Rattle reserves the name `heap`, so it refuses the copy that Couplet
makes of a crate. So this crate has one function, with the contract of the library's `bin_of` word for word and
the library's own specs. The body is a simpler one, so the verdict says nothing about the library's code.

## Result

| bin_of's contract, copied into a small crate | Verdict | Why |
|---|---|---|
| `bin_of` | COUPLET | for 1025 bytes, both bin 65 and bin 96 pass |

COUPLET means that two different results pass for the same input, so the contract is loose. AnTT, Rattle's proof
assistant, checked the pair, and Rattle verified a body for each. The crate's own body, in [lib.rt](src/lib.rt), gives
96. [run.sh](run.sh) makes the other one: it changes the last branch to `else if size == 1025 { 65 } else { 96 }`.

- Bin 65 has blocks of 1280 bytes, the smallest that fit. The library's own code gives this one.
- Bin 96 has the largest blocks, 262144 bytes. That is safe, but it wastes most of the block.

Up to 1024 bytes the contract also asks for the smallest block that fits. Above that, it only asks for a block with
room. The library's maintainers [confirmed](https://github.com/rattle-foundation/rattle/issues/233) that this says too
little, and they want it tightened. The library's own code still picks the smallest block that fits. So it's a loose
contract, not a bug.

For 0 to 16 bytes, bins 0 and 1 both pass too, since each has blocks of 16 bytes. That is worked out by hand from the
specs. Neither Rattle nor Couplet checked it here.

## Where the pair comes from

Couplet didn't find it. It comes from [a saved attempt](attempts/bin_of.toml), worked out by reading the specs. They
mark `bin_size` as `unfoldable`, so AnTT's provers don't look inside it unless the proof names it. The attempt does
that. Couplet's own proofs don't, so Couplet can't get there alone.

## Run it

In a copy of this repo inside a built Rattle checkout:

```bash
experiments/heap_bin/run.sh
```

[check_contract.py](check_contract.py) compares the contract with the library's source. Only the import's name may
differ. Then Rattle gets this body and two others, one of them wrong, and the last step is Couplet's verdict.

## Limits

- One function, built only for `x86_64-linux`.
- Nothing in `library/heap` itself was checked, only this copy of one contract.
- The source of this contract and of its specs is the same as in
  [rattle-foundation/rattle](https://github.com/rattle-foundation/rattle) at
  `70034266a1c8ea2a80da42d839d00df0379486c5`. The compiler that built it isn't from that commit.
