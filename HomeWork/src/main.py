"""Convert variant 11 configuration text to YAML."""

import sys
from copy import deepcopy
from pathlib import Path

import yaml
from lark import Lark, Transformer, UnexpectedInput
from lark.exceptions import VisitError


GRAMMAR_PATH = Path(__file__).with_name("config.lark")
PARSER = Lark.open(str(GRAMMAR_PATH), parser="lalr")


class ConfigTransformer(Transformer):
    """Build Python values and resolve previously declared constants."""

    def __init__(self):
        """Create a fresh constant table for one input."""
        super().__init__()
        self.constants = {}

    def integer(self, children):
        """Convert the matched token to an integer."""
        return int(children[0])

    def string(self, children):
        """Remove the opening marker and the closing quote."""
        return str(children[0])[len('@"'):-1]

    def array(self, children):
        """Keep array entries in their original order."""
        return children

    def declaration(self, children):
        """Record a constant for later use."""
        name, value = children
        if name in self.constants:
            raise ValueError(f"Line {name.line}: constant {name} is repeated")
        self.constants[name] = value

    def reference(self, children):
        """Return the value of a previously declared constant."""
        name, = children
        if name not in self.constants:
            raise ValueError(f"Line {name.line}: unknown constant {name}")
        return deepcopy(self.constants[name])

    def start(self, children):
        """Return the document value, or None for declarations only."""
        for child in children:
            if child is not None:
                return child
        return None


def translate(source):
    """Parse input, resolve constants, and serialize the result to YAML."""
    tree = PARSER.parse(source)
    try:
        value = ConfigTransformer().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ValueError):
            raise error.orig_exc from None
        raise

    return yaml.safe_dump(value, allow_unicode=True)


def main():
    """Read standard input and write YAML or a diagnostic."""
    try:
        source = sys.stdin.read()
        result = translate(source)
    except UnexpectedInput as error:
        location = f"line {error.line}, column {error.column}"
        print(f"Syntax error at {location}:", file=sys.stderr)
        print(error.get_context(source), file=sys.stderr, end="")
        return 1
    except ValueError as error:
        print(f"Configuration error: {error}", file=sys.stderr)
        return 1

    sys.stdout.write(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
