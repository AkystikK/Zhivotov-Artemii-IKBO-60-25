"""Check the translator through its command-line interface."""

import subprocess
import sys
import unittest
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "src" / "main.py"
ERROR_STATUS = 1


def run_translator(source):
    """Send UTF-8 input to the translator and capture both output streams."""
    return subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(PROGRAM)],
        input=source, capture_output=True, encoding="utf-8", timeout=10,
    )


class TranslatorTests(unittest.TestCase):
    """Cover syntax, nested values, constant lookup, and error reporting."""

    def assert_yaml(self, source, expected):
        """Check that the program emits exactly the expected YAML value."""
        result = run_translator(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(yaml.safe_load(result.stdout), expected)

    def test_signed_integers_and_strings(self):
        """Preserve numbers, Unicode strings, and strings that look special."""
        self.assert_yaml(
            '[+12; -3; 0; @"Привет"; @"true"; @"007"; @""; @"=begin =end"]',
            [12, -3, 0, "Привет", "true", "007", "", "=begin =end"],
        )

    def test_comments_and_nested_constants(self):
        """Skip comments and resolve constants in nested arrays."""
        source = """
=begin
Invalid code in a comment: var lower = [
=end
var PORT = +8080
var HOST = @"localhost"
var SERVER = [!{HOST}; [!{PORT}; []]]
[!{SERVER}; [!{PORT}; !{HOST}]]
"""
        self.assert_yaml(
            source, [["localhost", [8080, []]], [8080, "localhost"]]
        )

    def test_scalar_roots(self):
        """Allow a number, string, or constant as the document value."""
        cases = [
            ("-7", -7),
            ('@"hello"', "hello"),
            ("var A = 5\n!{A}", 5),
            ("var A = 5", None),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assert_yaml(source, expected)

    def test_syntax_errors(self):
        """Explain invalid tokens, separators, names, and open constructs."""
        cases = [
            "[1, 2]", "[1 2]", "[1;]", "[[1]", '@"open',
            "=begin\nno end", "var name = 1", "var A1 = 1", "!{A", "1.5",
        ]
        for source in cases:
            with self.subTest(source=source):
                result = run_translator(source)
                self.assertEqual(result.returncode, ERROR_STATUS)
                self.assertEqual(result.stdout, "")
                self.assertIn("Syntax error at line", result.stderr)
                self.assertIn("column", result.stderr)

    def test_constant_errors(self):
        """Reject unknown constants, forward references, and duplicates."""
        cases = [
            ("!{MISSING}", "unknown constant MISSING"),
            ("var A = !{B}\nvar B = 2\n!{A}", "unknown constant B"),
            ("var A = 1\nvar A = 2\n!{A}", "constant A is repeated"),
        ]
        for source, message in cases:
            with self.subTest(source=source):
                result = run_translator(source)
                self.assertEqual(result.returncode, ERROR_STATUS)
                self.assertEqual(result.stdout, "")
                self.assertIn(message, result.stderr)

    def test_examples(self):
        """Verify the server and greenhouse configuration examples."""
        cases = [
            ("server", ["localhost", 8080, ["/health", "/api"], 30]),
            ("greenhouse", ["Basil", [18, 26], [3, 7], "Drip"]),
        ]
        for name, expected in cases:
            with self.subTest(name=name):
                path = ROOT / "examples" / f"{name}.conf"
                self.assert_yaml(path.read_text(encoding="utf-8"), expected)


if __name__ == "__main__":
    unittest.main()
