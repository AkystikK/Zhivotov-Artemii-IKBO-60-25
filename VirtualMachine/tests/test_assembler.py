"""Check the assembler output against the variant 11 specification."""

import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


PROJECT = Path(__file__).resolve().parents[1]
ASSEMBLER = PROJECT / "src" / "assembler.py"
SOURCE = PROJECT / "tests" / "specification.csv"
EXPECTED_BYTES = [
    "0x1A, 0xE3, 0xC0, 0x4A, 0x00, 0x00, 0x00",
    "0xC6, 0x6B, 0xF8, 0x0C, 0x52, 0x02, 0x00",
    "0x1D, 0xD4, 0x80, 0x63, 0x00, 0x00, 0x00",
    "0xEA, 0x2E, 0x41, 0x5F, 0x00, 0x00, 0x00",
]
EXPECTED_BINARY = bytes.fromhex(
    "1A E3 C0 4A 00 00 00 "
    "C6 6B F8 0C 52 02 00 "
    "1D D4 80 63 00 00 00 "
    "EA 2E 41 5F 00 00 00"
)
COUNT_MESSAGE = "Assembled 4 instructions."


def run_assembler(*arguments):
    """Run the assembler as a separate process and capture its output."""
    return subprocess.run(
        [sys.executable, "-B", str(ASSEMBLER), *arguments],
        capture_output=True, text=True, timeout=10,
    )


class AssemblerTests(unittest.TestCase):
    """Check machine code, command-line options, and field limits."""

    def test_specification_bytes(self):
        """Check the file and console output in both assembler modes."""
        with TemporaryDirectory() as folder:
            for flags in ([], ["--test"]):
                with self.subTest(flags=flags):
                    output = Path(folder) / "program.bin"
                    result = run_assembler(
                        "--input", str(SOURCE), "--output", str(output),
                        *flags,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")
                    expected = [COUNT_MESSAGE]
                    if flags:
                        expected.extend(EXPECTED_BYTES)
                    self.assertEqual(result.stdout.splitlines(), expected)
                    self.assertEqual(output.read_bytes(), EXPECTED_BINARY)
                    output.unlink()

    def test_output_path_required(self):
        """Check that the binary output path is a required argument."""
        result = run_assembler("--input", str(SOURCE))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--output", result.stderr)

    def test_operand_overflow(self):
        """Reject a constant that would spill into bits outside its field."""
        with TemporaryDirectory() as folder:
            source = Path(folder) / "overflow.csv"
            source.write_text("LOAD,454,2048\n", encoding="utf-8")
            output = Path(folder) / "program.bin"
            result = run_assembler(
                "--input", str(source), "--output", str(output), "--test",
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Field C does not fit in 11 bits", result.stderr)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
