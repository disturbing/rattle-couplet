#!/bin/bash
# Checks that bin_of here has the library's contract, then asks Couplet how many results it allows.
# Needs Couplet inside a built Rattle checkout. Run it from anywhere: experiments/heap_bin/run.sh
cd "$(dirname "$0")/../.." || exit 1
here=experiments/heap_bin
couplet=${PWD#"$(cd ../.. && pwd)"/}   # Couplet's folder as Rattle sees it, like playground/couplet
failed() { echo "FAILED: $1"; exit 1; }

echo "== The rules"
python3 -B $here/check_contract.py || failed "the contract isn't the library's"
python3 -B $here/test_contract.py 2>&1 | tail -3
[ "${PIPESTATUS[0]}" = 0 ] || failed "check_contract.py lets something through"

echo; echo "== A body that breaks the contract"
wrong=work/heap_bin_wrong
rm -rf $wrong; mkdir -p $wrong; cp -r $here/{BUILD.bazel,src,proofs} $wrong
sed -i 's/else { 96 }/else { 95 }/' $wrong/src/lib.rt   # bin 95's blocks are too small for the largest sizes
bazel build "//$couplet/$wrong:heap_bin" > $wrong.log 2>&1 && failed "Rattle accepts bin 95 for every size above 1024"
grep -q "goal returns" $wrong.log || failed "Rattle stopped for another reason: see $wrong.log"
echo "Rattle refuses bin 95 for every size above 1024"

echo; echo "== bin_of's contract, copied into a small crate"
export COUPLET_LEDGER=$PWD/work/heap_bin_ledger.json   # never made, so nothing counts as accepted
./couplet check --no-fail $here
