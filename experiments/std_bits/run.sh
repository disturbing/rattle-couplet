#!/bin/bash
# Checks the 36 wrappers, tries two wrong contracts at each width, then asks Couplet about all 36.
# Needs Couplet inside a built Rattle checkout. Run it from anywhere: experiments/std_bits/run.sh
cd "$(dirname "$0")/../.." || exit 1
here=experiments/std_bits
couplet=${PWD#"$(cd ../.. && pwd)"/}   # Couplet's folder as Rattle sees it, like playground/couplet
failed() { echo "FAILED: $1"; exit 1; }

echo "== The rules"
python3 -B $here/check_wrappers.py || failed "a wrapper breaks the rules"
python3 -B $here/test_wrappers.py 2>&1 | tail -3
[ "${PIPESTATUS[0]}" = 0 ] || failed "check_wrappers.py lets something through"

# just NAME EDIT: a crate in work/ with only the four count_ones wrappers, after this sed edit
just() {
  rm -rf "work/$1"; mkdir -p "work/$1"; cp -r $here/{BUILD.bazel,src,proofs} "work/$1"
  awk -v RS= -v ORS='\n\n' '!/^pub fn/ || /^pub fn count_ones/' $here/src/lib.rt | sed "$2" > "work/$1/src/lib.rt"
}
build() { bazel build "//$couplet/work/$1:std_bits" > "work/$1.log" 2>&1; }

echo; echo "== Two wrong contracts for count_ones, at each width"
just std_bits_right ""
just std_bits_too_much "s/ensures .*/ensures { result ≡ 0 }/"
just std_bits_too_little "s/(result ≡ .*) × //"   # what is left is result ≤ 8, 16, 32 or 64
build std_bits_right || failed "Rattle refuses the library's own contract: see work/std_bits_right.log"
build std_bits_too_much && failed "Rattle accepts result ≡ 0"
refused=$(grep -c "goal returns.*⟦result ≡ 0⟧" work/std_bits_too_much.log)
[ "$refused" = 4 ] || failed "Rattle stopped for another reason: see work/std_bits_too_much.log"
echo "result ≡ 0: Rattle refuses it at all four widths, and accepts the library's own contract"
echo "result ≤ the width:"
export COUPLET_LEDGER=$PWD/work/std_bits_ledger.json   # never made, so nothing counts as accepted
./couplet check work/std_bits_too_little 2> work/std_bits_too_little.log | tee work/std_bits_too_little.txt
loose=$(grep -c "count_ones_u[0-9]* *COUPLET " work/std_bits_too_little.txt)
[ "$loose" = 4 ] || failed "Couplet should say COUPLET at all four widths: see work/std_bits_too_little.log"

echo; echo "== The library's contracts, checked through the wrappers"
# Couplet looks for proof attempts in a folder named after the crate's path.
export COUPLET_ATTEMPTS=$PWD/work/std_bits_attempts
crate=$couplet/$here
rm -rf "$COUPLET_ATTEMPTS"; mkdir -p "$COUPLET_ATTEMPTS"
cp -r $here/attempts "$COUPLET_ATTEMPTS/${crate//[^A-Za-z0-9_]/_}"
./couplet check $here
