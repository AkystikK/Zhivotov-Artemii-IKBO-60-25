"""Parse variant 11 assembly instructions from CSV."""

import argparse
import csv
import sys
from pathlib import Path


INSTRUCTION_FORMATS = {
    "LOAD": (26, "BC"),
    "READ": (70, "BCD"),
    "WRITE": (29, "BC"),
    "NEG": (106, "BC"),
}


def parse_instruction(row):
    """Turn one CSV row into a dictionary of instruction fields."""
    command, *operands = row
    command = command.strip()

    if command not in INSTRUCTION_FORMATS:
        raise ValueError(f"Unknown instruction: {command!r}")

    opcode, field_names = INSTRUCTION_FORMATS[command]
    if len(operands) != len(field_names):
        raise ValueError(f"{command} expects {len(field_names)} operands")

    fields = {"A": opcode}
    for name, operand in zip(field_names, operands):
        fields[name] = int(operand, 10)

    return fields


def read_program(path):
    """Read CSV rows and report the line number of a broken instruction."""
    program = []
    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.reader(source, strict=True)
        try:
            for row in rows:
                if row:
                    program.append(parse_instruction(row))
        except (ValueError, csv.Error) as error:
            raise ValueError(f"Line {rows.line_num}: {error}") from error

    return program


def print_fields(program):
    """Print the fields of each instruction as A=value, B=value, and so on."""
    for instruction in program:
        fields = [f"{name}={value}" for name, value in instruction.items()]
        print(", ".join(fields))


def main():
    """Read command-line arguments and show fields in test mode."""
    parser = argparse.ArgumentParser(description="Variant 11 CSV assembler")
    parser.add_argument("--input", type=Path, required=True, help="Input CSV")
    parser.add_argument(
        "--output", type=Path, required=True,
        help="Binary output path for stage 2",
    )
    parser.add_argument("--test", action="store_true", help="Print fields")
    args = parser.parse_args()

    try:
        program = read_program(args.input)
    except (OSError, ValueError) as error:
        print(f"Assembly error: {error}", file=sys.stderr)
        return 1

    if args.test:
        print_fields(program)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
