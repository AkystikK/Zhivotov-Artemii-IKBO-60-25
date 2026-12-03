"""Run variant 11 machine code and save a JSON memory dump."""

import argparse
import json
import sys
from pathlib import Path

from assembler import (
    ADDRESS_WIDTH,
    INSTRUCTION_SIZE,
    LOAD,
    NEG,
    OPCODE_WIDTH,
    OPERAND_WIDTHS,
    READ,
    WRITE,
)


MEMORY_SIZE = 1 << ADDRESS_WIDTH
FIRST_ADDRESS = 0


def load_memory(path):
    """Load machine instructions into the first cells of zeroed memory."""
    binary = path.read_bytes()
    if len(binary) % INSTRUCTION_SIZE:
        raise ValueError(f"Program must contain whole {INSTRUCTION_SIZE}-byte"
                         " instructions")

    count = len(binary) // INSTRUCTION_SIZE
    if count > MEMORY_SIZE:
        raise ValueError("Program does not fit in memory")

    memory = [0] * MEMORY_SIZE
    for address in range(count):
        start = address * INSTRUCTION_SIZE
        word = binary[start:start + INSTRUCTION_SIZE]
        memory[address] = int.from_bytes(word, byteorder="little")
    return memory, count


def decode_instruction(word):
    """Recover the opcode and operand fields from an instruction word."""
    opcode = word & ((1 << OPCODE_WIDTH) - 1)
    if opcode not in OPERAND_WIDTHS:
        raise ValueError(f"Unknown opcode: {opcode}")

    fields = {"A": opcode}
    offset = OPCODE_WIDTH
    for name, width in OPERAND_WIDTHS[opcode].items():
        fields[name] = (word >> offset) & ((1 << width) - 1)
        offset += width
    return fields


def execute_instruction(memory, fields):
    """Execute one instruction in shared memory."""
    opcode = fields["A"]
    if opcode == LOAD:
        memory[fields["B"]] = fields["C"]
    elif opcode == READ:
        address = memory[fields["C"]] + fields["B"]
        if not FIRST_ADDRESS <= address < len(memory):
            raise ValueError(f"Read address outside memory: {address}")
        memory[fields["D"]] = memory[address]
    elif opcode == WRITE:
        memory[fields["C"]] = memory[fields["B"]]
    elif opcode == NEG:
        memory[fields["B"]] = -memory[fields["C"]]
    else:
        raise ValueError(f"Unknown opcode: {opcode}")


def execute_program(memory, count):
    """Fetch each instruction from shared memory, decode it, and execute it."""
    for address in range(count):
        try:
            fields = decode_instruction(memory[address])
            execute_instruction(memory, fields)
        except ValueError as error:
            message = f"Instruction at address {address}: {error}"
            raise ValueError(message) from error


def save_dump(path, memory, first, last):
    """Write all cells in the requested inclusive interval as JSON."""
    cells = {address: memory[address] for address in range(first, last + 1)}
    path.write_text(json.dumps(cells, indent=2) + "\n", encoding="utf-8")


def main():
    """Read the input and dump arguments, run the program, and save memory."""
    parser = argparse.ArgumentParser(description="Variant 11 virtual machine")
    parser.add_argument("--input", type=Path, required=True, help="Binary")
    parser.add_argument("--output", type=Path, required=True, help="JSON file")
    parser.add_argument(
        "--range", dest="memory_range", nargs=2, type=int, required=True,
        metavar=("START", "END"), help="Inclusive address range",
    )
    args = parser.parse_args()
    first, last = args.memory_range

    try:
        if not FIRST_ADDRESS <= first <= last < MEMORY_SIZE:
            raise ValueError(f"Expected 0 <= START <= END < {MEMORY_SIZE}")
        if args.input.resolve() == args.output.resolve():
            raise ValueError("Input and output paths must be different")
        memory, count = load_memory(args.input)
        execute_program(memory, count)
        save_dump(args.output, memory, first, last)
    except (OSError, ValueError) as error:
        print(f"Execution error: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
