#!/bin/bash
# Checks that bin_of here has the library's contract, tries its body and two others, then asks Couplet how many results
# the contract allows.
# Needs Couplet inside a built Rattle checkout. Run it from anywhere: experiments/heap_bin/run.sh
cd "$(dirname "$0")/../.." || exit 1
here=experiments/heap_bin
couplet=${PWD#"$(cd ../.. && pwd)"/}   # Couplet's folder as Rattle sees it, like playground/couplet
failed() { echo "FAILED: $1"; exit 1; }

echo "== The rules"
python3 -B $here/check_contract.py || failed "the contract isn't the library's"
python3 -B $here/test_contract.py 2>&1 | tail -3
[ "${PIPESTATUS[0]}" = 0 ] || failed "check_contract.py lets something through"

# body NAME ELSE: builds a crate in work/ with the same contract and this in place of `else { 96 }`
body() {
  rm -rf "work/$1"; mkdir -p "work/$1"; cp -r $here/{BUILD.bazel,src,proofs} "work/$1"
  sed -i "s/else { 96 }/$2/" "work/$1/src/lib.rt"
  bazel build "//$couplet/work/$1:heap_bin" > "work/$1.log" 2>&1
}

echo; echo "== This body and two others, with the same contract"
body heap_bin_96 "else { 96 }" || failed "Rattle refuses this crate's own body: see work/heap_bin_96.log"
echo "96 for every size above 1024: Rattle accepts it. This is the crate's own body"
body heap_bin_95 "else { 95 }" && failed "Rattle accepts bin 95 for every size above 1024"
grep -q "goal returns" work/heap_bin_95.log || failed "Rattle stopped for another reason: see work/heap_bin_95.log"
echo "95 for every size above 1024: Rattle refuses it, since bin 95 is too small for the largest"
body heap_bin_65 "else if size == 1025 { 65 } else { 96 }" || failed "Rattle refuses bin 65: see work/heap_bin_65.log"
echo "65 for 1025 bytes, and 96 above: Rattle accepts it"

echo; echo "== bin_of's contract, copied into a small crate"
# Couplet looks for proof attempts in a folder named after the crate's path.
export COUPLET_ATTEMPTS=$PWD/work/heap_bin_attempts
crate=$couplet/$here
rm -rf "$COUPLET_ATTEMPTS"; mkdir -p "$COUPLET_ATTEMPTS"
cp -r $here/attempts "$COUPLET_ATTEMPTS/${crate//[^A-Za-z0-9_]/_}"
export COUPLET_LEDGER=$PWD/work/heap_bin_ledger.json   # never made, so nothing counts as accepted
./couplet check --no-fail $here
