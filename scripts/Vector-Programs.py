"""Find the vector programs in the player's own boot program, so that setup can compile them before the game needs them.

This game keeps the code of vector unit 1 without upload commands: a table names the start and the end of every module, and it makes the commands
while it runs. The physics code of vector unit 0 lies in finished upload packets. No address is written down here, so the editions that setup
accepts can all be read the same way. Tested against the programs that a race of SLUS-20721 1.00 starts.

The idea of reading the starts out of the boot program and the look at upload packets come from tools/vectors.py of my Kaido Battle 2 port."""

import struct

SIZE = {0: 4096, 1: 16384}  # bytes of code memory of the two units
B, BAL, JR, JALR = 0x20, 0x21, 0x24, 0x25
BRANCHES = (B, BAL, 0x28, 0x29, 0x2C, 0x2D, 0x2E, 0x2F)  # with a distance in the instruction


class Program:
    """The boot program (ELF) by the addresses it runs at."""

    def __init__(self, data):
        self.data, self.parts = data, []
        if data[:4] != b"\x7fELF" or len(data) < 52:
            raise ValueError("The boot program is not an ELF file")
        table, = struct.unpack_from("<I", data, 28)
        size, count = struct.unpack_from("<HH", data, 42)
        for i in range(count):
            kind, offset, address, _, length = struct.unpack_from("<5I", data, table + i * size)
            if kind == 1 and length and offset + length <= len(data):
                self.parts.append((address, address + length, offset))

    def at(self, address, length):
        """The place in the file of these bytes; None if they do not lie in one part of the program."""
        for low, high, offset in self.parts:
            if low <= address and address + length <= high:
                return address - low + offset
        return None

    def words(self):
        for low, high, offset in self.parts:
            skip = -low % 4
            for i, (word,) in enumerate(struct.iter_unpack("<I", self.data[offset + skip:offset + skip + (high - low - skip) // 4 * 4])):
                yield low + skip + i * 4, word


def pairs(code):
    return list(struct.iter_unpack("<II", code))


def jump(pair):
    """The kind of jump in the lower half; None if there is none. With bit 31 of the upper half the lower half is a number."""
    low, up = pair
    return None if up >> 31 or low >> 25 not in (*BRANCHES, JR, JALR) else low >> 25


def reach(code, entry):
    """Numbers of the instruction pairs that belong to a program, as the runner counts them: along branches and on behind calls, not along
    jumps through a register. None if they leave the code."""
    found, open_ = set(), [entry]
    while open_:
        i = open_.pop()
        while i not in found:
            if not 0 <= i < len(code):
                return None
            found.add(i)
            kind = jump(code[i])
            if kind is None and not code[i][1] >> 30 & 1:
                i += 1
                continue
            if i + 1 >= len(code):
                return None
            found.add(i + 1)  # the instruction behind a jump or an end still runs
            if kind in BRANCHES:
                open_.append(i + 1 + (((code[i][0] & 0x7FF) ^ 0x400) - 0x400))
            if kind in (BAL, JALR):
                open_.append(i + 2)
            if code[i][1] >> 30 & 1 or kind in (B, JR, JALR, BAL):
                break
            i += 2
    return found


def looks_like_code(code):
    """In vector code many instruction pairs do nothing in one half, and the upper half never has its bits 25 and 26 set."""
    if any(up >> 25 & 3 for _, up in code):
        return False
    idle = sum(low in (0x8000033C, 0x80000000) or up & 0x7FFFFFF == 0x2FF for low, up in code)
    return idle > len(code) * .08


def starts(code):
    """Numbers of the pairs where a program can start: the head, the places behind an end and those a call comes back to, and code behind other
    jumps that the head does not contain. The runner looks a program up again wherever a jump through a register leads."""
    head = reach(code, 0) or set()
    found = {0}
    for i, pair in enumerate(code[:-2]):
        kind = jump(pair)
        if (pair[1] >> 30 & 1 or kind in (BAL, JALR) or kind in (B, JR) and i + 2 not in head) and code[i + 2] != (0, 0):
            found.add(i + 2)
    return sorted(found)


def named(program):
    """Neighbouring pairs of addresses in tables and in code, and all addresses that code names."""
    couples, in_code = set(), set()
    before = None
    upper, recent = {}, []
    for address, word in program.words():
        if before is not None and before < word <= before + SIZE[1] and not before & 15 and not word & 7:
            couples.add((before, word))
        before = word
        kind, source, target, number = word >> 26, word >> 21 & 31, word >> 16 & 31, word & 0xFFFF
        if kind == 15:  # LUI
            upper[target] = number << 16, address
        elif kind in (9, 25) and source in upper and address - upper[source][1] <= 64:  # ADDIU, DADDIU
            value = upper[source][0] + (number ^ 0x8000) - 0x8000
            in_code.add(value)
            recent = [item for item in recent if address - item[1] <= 64]
            couples.update((low, high) for other, _ in recent for low, high in ((min(value, other), max(value, other)),)
                           if low < high <= low + SIZE[1] and not low & 15 and not high & 7)
            recent.append((value, address))
    return couples, in_code


def modules(program):
    """Address and instruction pairs of every module of vector unit 1."""
    couples, in_code = named(program)
    found = {}

    def code_of(low, high):
        place = program.at(low, high - low)
        return None if place is None else pairs(program.data[place:place + high - low])

    for low, high in sorted(couples):
        if high - low < 256:
            continue
        code = code_of(low, high)
        if code is None or code[0] == (0, 0) or not looks_like_code(code):
            continue
        inside = reach(code, 0)
        if inside and len(inside) > 24 and (low not in found or len(code) < len(found[low])):
            found[low] = code
    # A start in the middle of another module is a chance hit.
    ends = {}
    for low in sorted(found):
        if not any(other < low < end for other, end in ends.items()):
            ends[low] = low + len(found[low]) * 8
    # Code between two modules that only instructions name, such as the shared routines: it begins behind a filled up place.
    order = sorted(ends)
    for left, right in zip(order, order[1:]):
        for low in sorted(value for value in in_code if ends[left] <= value < right and not value & 15 and right - value <= SIZE[1]):
            place = program.at(low - 8, 8)
            code = code_of(low, right)
            if place is None or any(program.data[place:place + 8]) or code is None or not looks_like_code(code):
                continue
            inside = reach(code, 0)
            if inside and len(inside) > 24:
                found[low], ends[low] = code, right
                break
    return {low: found[low] for low in sorted(ends)}


def packets(program):
    """Address in vector unit 0 and instruction pairs of every finished upload packet: a DMA tag, an upload command and the code."""
    for low, high, offset in program.parts:
        for at in range(offset - low % 16 % 16 + (16 if low % 16 else 0), offset + high - low - 16, 16):
            tag, address, _, command = struct.unpack_from("<4I", program.data, at)
            if tag & 0xFFFF0000 != 0x60000000 or address or command >> 24 != 0x4A:
                continue
            to, count = (command & 0xFFFF) * 8, command >> 16 & 255 or 256
            if to + count * 8 > SIZE[0] or count * 8 > (tag & 0xFFFF) * 16 or at + 16 + count * 8 > offset + high - low:
                continue
            code = pairs(program.data[at + 16:at + 16 + count * 8])
            if looks_like_code(code):
                yield to, code


def key(memory, entry):
    """The number a program of unit 0 is known by (reachable() and program_key() of the runner): the translator leaves out a file whose name
    does not hold it. For unit 1 it works the number out itself."""
    code = pairs(memory)
    count, found, open_ = len(code), set(), [entry // 8]
    while open_:
        i, last = open_.pop(), False
        while i not in found:
            found.add(i)
            if last:
                break
            kind = jump(code[i])
            last = bool(code[i][1] >> 30 & 1) or kind in (B, BAL, JR, JALR)
            if kind in BRANCHES:
                open_.append((i + 1 + (((code[i][0] & 0x7FF) ^ 0x400) - 0x400)) % count)
            if kind in (BAL, JALR):
                open_.append((i + 2) % count)
            i = (i + 1) % count
    number = 0xCBF29CE484222325 ^ entry
    for i in sorted(found):
        for byte in struct.pack("<3I", i * 8, *code[i]):
            number = (number ^ byte) * 0x100000001B3 & 0xFFFFFFFFFFFFFFFF
    return number


def images(data, unit):
    """Name and content of a file for each start, as the runner takes them: the whole code memory, the key and the entry in the name."""
    program = Program(data)
    parts = packets(program) if unit == 0 else ((0, code) for code in modules(program).values())
    for number, (to, code) in enumerate(parts):
        memory = bytearray(SIZE[unit])
        memory[to:to + len(code) * 8] = b"".join(struct.pack("<II", *pair) for pair in code)
        for start in starts(code):
            entry = to + start * 8
            yield f"{number if unit else key(memory, entry):016X}_{entry:04X}.bin", bytes(memory)


def write(data, unit, folder):
    files = dict(images(data, unit))
    for name, memory in files.items():
        (folder / name).write_bytes(memory)
    return len(files)
