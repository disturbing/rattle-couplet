"""What check_wrappers.py has to refuse. Needs a copy of Couplet inside a Rattle checkout, and builds nothing."""
import shutil, tempfile, unittest
from pathlib import Path
from check_wrappers import HERE, problems


class Refused(unittest.TestCase):
    def crate(self, old="", new="", file="src/lib.rt"):
        """A copy of the crate with one piece of text changed. Gives what the script says about it."""
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "crate"
            shutil.copytree(HERE, copy)
            text = (copy / file).read_text()
            if old:
                self.assertEqual(text.count(old), 1, "the test has to change exactly one place")
            (copy / file).write_text(text.replace(old, new) if old else text)
            return problems(copy)

    def test_the_nine_wrappers_pass(self):
        self.assertEqual(self.crate(), [])

    def test_a_requires(self):
        head = "pub fn count_ones_u8(x: u8) -> u32\n"
        self.assertIn("count_ones_u8", self.crate(head, head + "    requires { x < 9 }\n")[0])

    def test_another_function(self):
        self.assertIn("count_ones_u8", self.crate("x.count_ones()", "x.count_zeros()")[0])

    def test_an_answer_of_its_own(self):
        own = "x / 128 + x / 64 % 2 + x / 32 % 2 + x / 16 % 2 + x / 8 % 2 + x / 4 % 2 + x / 2 % 2 + x % 2"
        self.assertIn("count_ones_u8", self.crate("x.count_ones()", f"u32::from({own})")[0])
        self.assertIn("count_ones_u8", self.crate("x.count_ones()", "x.count_ones() + 0")[0])

    def test_another_contract(self):
        self.assertTrue(self.crate("(result ≡ bit_specs.count_ones 8 x) × result ≤ 8", "result ≤ 8"))
        self.assertTrue(self.crate("bit_specs.LeadingZeros 8 x result", "bit_specs.LeadingZeros 16 x result"))
        self.assertTrue(self.crate("ensures { bit_specs.LeadingZeros 8 x result }",
                                   "ensures { bit_specs.LeadingZeros 8 x result }\n    panics_only_if { ⊥ }"))
        self.assertTrue(self.crate("ensures { bit_specs.LeadingZeros 8 x result }",
                                   "spec { λ run. limited_to (λ _ _. no_effects) this-clauses run }"))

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
