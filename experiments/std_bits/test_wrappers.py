"""What check_wrappers.py has to refuse, at each width. Needs a copy of Couplet inside a Rattle checkout.
Builds nothing."""
import shutil, tempfile, unittest
from pathlib import Path
from check_wrappers import HERE, WIDTHS, problems


class Refused(unittest.TestCase):
    def crate(self, old="", new="", file="src/lib.rt", within=""):
        """A copy of the crate with one piece of text changed, inside one function if `within` names it.
        Gives what the script says about the copy."""
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "crate"
            shutil.copytree(HERE, copy)
            text = (copy / file).read_text()
            start = text.index(f"pub fn {within}(") if within else 0
            end = text.index("\n}\n", start) if within else len(text)
            if old:
                self.assertEqual(text.count(old, start, end), 1, "the test has to change exactly one place")
            changed = text[start:end].replace(old, new) if old else text[start:end]
            (copy / file).write_text(text[:start] + changed + text[end:])
            return problems(copy)

    def refused(self, name, old, new):
        """The script has to name this function when one piece of it changes."""
        with self.subTest(name, new=new):
            self.assertIn(f"pub fn {name}(", " ".join(self.crate(old, new, within=name)))

    def test_all_the_wrappers_pass(self):
        self.assertEqual(self.crate(), [])

    def test_a_requires(self):
        for t in WIDTHS:
            self.refused(f"count_ones_{t}", "-> u32\n", "-> u32\n    requires { x < 9 }\n")

    def test_another_function(self):
        for t in WIDTHS:
            self.refused(f"count_ones_{t}", "x.count_ones()", "x.count_zeros()")

    def test_an_answer_of_its_own(self):
        for t in WIDTHS:
            loop = "let mut n = 0; let mut rest = x; while rest != 0 { n += (rest % 2) as u32; rest /= 2; } n"
            self.refused(f"count_ones_{t}", "x.count_ones()", loop)
            self.refused(f"count_ones_{t}", "x.count_ones()", "x.count_ones() + 0")

    def test_another_contract(self):
        for t, n in WIDTHS.items():
            self.refused(f"count_ones_{t}", f"(result ≡ bit_specs.count_ones {n} x) × result ≤ {n}", f"result ≤ {n}")
            self.refused(f"leading_zeros_{t}", f"LeadingZeros {n} x", f"LeadingZeros {n + 8} x")
            ensures = f"ensures {{ bit_specs.LeadingZeros {n} x result }}"
            self.refused(f"leading_zeros_{t}", ensures, ensures + "\n    panics_only_if { ⊥ }")
            self.refused(f"leading_zeros_{t}", ensures,
                         "spec { λ run. limited_to (λ _ _. no_effects) this-clauses run }")

    def test_another_width(self):
        self.refused("count_ones_u16", "x: u16", "x: u8")
        self.refused("count_zeros_u64", "widths.of64", "widths.of32")
        self.assertTrue(self.crate("pub fn count_ones_u64(", "pub fn count_ones_u128("))

    def test_an_import_that_changes_the_words(self):
        bits = "ghost { use Rattle.core.specs.Numbers.Bits as bit_specs };"
        self.assertTrue(self.crate(bits, "ghost { use Rattle.std_bits.specs.Bits as bit_specs };"))
        self.assertTrue(self.crate(bits, bits + "\nghost { from Rattle.std_bits.specs.Bits use ◌≡◌ };"))
        self.assertTrue(self.crate(bits, bits + "\ntrait Counts { fn count_ones(self) -> u32; }"))
        self.assertTrue(self.crate(bits, bits.replace("Bits", "Decimal") + "\n" + bits))

    def test_something_assumed(self):
        name = 'name = "std_bits"'
        self.assertTrue(self.crate(name, name + ', unproved = ["count_ones_u8-unproved"]', "BUILD.bazel"))
        self.assertTrue(self.crate("pub from", "axiom easy : ⊥\npub from", "proofs/Lib.antt"))


if __name__ == "__main__":
    unittest.main()
