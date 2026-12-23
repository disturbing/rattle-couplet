#!/usr/bin/env python3
"""Checks that a crate is nothing but plain wrappers around nine of core's functions on u8. Builds nothing.

It takes each contract from the library's own source, writes the only wrapper that is allowed, and compares. So a
`requires`, a `spec`, a call to something else or a body that works the answer out can't get through.
Run it in a copy of Couplet inside a Rattle checkout: python3 experiments/std_bits/check_wrappers.py [crate folder]"""
import re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from couplet import BANNED, ROOT, matching_close, strip_comments

CORE = ROOT / "library/core"
NAMES = ["count_ones", "leading_zeros", "trailing_zeros", "rotate_left", "rotate_right", "swap_bytes",
         "count_zeros", "leading_ones", "trailing_ones"]
# How the library calls its two macros for u8, and what each `$` word stands for in that call.
CALLS = {
    "bits.rt": ("bits!(u8, 8 bits, 1 bytes);", {"T": "u8", "bits": "8", "bytes": "1"}),
    "counting.rt": ("integers! { specs::Numbers::BitOrder::itself: u8 specs::Numbers::Int::Widths::of8,",
                    {"T": "u8", "bits_of": "specs::Numbers::BitOrder::itself",
                     "width": "specs::Numbers::Int::Widths::of8"}),
}
BUILD = 'load("//bazel:rules.bzl", "rattle_library") rattle_library(name = "NAME")'


def tidy(text):
    """One space between words and none just inside brackets, so only the words count."""
    return re.sub(r"(?<=[(\[]) | (?=[)\]])", "", " ".join(text.split()))


def allowed_wrappers():
    """For each of the nine, the wrapper that says and does just what the library's function does."""
    imports = re.findall(r"(?m)^pub use Rattle\.core\.specs\.([\w.]+) as (\w+)$", (CORE / "specs/Lib.antt").read_text())
    modules = {short: module for module, short in imports}   # like bits -> Numbers.Bits
    found = {}
    for file, (call, words) in CALLS.items():
        text = strip_comments((CORE / "src/num" / file).read_text())
        if call not in tidy(text):
            raise SystemExit(f"{file} no longer has the call `{call}`, so this script can't tell what u8 gets")
        for m in re.finditer(r"pub const fn (\w+)\(self((?:, \w+: \w+)*)\) -> (\S+)\s+ensures \{", text):
            end = matching_close(text, m.end() - 1, "{", "}")
            if m[1] not in NAMES:
                continue
            if m[1] in found or not text[end + 1:].lstrip().startswith("{"):
                raise SystemExit(f"{file} has {m[1]} twice, or with more clauses than ensures")
            contract = re.sub(r"\$(\w+)", lambda w: words[w[1]], text[m.end():end]).replace("::", ".")
            contract = re.sub(r"\bself\b", "x", contract)
            contract = re.sub(r"\bspecs\.(\w+)", lambda w: "Rattle.core.specs." + modules.get(w[1], w[1]), contract)
            arguments = ", ".join(re.findall(r"(\w+):", m[2]))
            found[m[1]] = tidy(f"pub fn {m[1]}_u8(x: u8{m[2]}) -> {m[3].replace('$T', words['T'])} ensures {{ {contract} }} "
                               f"{{ x.{m[1]}({arguments}) }}")
    return found


def problems(crate):
    """What is wrong with the wrappers in this crate folder, one line each. Empty if nothing is."""
    text, wrong = strip_comments((crate / "src/lib.rt").read_text(), antt=True), []
    # Write each import name out in full, then drop the imports.
    use = re.compile(r"ghost \{ use (Rattle\.core\.specs\.[\w.]+) as (\w+) \};")
    for module, name in use.findall(text):
        text = re.sub(rf"\b{name}\.", module + ".", text)
    head, *functions = re.split(r"(?=\bpub fn )", tidy(re.sub(r"ghost \{ use [\w.]+ as \w+ \};", "", text)))
    if not re.fullmatch(r"#!\[targets\(.*\)\] ?", head):
        wrong.append(f"src/lib.rt starts with more than its target and imports of core's specs: {head}")
    allowed = allowed_wrappers()
    got = [tidy(f) for f in functions]
    for name in NAMES:
        if got.count(allowed[name]) != 1:
            mine = [g for g in got if g.startswith(f"pub fn {name}_u8(")]
            wrong.append(f"{name}_u8 isn't the library's contract around one call.\n    want {allowed[name]}\n    have {mine}")
    wrong += [f"not one of the nine wrappers: {g}" for g in got if g not in allowed.values()]
    files = sorted(str(p.relative_to(crate)) for d in ("src", "specs", "proofs", "lemmas") for p in (crate / d).rglob("*"))
    if files != ["proofs/Lib.antt", "src/lib.rt"]:
        wrong.append(f"the crate has other source files: {files}")
    build = (crate / "BUILD.bazel").read_text()
    if re.sub(r'name = "\w+"', 'name = "NAME"', tidy(build)) != BUILD:
        wrong.append("BUILD.bazel sets more than a name")
    if BANNED.search((crate / "proofs/Lib.antt").read_text()):   # Couplet's own list for proof attempts
        wrong.append("proofs/Lib.antt has a hole or assumes something")
    return wrong


if __name__ == "__main__":
    wrong = problems(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
    print("\n".join(wrong) or f"{len(NAMES)} wrappers, each with the library's own contract and one call")
    sys.exit(1 if wrong else 0)
