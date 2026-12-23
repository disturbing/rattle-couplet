#!/usr/bin/env python3
"""Checks that a crate is nothing but plain wrappers around nine of core's functions, at four widths. Builds nothing.

It takes each contract from the library's own source, writes the only wrappers that are allowed, and compares. So a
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
WIDTHS = {"u8": 8, "u16": 16, "u32": 32, "u64": 64}
# How the library calls its two macros for these types. All four are in one call in counting.rt.
CALLS = {
    "bits.rt": [f"bits!({t}, {n} bits, {n // 8} bytes);" for t, n in WIDTHS.items()],
    "counting.rt": ["integers! { specs::Numbers::BitOrder::itself: "
                    + ", ".join(f"{t} specs::Numbers::Int::Widths::of{n}" for t, n in WIDTHS.items()) + ","],
}
# Core's specs that the contracts use, each with its short name in the wrappers.
SHORT = {"Numbers.Bits": "bit_specs", "Numbers.BitOrder": "bit_order", "Numbers.Int.Widths": "widths"}
FIRST_LINE = '#![targets("x86_64-linux")]'
HEAD = FIRST_LINE + "".join(
    f" ghost {{ use Rattle.core.specs.{module} as {name} }};" for module, name in SHORT.items())
BUILD = 'load("//bazel:rules.bzl", "rattle_library") rattle_library(name = "NAME")'


def tidy(text):
    """One space between words and none just inside brackets, so only the words count."""
    return re.sub(r"(?<=[(\[]) | (?=[)\]])", "", " ".join(text.split()))


def code(crate):
    """lib.rt without the comments right under its first line. A comment anywhere else stays in, so it can't match:
    inside a contract `//x` isn't a comment but a name, and could change what the contract says."""
    text = (crate / "src/lib.rt").read_text()
    return tidy(re.sub(rf"\A{re.escape(FIRST_LINE)}\n\s*(//.*\n)+", FIRST_LINE + "\n", text))


def fill_in(contract, t, n):
    """A contract from inside the macros, as the wrapper for this type has to say it."""
    library = (CORE / "specs/Lib.antt").read_text()
    imports = re.findall(r"(?m)^pub use Rattle\.core\.specs\.([\w.]+) as (\w+)$", library)
    modules = {short: module for module, short in imports}   # like bits -> Numbers.Bits
    words = {"T": t, "bits": str(n), "bytes": str(n // 8), "bits_of": "specs::Numbers::BitOrder::itself",
             "width": f"specs::Numbers::Int::Widths::of{n}"}   # what each `$` word stands for in the two calls
    contract = re.sub(r"\$(\w+)", lambda w: words[w[1]], contract).replace("::", ".")
    contract = re.sub(r"\bself\b", "x", contract)
    contract = re.sub(r"\bspecs\.(\w+)", lambda w: "specs." + modules.get(w[1], w[1]), contract)
    for module, name in SHORT.items():
        contract = contract.replace(f"specs.{module}.", f"{name}.")
    return contract


def allowed_wrappers():
    """The 36 wrappers that say and do just what the library's functions do."""
    found = {}
    for file, calls in CALLS.items():
        text = strip_comments((CORE / "src/num" / file).read_text())
        for call in calls:
            if call not in tidy(text):
                raise SystemExit(f"{file} no longer has the call `{call}`, so this script can't tell what each type gets")
        for m in re.finditer(r"pub const fn (\w+)\(self((?:, \w+: \w+)*)\) -> (\S+)\s+ensures \{", text):
            end = matching_close(text, m.end() - 1, "{", "}")
            if m[1] not in NAMES:
                continue
            if m[1] in found or not text[end + 1:].lstrip().startswith("{"):
                raise SystemExit(f"{file} has {m[1]} twice, or with more clauses than ensures")
            arguments = ", ".join(re.findall(r"(\w+):", m[2]))
            found[m[1]] = {t: tidy(f"pub fn {m[1]}_{t}(x: {t}{m[2]}) -> {m[3].replace('$T', t)} "
                                   f"ensures {{ {fill_in(text[m.end():end], t, n)} }} {{ x.{m[1]}({arguments}) }}")
                           for t, n in WIDTHS.items()}
    return [found[name][t] for t in WIDTHS for name in NAMES]


def problems(crate):
    """What is wrong with this crate, one line each. Empty if nothing is."""
    want = [HEAD, *allowed_wrappers()]
    have = re.split(r" (?=pub fn )", code(crate))
    wrong = [f"missing: {w}" for w in want if w not in have] + [f"not allowed: {h}" for h in have if h not in want]
    if len(have) > len(want):
        wrong.append("lib.rt has something twice, or something extra")
    folders = ("src", "specs", "proofs", "lemmas")
    files = sorted(str(p.relative_to(crate)) for d in folders for p in (crate / d).rglob("*"))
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
    print("\n".join(wrong) or f"{len(allowed_wrappers())} wrappers, each with the library's own contract and one call")
    sys.exit(1 if wrong else 0)
