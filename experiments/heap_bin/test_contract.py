"""What check_contract.py has to refuse. Needs a copy of Couplet inside a Rattle checkout, and builds nothing."""
import shutil, tempfile, unittest
from pathlib import Path
from check_contract import HERE, problems


class Refused(unittest.TestCase):
    def crate(self, old="", new="", file="src/lib.rt"):
        """A copy of the crate with one piece of text changed. A file that the crate doesn't have is made, empty.
        Gives what the script says about the copy."""
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "crate"
            shutil.copytree(HERE, copy)
            (copy / file).parent.mkdir(exist_ok=True)
            (copy / file).touch()
            text = (copy / file).read_text()
            if old:
                self.assertEqual(text.count(old), 1, "the test has to change exactly one place")
            (copy / file).write_text(text.replace(old, new) if old else text)
            return problems(copy)

    def test_the_crate_passes(self):
        self.assertEqual(self.crate(), [])

    def test_another_body(self):
        self.assertTrue(self.crate("else { 96 }", "else { 95 }"))

    def test_another_contract(self):
        tight = " × (size ≤ 1024 → heap_specs.IsTightBin size result)"
        self.assertTrue(self.crate(tight, ""))
        self.assertTrue(self.crate("(size ≤ 1024 →", "(size ≤ 512 →"))
        self.assertTrue(self.crate("requires { size ≤ heap_specs.max_size }", "requires { size ≤ 1024 }"))
        self.assertTrue(self.crate("    requires { size ≤ heap_specs.max_size }\n", ""))
        self.assertTrue(self.crate(tight + " }", tight + " }\n    ensures { result ≤ 96 }"))

    def test_a_line_that_only_looks_like_a_comment(self):
        # In a contract `//x` is a name. This one also asks for something impossible.
        self.assertTrue(self.crate("{ heap_specs.IsBinFor size result × (size", """{
        heap_specs.IsBinFor size result × (
        //x : ⊥) × (
        size"""))

    def test_other_specs(self):
        heap = "ghost { use Rattle.heap.specs as heap_specs };"
        self.assertTrue(self.crate(heap, "ghost { use Rattle.heap_bin.specs as heap_specs };"))
        self.assertTrue(self.crate(heap, heap + "\nghost { from Rattle.heap.specs.Sizes use full };"))
        self.assertTrue(self.crate(heap, "ghost { use Rattle.heap.specs.Sizes as heap_specs };"))

    def test_something_more(self):
        self.assertTrue(self.crate("else { 96 }\n}", "else { 96 }\n}\n\npub fn more() -> usize { 1 }"))
        self.assertTrue(self.crate("else { 96 }\n}", "else { 96 } /* { */\n}\npub fn more() -> usize { /* } */ 1 }"))
        self.assertTrue(self.crate(file="src/other.rt"))
        self.assertTrue(self.crate(file="specs/Lib.antt"))
        deps = 'deps = ["//library/heap"],'
        self.assertTrue(self.crate(deps, deps + ' unproved = ["bin_of-unproved"],', "BUILD.bazel"))
        self.assertTrue(self.crate("bin_size-is bin = refl", "bin_size-is bin = ?", "proofs/Lib.antt"))
        self.assertTrue(self.crate("pub bin_size-is", "axiom pub bin_size-is", "proofs/Lib.antt"))


if __name__ == "__main__":
    unittest.main()
