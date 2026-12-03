"""Check the interpreter through the assembler and interpreter CLI."""

import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parents[1]
ASSEMBLER = PROJECT / "src" / "assembler.py"
INTERPRETER = PROJECT / "src" / "interpreter.py"
COPY_SOURCE = PROJECT / "tests" / "copy_array.csv"
NEGATE_SOURCE = PROJECT / "tests" / "negate.csv"


def run_cli(script, source, output, *options):
    """Run one CLI with input and output files and capture the outcome."""
    return subprocess.run(
        [sys.executable, "-B", str(script), "--input", str(source),
         "--output", str(output), *options],
        capture_output=True, text=True, timeout=10,
    )


class InterpreterTests(unittest.TestCase):
    """Check memory, arithmetic, and incorrect machine code."""

    def assemble_and_run(self, source, folder, first, last):
        """Assemble a CSV program, run it, and read the resulting JSON."""
        binary = folder / "program.bin"
        dump = folder / "memory.json"
        assembler = run_cli(ASSEMBLER, source, binary)
        self.assertEqual(assembler.returncode, 0, assembler.stderr)
        interpreter = run_cli(
            INTERPRETER, binary, dump, "--range", str(first), str(last),
        )
        self.assertEqual(interpreter.returncode, 0, interpreter.stderr)
        return json.loads(dump.read_text(encoding="utf-8"))

    def test_copy_array(self):
        """Copy all three values and preserve their order."""
        with TemporaryDirectory() as temporary:
            result = self.assemble_and_run(
                COPY_SOURCE, Path(temporary), 200, 202,
            )
        self.assertEqual(result, {"200": 17, "201": 42, "202": 99})

    def test_program_and_data_share_memory(self):
        """Execute the command that an earlier WRITE placed in memory."""
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            source = folder / "shared.csv"
            source.write_text(
                "WRITE,3,1\nLOAD,40,5\nWRITE,40,41\nLOAD,40,8\n",
                encoding="utf-8",
            )
            result = self.assemble_and_run(source, folder, 41, 41)
        self.assertEqual(result, {"41": 8})

    def test_negate(self):
        """Check that NEG changes the sign and leaves zero at zero."""
        with TemporaryDirectory() as temporary:
            result = self.assemble_and_run(
                NEGATE_SOURCE, Path(temporary), 200, 202,
            )
        self.assertEqual(result, {"200": -17, "201": 17, "202": 0})

    def test_negate_vectors(self):
        """Check all three vectors and preserve the original cells."""
        cases = (
            (
                "vector_positive.csv",
                [1, 2, 3, 4, 5, 6, 7, 8],
                [-1, -2, -3, -4, -5, -6, -7, -8],
            ),
            (
                "vector_mixed.csv",
                [0, -4, 8, -15, 0, 23, -42, 7],
                [0, 4, -8, 15, 0, -23, 42, -7],
            ),
            (
                "vector_limits.csv",
                [2047, -2047, 1024, -1024, 511, -511, 1, -1],
                [-2047, 2047, -1024, 1024, -511, 511, -1, 1],
            ),
        )
        for name, original, expected in cases:
            with self.subTest(program=name):
                with TemporaryDirectory() as temporary:
                    source = PROJECT / "tests" / name
                    dump = self.assemble_and_run(
                        source, Path(temporary), 100, 207,
                    )
                self.assertEqual(
                    [dump[str(address)] for address in range(100, 108)],
                    original,
                )
                self.assertEqual(
                    [dump[str(address)] for address in range(200, 208)],
                    expected,
                )

    def test_truncated_instruction(self):
        """Reject a binary file containing less than one full command."""
        with TemporaryDirectory() as temporary:
            folder = Path(temporary)
            binary = folder / "truncated.bin"
            binary.write_bytes(b"\x1a")
            dump = folder / "memory.json"
            result = run_cli(INTERPRETER, binary, dump, "--range", "0", "0")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("whole 7-byte instructions", result.stderr)
            self.assertFalse(dump.exists())


if __name__ == "__main__":
    unittest.main()
