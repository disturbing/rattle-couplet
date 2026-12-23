#!/bin/bash
# Checks the nine wrappers, tries two wrong contracts, then asks Couplet about all nine.
# Needs Couplet inside a built Rattle checkout. Run it from anywhere: experiments/std_bits/run.sh
cd "$(dirname "$0")/../.." || exit 1
here=experiments/std_bits
couplet=${PWD#"$(cd ../.. && pwd)"/}   # Couplet's folder as Rattle sees it, like playground/couplet
failed() { echo "FAILED: $1"; exit 1; }

echo "== The rules"
python3 -B $here/check_wrappers.py || failed "a wrapper breaks the rules"
python3 -B $here/test_wrappers.py 2>&1 | tail -3
[ "${PIPESTATUS[0]}" = 0 ] || failed "check_wrappers.py lets something through"

# one NAME CONTRACT: a crate in work/ with only count_ones_u8 and this contract
one() {
  rm -rf "work/$1"; mkdir -p "work/$1"; cp -r $here/{BUILD.bazel,src,proofs} "work/$1"
  sed -i "/^pub fn leading_zeros_u8/,\$d; s/^    ensures .*/    ensures { $2 }/" "work/$1/src/lib.rt"
}
build() { bazel build "//$couplet/work/$1:std_bits" > "work/$1.log" 2>&1; }

echo; echo "== Two wrong contracts for count_ones"
one std_bits_right "(result ≡ bit_specs.count_ones 8 x) × result ≤ 8"
one std_bits_too_much "result ≡ 0"
one std_bits_too_little "result ≤ 8"
build std_bits_right || failed "Rattle refuses the library's own contract: see work/std_bits_right.log"
build std_bits_too_much && failed "Rattle accepts result ≡ 0"
grep -q "goal returns.*result ≡ 0" work/std_bits_too_much.log || failed "Rattle stopped for another reason: see work/std_bits_too_much.log"
echo "result ≡ 0: Rattle refuses it, and accepts the library's own contract"
echo "result ≤ 8:"
export COUPLET_LEDGER=$PWD/work/std_bits_ledger.json   # never made, so nothing counts as accepted
./couplet check work/std_bits_too_little 2> /dev/null
[ $? = 1 ] || failed "Couplet should say COUPLET here"

echo; echo "== The library's contracts, checked through the wrappers"
# Couplet looks for proof attempts in a folder named after the crate's path.
export COUPLET_ATTEMPTS=$PWD/work/std_bits_attempts
crate=$couplet/$here
rm -rf "$COUPLET_ATTEMPTS"; mkdir -p "$COUPLET_ATTEMPTS"
cp -r $here/attempts "$COUPLET_ATTEMPTS/${crate//[^A-Za-z0-9_]/_}"
./couplet check $here
