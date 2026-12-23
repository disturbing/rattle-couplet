#!/usr/bin/env python3
"""Checks that bin_of here has the contract of bin_of in Rattle's heap library, word for word. Builds nothing.

Only the import's name may differ. The body may be another one, since Rattle has to prove it anyway.
Run it in a copy of Couplet inside a Rattle checkout: python3 experiments/heap_bin/check_contract.py [crate folder]"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent / "std_bits")]
from couplet import BANNED, CLAUSE_WORDS, ROOT, matching_close, strip_comments
from check_wrappers import tidy

HEAD = '#![targets("x86_64-linux")] ghost { use Rattle.heap.specs as heap_specs }; '
BUILD = 'load("//bazel:rules.bzl", "rattle_library") rattle_library(name = "heap_bin", deps = ["//library/heap"], )'
# From the function's first word to its last clause, which its body follows.
UP_TO_BODY = re.compile(rf"pub fn bin_of\([^)]*\) -> \w+( {CLAUSE_WORDS}\b[^{{}}]*\{{[^{{}}]*\}})* (?=\{{)")


def problems(crate):
    """What is wrong with this crate, one line each. Empty if nothing is."""
    library = UP_TO_BODY.search(tidy(strip_comments((ROOT / "library/heap/src/size.rt").read_text())))
    if not library:
        raise SystemExit("this script can't find bin_of's contract in library/heap/src/size.rt any more")
    want = HEAD + re.sub(r"\bspecs\.", "heap_specs.", library[0])
    # Only whole lines of comment are allowed.
    text = tidy(re.sub(r"(?m)^\s*//.*$", "", (crate / "src/lib.rt").read_text()))
    wrong = []
    if not text.startswith(want + "{"):
        wrong.append(f"lib.rt has to start with: {want}")
    elif matching_close(text, len(want), "{", "}") != len(text) - 1:
        wrong.append("lib.rt has more than one function")
    folders = ("src", "specs", "proofs", "lemmas")
    files = sorted(str(p.relative_to(crate)) for d in folders for p in (crate / d).rglob("*"))
    if files != ["proofs/Lib.antt", "src/lib.rt"]:
        wrong.append(f"the crate has other source files: {files}")
    if tidy((crate / "BUILD.bazel").read_text()) != tidy(BUILD):
        wrong.append("BUILD.bazel sets more than a name and the heap library")
    if BANNED.search((crate / "proofs/Lib.antt").read_text()):   # Couplet's own list for proof attempts
        wrong.append("proofs/Lib.antt has a hole or assumes something")
    return wrong


if __name__ == "__main__":
    wrong = problems(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
    print("\n".join(wrong) or "bin_of has the library's contract, word for word")
    sys.exit(1 if wrong else 0)
