import sys
import os
import re

# ==============================================================================
# HARDWARE DEFINITIONS & MAPS
# ==============================================================================

REGISTER_MAP = {
    "A": 0, "B": 1, "C": 2, "D": 3,
    "E": 4, "F": 5, "X": 6, "Y": 7
}

JMP_COND_MAP = {
    "JC": 0, "JNC": 1, "JZ": 2, "JNZ": 3,
    "JN": 4, "JNN": 5, "JV": 6, "JNV": 7
}
# the conditional calls and returns use the same conditions: CALLZ label, RETNC...
CALL_COND_MAP = {"CALL" + name[1:]: cond for name, cond in JMP_COND_MAP.items()}
RET_COND_MAP = {"RET" + name[1:]: cond for name, cond in JMP_COND_MAP.items()}

SYSTEM_OPS = {
    "RET": 1, "PUSHF": 5, "POPF": 6, "HALT": 7
}

DIRECTIVES_ORG  = [".ORG", "ORG"]
DIRECTIVES_WORD = [".DW", "DW", ".WORD", "WORD", ".VEC", "VEC", ".VECTOR", "VECTOR"]
DIRECTIVES_BYTE = [".DB", "DB", ".BYTE", "BYTE"]
DIRECTIVES_RAW  = [".RAW", "RAW"]   # one whole 16-bit word as-is (for hand-encoded instructions)
DIRECTIVES_EQU  = [".EQU", "EQU"]   # .EQU NAME value: a constant, usable anywhere a number is
DIRECTIVES_TABLE = [".TABLE", "TABLE"]   # bytes for LDT A, XY: one per word, with LDT's opcode in the high byte

LDT_WORD = (0x1F << 11) | (0 << 8)  # LDT A, XY (base opcode 0x1F, subop 0)

# ==============================================================================
# TOKENIZER & PARSER HELPERS
# ==============================================================================

def clean_and_tokenize(raw_line):
    line = raw_line.split(';')[0].strip()
    if not line:
        return None, []
    
    # everything is case-insensitive (mnemonics, registers and labels)
    line = line.upper()

    label = None
    # only treat ':' as a label separator if it's not a HIGH:/LOW: prefix
    first = line.split()[0]
    if ':' in first and not first.startswith(("HIGH:", "LOW:")):
        parts = line.split(':', 1)
        label = parts[0].strip()
        line = parts[1].strip()

    if not line:
        return label, []

    # memory operands of the ALU: "[ XY ]" becomes one token, "[XY]"
    line = re.sub(r"\[\s*", "[", line)
    line = re.sub(r"\s*\]", "]", line)

    tokens = [t.strip() for t in line.replace(',', ' ').split() if t.strip()]
    return label, tokens

def parse_val(val_str, symbol_table):
    if val_str.startswith(("LOW:", "HIGH:")):
        prefix, rest = val_str.split(":", 1)
        val = parse_val(rest, symbol_table)
        if not 0 <= val <= 0xFFFF:
            raise ValueError(f"'{rest}' ({val}) doesn't fit in 16 bits")
        return (val & 0xFF) if prefix == "LOW" else (val >> 8)
    if val_str in symbol_table:
        return symbol_table[val_str]
    if '+' in val_str[1:]:
        # sums of numbers and symbols, like SIEVE+LIMIT+1
        return sum(parse_val(part, symbol_table) for part in val_str.split('+'))
    if val_str.startswith(("0x", "0X")):
        return int(val_str, 16)
    if val_str.isdigit() or (val_str.startswith('-') and val_str[1:].isdigit()):
        return int(val_str, 10)
    raise ValueError(f"Unknown symbol or invalid value: '{val_str}'")

def reg(name):
    if name not in REGISTER_MAP:
        raise ValueError(f"Unknown register '{name}'")
    return REGISTER_MAP[name]

def imm8(val_str, symbol_table):
    # 8-bit immediates/zero-page addresses: 0..255, or -128..-1 (two's complement)
    val = parse_val(val_str, symbol_table)
    if not -128 <= val <= 255:
        raise ValueError(f"Value '{val_str}' ({val}) doesn't fit in 8 bits")
    return val & 0xFF

# ==============================================================================
# PSEUDOINSTRUCTION EXPANDER
# ==============================================================================

def expand_pseudoinstructions(mnemonic, tokens):
    # Single-instruction pseudos
    if mnemonic == "NOP":
        return [("MOV", ["A", "A"])]
    if mnemonic == "SHL" and tokens == ["A"]:
        return [("ADD", ["A", "A"])]
    if mnemonic == "ROL" and tokens == ["A"]:
        return [("ADC", ["A", "A"])]

    # Multi-instruction pseudos
    if mnemonic == "PUSH" and tokens == ["XY"]:
        return [("PUSH", ["X"]), ("PUSH", ["Y"])]
    if mnemonic == "POP" and tokens == ["XY"]:
        return [("POP", ["Y"]), ("POP", ["X"])]

    # Direct JMP/CALL/JCC/CALLcc label -> 2-word instruction (see design-decisions/jumps.md)
    # Word 1: opcode + target high byte, Word 2: opcode + target low byte
    if mnemonic in ["JMP", "CALL"] or mnemonic in JMP_COND_MAP or mnemonic in CALL_COND_MAP:
        if len(tokens) == 1 and tokens[0] not in ["MAR", "XY"]:
            target = tokens[0]
            return [
                (mnemonic, [f"HIGH:{target}"]),
                (mnemonic, [f"LOW:{target}"])
            ]

    return [(mnemonic, tokens)]

# ==============================================================================
# 16-BIT INSTRUCTION ENCODER
# ==============================================================================

def encode_instruction(mnemonic, tokens, symbol_table):
    if mnemonic in SYSTEM_OPS:
        return (0x1F << 11) | (SYSTEM_OPS[mnemonic] << 8)

    if mnemonic == "LDT":
        if tokens == ["A", "XY"]:
            return LDT_WORD
        if tokens == ["A", "XY+"]:
            return (0x1F << 11) | (0x2 << 8)
        raise SyntaxError("LDT only exists as LDT A, XY and LDT A, XY+")

    # Base Opcode 25 (0x19): Conditional Returns (cond in subop)
    if mnemonic in RET_COND_MAP:
        if tokens:
            raise SyntaxError(f"{mnemonic} doesn't take operands")
        return (0x19 << 11) | (RET_COND_MAP[mnemonic] << 8)

    # Base Opcode 26 (0x1A): Conditional Direct Calls (2 words, cond in subop)
    if mnemonic in CALL_COND_MAP:
        if tokens[0] in ["MAR", "XY"]:
            raise SyntaxError(f"{mnemonic} only exists with a label")
        val = parse_val(tokens[0], symbol_table)
        return (0x1A << 11) | (CALL_COND_MAP[mnemonic] << 8) | (val & 0xFF)

    if mnemonic == "MOV":
        if tokens[0] == "SP" and tokens[1] == "MAR":
            return (0x1E << 11) | (0x0 << 8)
        elif tokens[0] == "MAR" and tokens[1] == "SP":
            return (0x1E << 11) | (0x1 << 8)
        elif tokens[0] == "SP" and tokens[1] == "XY":
            return (0x1E << 11) | (0x2 << 8)
        elif tokens[0] == "X" and tokens[1] == "SPH":
            return (0x1E << 11) | (0x6 << 8)
        elif tokens[0] == "Y" and tokens[1] == "SPL":
            return (0x1E << 11) | (0x7 << 8)
    elif mnemonic == "INC" and tokens[0] == "SP":
        return (0x1E << 11) | (0x3 << 8)
    elif mnemonic == "DEC" and tokens[0] == "SP":
        return (0x1E << 11) | (0x4 << 8)

    # Base Opcode 2 (0x02), Subops 2-5: MAR & XY pointer arithmetic
    if mnemonic in ["INC", "DEC"] and tokens[0] in ["MAR", "XY"]:
        subop = {("INC", "MAR"): 2, ("DEC", "MAR"): 3,
                 ("INC", "XY"): 4,  ("DEC", "XY"): 5}[(mnemonic, tokens[0])]
        return (0x02 << 11) | (subop << 8)

    # Base Opcode 27 (0x1B): Conditional Direct Jumps (2 words, cond in subop)
    # Base Opcode 28 (0x1C): Conditional Jumps to XY (cond in subop)
    if mnemonic in JMP_COND_MAP:
        subop = JMP_COND_MAP[mnemonic]
        if tokens[0] == "XY":
            return (0x1C << 11) | (subop << 8)
        if tokens[0] == "MAR":
            raise SyntaxError(f"{mnemonic} MAR doesn't exist, use {mnemonic} XY or {mnemonic} label")
        val = parse_val(tokens[0], symbol_table)
        return (0x1B << 11) | (subop << 8) | (val & 0xFF)

    # Base Opcode 29 (0x1D): Unconditional Jumps & Calls
    # Subop 0: JMP imm16 (2 words), 1: CALL imm16 (2 words)
    # Subop 2: JMP MAR, 3: JMP XY, 4: CALL MAR, 5: CALL XY
    if mnemonic in ["JMP", "CALL"]:
        indirect = {("JMP", "MAR"): 2, ("JMP", "XY"): 3,
                    ("CALL", "MAR"): 4, ("CALL", "XY"): 5}
        if (mnemonic, tokens[0]) in indirect:
            return (0x1D << 11) | (indirect[(mnemonic, tokens[0])] << 8)
        subop = 0 if mnemonic == "JMP" else 1
        val = parse_val(tokens[0], symbol_table)
        return (0x1D << 11) | (subop << 8) | (val & 0xFF)

    if mnemonic == "MOV" and tokens[0] in ["MARL", "MARH"]:
        bit_8 = 1 if tokens[0] == "MARH" else 0
        src = tokens[1]
        if src in REGISTER_MAP:
            return (0x03 << 11) | (bit_8 << 8) | (reg(src) << 5)
        else:
            val = imm8(src, symbol_table)
            return (0x02 << 11) | (bit_8 << 8) | (val & 0xFF)

    if mnemonic == "MOV" and tokens[0] in REGISTER_MAP:
        r_dest = reg(tokens[0])
        src = tokens[1]
        if src in REGISTER_MAP:
            return (0x01 << 11) | (r_dest << 8) | (reg(src) << 5)
        else:
            val = imm8(src, symbol_table)
            return (0x00 << 11) | (r_dest << 8) | (val & 0xFF)

    if mnemonic == "LD":
        r_dest = reg(tokens[0])
        src = tokens[1]
        if src == "MAR":
            return (0x05 << 11) | (r_dest << 8)
        elif src == "XY":
            if tokens[0] in ["X", "Y"]:
                raise SyntaxError(f"LD {tokens[0]}, XY doesn't exist: X and Y can't load from the address they point to")
            return (0x06 << 11) | (r_dest << 8)
        elif src == "XY+":
            if tokens[0] in ["X", "Y"]:
                raise SyntaxError(f"LD {tokens[0]}, XY+ doesn't exist: X and Y can't load while XY counts")
            return (0x10 << 11) | (r_dest << 8)
        elif src == "MAR+":
            return (0x11 << 11) | (r_dest << 8)
        else:
            val = imm8(src, symbol_table)
            return (0x04 << 11) | (r_dest << 8) | (val & 0xFF)

    if mnemonic == "ST":
        target = tokens[0]
        r_src = reg(tokens[1])
        if target == "MAR":
            return (0x08 << 11) | (r_src << 5)
        elif target == "XY":
            return (0x09 << 11) | (r_src << 5)
        elif target == "XY+":     # Base Opcode 2, subops 6-7, with the source register in [7:5]
            return (0x02 << 11) | (0x6 << 8) | (r_src << 5)
        elif target == "MAR+":
            return (0x02 << 11) | (0x7 << 8) | (r_src << 5)
        else:
            # ST zp, reg: bits [7:5] are part of the address, so the source register
            # goes in [10:8] and SRC_SEL switches the source decoder to read it from there
            val = imm8(target, symbol_table)
            return (0x07 << 11) | (r_src << 8) | (val & 0xFF)

    if mnemonic == "PUSH":
        return (0x0A << 11) | (reg(tokens[0]) << 5)   # source register goes in [7:5] (REG_OE)
    if mnemonic == "POP":
        return (0x0B << 11) | (reg(tokens[0]) << 8)

    if mnemonic == "INC" and tokens[0] == "A": return (0x15 << 11)
    if mnemonic == "DEC" and tokens[0] == "A": return (0x16 << 11)
    if mnemonic == "SHR" and tokens[0] == "A": return (0x17 << 11)
    if mnemonic == "ROR" and tokens[0] == "A": return (0x18 << 11)

    # ALU A, REG (0x0C), A, Imm (0x0D), A, [zp] (0x0E) and A, [XY] (0x0F): the subop is the operation
    alu_subops = {"ADD": 0, "ADC": 1, "SUB": 2, "SBC": 3, "AND": 4, "OR": 5, "XOR": 6, "CP": 7}

    if mnemonic in alu_subops:
        if len(tokens) != 2 or tokens[0] != "A":
            raise SyntaxError(f"{mnemonic} only works on A: {mnemonic} A, REG / Imm / [zp] / [XY]")
        subop = alu_subops[mnemonic]
        src = tokens[1]
        if src in REGISTER_MAP:
            return (0x0C << 11) | (subop << 8) | (reg(src) << 5)
        if src in ["[XY]", "XY"]:
            return (0x0F << 11) | (subop << 8)
        if src.startswith("[") and src.endswith("]"):
            val = imm8(src[1:-1], symbol_table)
            return (0x0E << 11) | (subop << 8) | (val & 0xFF)
        val = imm8(src, symbol_table)
        return (0x0D << 11) | (subop << 8) | (val & 0xFF)

    raise SyntaxError(f"Unknown instruction or invalid format: {mnemonic} {' '.join(tokens)}")

# ==============================================================================
# INCLUDES
# ==============================================================================

INCLUDE_RE = re.compile(r'^\s*\.?INCLUDE\s+"?([^";]+?)"?\s*(;.*)?$', re.IGNORECASE)

def expand_includes(filepath, seen=None):
    # replaces every '.INCLUDE "file"' line with the contents of that file
    # (paths are relative to the file that includes them)
    seen = set() if seen is None else seen
    filepath = os.path.abspath(filepath)
    if filepath in seen:
        raise RecursionError(f"'{filepath}' includes itself")
    seen.add(filepath)

    with open(filepath, 'r') as f:
        lines = f.read().splitlines()

    out = []
    for line in lines:
        m = INCLUDE_RE.match(line)
        if m:
            inc = os.path.join(os.path.dirname(filepath), m.group(1).strip())
            out.append(expand_includes(inc, seen))
        else:
            out.append(line)
    seen.discard(filepath)
    return "\n".join(out)

# ==============================================================================
# TWO-PASS ASSEMBLER ENGINE
# ==============================================================================

class AssemblerError(Exception):
    def __init__(self, line_num, line, error):
        super().__init__(f"Line {line_num}: {error}\n    {line.strip()}")

def assemble(source_code, default_origin=0xC000):
    lines = source_code.splitlines()
    symbol_table = {}
    parsed_program = []
    current_address = default_origin

    # PASS 1: Build Symbol Table & Word Allocations
    for line_num, raw_line in enumerate(lines, 1):
        try:
            label, tokens = clean_and_tokenize(raw_line)
        
            if label:
                clean_label = label.lstrip('.')
                if clean_label in symbol_table:
                    raise NameError(f"Duplicate label '{label}'")
                symbol_table[clean_label] = current_address
                symbol_table[f".{clean_label}"] = current_address

            if tokens:
                mnemonic = tokens[0].upper()
            
                if mnemonic in DIRECTIVES_ORG:
                    current_address = parse_val(tokens[1], symbol_table)
                    continue

                if mnemonic in DIRECTIVES_EQU:
                    if len(tokens) != 3:
                        raise SyntaxError("Expected .EQU NAME value")
                    name = tokens[1]
                    if name in symbol_table:
                        raise NameError(f"Duplicate symbol '{name}'")
                    # the value must be a number or an already defined symbol
                    symbol_table[name] = parse_val(tokens[2], symbol_table)
                    continue
            
                if mnemonic in DIRECTIVES_WORD:
                    for token in tokens[1:]:
                        parsed_program.append({
                            "line_num": line_num,
                            "address": current_address,
                            "type": "WORD_LOW",
                            "val_str": token
                        })
                        parsed_program.append({
                            "line_num": line_num,
                            "address": current_address + 1,
                            "type": "WORD_HIGH",
                            "val_str": token
                        })
                        current_address += 2
                    continue

                if mnemonic in DIRECTIVES_RAW:
                    for token in tokens[1:]:
                        parsed_program.append({
                            "line_num": line_num,
                            "address": current_address,
                            "type": "RAW",
                            "val_str": token
                        })
                        current_address += 1
                    continue

                if mnemonic in DIRECTIVES_TABLE:
                    for token in tokens[1:]:
                        parsed_program.append({
                            "line_num": line_num,
                            "address": current_address,
                            "type": "TABLE",
                            "val_str": token
                        })
                        current_address += 1
                    continue

                if mnemonic in DIRECTIVES_BYTE:
                    for token in tokens[1:]:
                        parsed_program.append({
                            "line_num": line_num,
                            "address": current_address,
                            "type": "DB",
                            "val_str": token
                        })
                        current_address += 1
                    continue
            
                expanded_ops = expand_pseudoinstructions(mnemonic, tokens[1:])
                for exp_mnemonic, exp_operands in expanded_ops:
                    parsed_program.append({
                        "line_num": line_num,
                        "address": current_address,
                        "type": "INST",
                        "mnemonic": exp_mnemonic,
                        "operands": exp_operands
                    })
                    current_address += 1
        except Exception as e:
            raise AssemblerError(line_num, raw_line, e)

    # PASS 2: Encode Machine Words
    binary_words = []
    used_addresses = {}
    for item in parsed_program:
        line_num = item["line_num"]
        try:
            if item["address"] in used_addresses:
                raise ValueError(f"Address 0x{item['address']:04X} is already used by line {used_addresses[item['address']]}")
            used_addresses[item["address"]] = line_num

            itype = item["type"]
            if itype == "WORD_LOW":
                word = parse_val(item["val_str"], symbol_table) & 0xFF
            elif itype == "WORD_HIGH":
                word = (parse_val(item["val_str"], symbol_table) >> 8) & 0xFF
            elif itype == "DB":
                word = imm8(item["val_str"], symbol_table)
            elif itype == "TABLE":
                word = LDT_WORD | imm8(item["val_str"], symbol_table)
            elif itype == "RAW":
                word = parse_val(item["val_str"], symbol_table)
                if not 0 <= word <= 0xFFFF:
                    raise ValueError(f"Value '{item['val_str']}' doesn't fit in 16 bits")
            else:
                word = encode_instruction(item["mnemonic"], item["operands"], symbol_table)
        except Exception as e:
            raise AssemblerError(line_num, lines[line_num - 1], e)

        binary_words.append((item["address"], word))

    return symbol_table, binary_words

# ==============================================================================
# OUTPUT FORMATTER (16-BIT RAW HEX FOR DIGITAL)
# ==============================================================================

def generate_digital_hex(binary_words, rom_size=0x4000):
    header = "v2.0 raw\n"
    rom_array = [0x0000] * rom_size

    for addr, word in binary_words:
        if 0xC000 <= addr <= 0xFFFF:
            offset = addr - 0xC000
        elif 0 <= addr < rom_size:
            offset = addr
        else:
            raise ValueError(f"Address 0x{addr:04X} out of bounds!")

        rom_array[offset] = word

    lines = [f"{w:04X}" for w in rom_array]
    return header + "\n".join(lines)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python assembler.py <file.asm>")
        sys.exit(1)

    asm_filepath = sys.argv[1]
    
    try:
        asm_code = expand_includes(asm_filepath)
    except FileNotFoundError as e:
        print(f"Error: File '{e.filename}' not found.")
        sys.exit(1)

    try:
        symbols, word_data = assemble(asm_code)
    except AssemblerError as e:
        print(f"Error: {e}")
        sys.exit(1)

    print(f"--- Assembling {asm_filepath} ---")
    print("\n[Symbol Table]")
    for sym, addr in symbols.items():
        if not sym.startswith('.'):
            print(f"  {sym:<12} -> 0x{addr:04X}")

    print("\n[Assembled Output]")
    for addr, word in word_data:
        print(f"  0x{addr:04X}: 0x{word:04X}")

    hex_output = generate_digital_hex(word_data)
    output_filepath = os.path.splitext(asm_filepath)[0] + ".hex"
    with open(output_filepath, 'w') as f:
        f.write(hex_output)
        
    print(f"\nSuccessfully generated '{output_filepath}'")
