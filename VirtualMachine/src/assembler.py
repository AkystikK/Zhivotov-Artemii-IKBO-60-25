"""Assemble variant 11 instructions from CSV into machine code."""

import argparse
import csv
import sys
from pathlib import Path


ADDRESS_WIDTH = 14
LOAD = 26
READ = 70
WRITE = 29
NEG = 106

INSTRUCTION_FORMATS = {
    "LOAD": (LOAD, {"B": ADDRESS_WIDTH, "C": 11}),
    "READ": (READ, {"B": 11, "C": ADDRESS_WIDTH, "D": ADDRESS_WIDTH}),
    "WRITE": (WRITE, {"B": ADDRESS_WIDTH, "C": ADDRESS_WIDTH}),
    "NEG": (NEG, {"B": ADDRESS_WIDTH, "C": ADDRESS_WIDTH}),
}
OPERAND_WIDTHS = {
    opcode: widths for opcode, widths in INSTRUCTION_FORMATS.values()
}
OPCODE_WIDTH = 7
INSTRUCTION_SIZE = 7
MIN_OPERAND = 0


def parse_instruction(row):
    """Turn one CSV row into a dictionary of instruction fields."""
    command, *operands = row
    command = command.strip()

    if command not in INSTRUCTION_FORMATS:
        raise ValueError(f"Unknown instruction: {command!r}")

    opcode, widths = INSTRUCTION_FORMATS[command]
    if len(operands) != len(widths):
        raise ValueError(f"{command} expects {len(widths)} operands")

    fields = {"A": opcode}
    for name, operand in zip(widths, operands):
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


def encode_instruction(fields):
    """Pack instruction fields into seven bytes with the low byte first."""
    opcode = fields["A"]
    encoded = opcode
    offset = OPCODE_WIDTH

    for name, width in OPERAND_WIDTHS[opcode].items():
        value = fields[name]
        limit = 1 << width
        if not MIN_OPERAND <= value < limit:
            raise ValueError(f"Field {name} does not fit in {width} bits")
        encoded |= value << offset
        offset += width

    return encoded.to_bytes(INSTRUCTION_SIZE, byteorder="little")


def print_bytes(instructions):
    """Print one hexadecimal byte sequence per instruction."""
    for instruction in instructions:
        print(", ".join(f"0x{byte:02X}" for byte in instruction))


def main():
    """Read the input CSV, write the binary program, and report the result."""
    parser = argparse.ArgumentParser(description="Variant 11 CSV assembler")
    parser.add_argument("--input", type=Path, required=True, help="Input CSV")
    parser.add_argument(
        "--output", type=Path, required=True, help="Binary output file",
    )
    parser.add_argument("--test", action="store_true", help="Print bytes")
    args = parser.parse_args()

    try:
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Input and output paths must be different")
        program = read_program(args.input)
        instructions = [encode_instruction(fields) for fields in program]
        args.output.write_bytes(b"".join(instructions))
    except (OSError, ValueError) as error:
        print(f"Assembly error: {error}", file=sys.stderr)
        return 1

    print(f"Assembled {len(instructions)} instructions.")
    if args.test:
        print_bytes(instructions)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
