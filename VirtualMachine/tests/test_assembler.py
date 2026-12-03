"""Verify the stage 1 command-line interface with the handout examples."""

from pathlib import Path
import subprocess
import sys
import unittest


PROJECT = Path(__file__).resolve().parents[1]
ASSEMBLER = PROJECT / "src" / "assembler.py"
SOURCE = PROJECT / "tests" / "specification.csv"
OUTPUT = PROJECT / "program.bin"
EXPECTED = [
    "A=26, B=454, C=598",
    "A=70, B=215, C=830, D=594",
    "A=29, B=424, C=796",
    "A=106, B=605, C=762",
]


def run_assembler(*arguments):
    """Run the assembler as a separate process and capture its output."""
    return subprocess.run(
        [sys.executable, "-B", str(ASSEMBLER), *arguments],
        capture_output=True, text=True, timeout=10,
    )


class AssemblerTests(unittest.TestCase):
    """Check all four commands and the required output argument."""

    def test_specification_fields(self):
        """Compare every field with the corresponding handout example."""
        result = run_assembler(
            "--input", str(SOURCE), "--output", str(OUTPUT), "--test",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), EXPECTED)
        self.assertEqual(result.stderr, "")

    def test_output_path_required(self):
        """Require a binary output path even during the first stage."""
        result = run_assembler("--input", str(SOURCE))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--output", result.stderr)


if __name__ == "__main__":
    unittest.main()
