"""Find vector programs in a made-up boot program: no game data and no address of a real one."""

from pathlib import Path
import runpy
import struct
import unittest

vectors = runpy.run_path(str(Path(__file__).with_name("Vector-Programs.py")))
NOP = (0x8000033C, 0x2FF)
WORK = (0x01C2D3, 0x01C002D3)
END = (0x8000033C, 0x2FF | 1 << 30)


def branch(kind, at, to):
    return kind << 25 | (to - at - 1) & 0x7FF, 0x2FF


def back(register=15):
    return 0x24 << 25 | register << 11, 0x2FF


def module(length, extra=0):
    """A routine with a loop, as the materials are: everything is reached from its head, and a jump back ends it."""
    code = [WORK if i % 3 else NOP for i in range(length)]
    code[20 + extra] = branch(0x29, 20 + extra, 4)
    code[-2], code[-1] = back(), NOP
    return code


def shared():
    """The shared routines: a call, a way back, and a routine that only a jump through a register can reach."""
    code = [WORK if i % 3 else NOP for i in range(90)]
    code[30] = branch(0x21, 30, 50)  # comes back to 32
    code[40], code[41] = END, NOP
    code[60], code[61] = back(), NOP
    code[80], code[81] = back(), NOP
    return code


def raw(code):
    return b"".join(struct.pack("<II", *pair) for pair in code)


def boot(base):
    """Machine code that names two addresses, the modules, a packet for unit 0 and the table."""
    body, places = bytearray(64), {}

    def add(name, data):
        body.extend(bytes(-len(body) % 16 + 16))
        places[name] = base + len(body)
        body.extend(data)
        places[name + " end"] = base + len(body)

    add("first", raw(module(60)))
    add("shared", raw(shared()))
    add("second", raw(module(61, 3)))
    packet = [WORK if i % 3 else NOP for i in range(40)]
    packet[10], packet[11], packet[38], packet[39] = END, NOP, END, NOP
    add("packet", struct.pack("<4I", 0x60000000 | 20, 0, 0, 0x4A000000 | 40 << 16 | 8) + raw(packet))
    table = [struct.pack("<II", places[name], places[name + " end"]) for name in ("first", "second", "first")]
    table.append(struct.pack("<II", places["first"] + 16, places["second"]))  # a chance hit inside a module
    add("table", b"".join(table))
    at = places["shared"]
    struct.pack_into("<II", body, 8, 0x3C050000 | (at + 0x8000) >> 16, 0x24A50000 | at & 0xFFFF)
    head = b"\x7fELF" + bytes(24) + struct.pack("<I", 52) + bytes(10) + struct.pack("<HH", 32, 1) + bytes(6)
    return head + struct.pack("<8I", 1, 256, base, base, len(body), len(body), 7, 16) + bytes(256 - 84) + bytes(body), places


class VectorPrograms(unittest.TestCase):
    def test_modules_and_starts_wherever_the_program_lies(self):
        for base in (0x100000, 0x3F7F00, 0x1234560):
            data, places = boot(base)
            found = vectors["modules"](vectors["Program"](data))
            self.assertEqual(sorted(found), [places["first"], places["shared"], places["second"]])
            self.assertEqual(vectors["starts"](found[places["first"]]), [0])
            self.assertEqual(vectors["starts"](found[places["shared"]]), [0, 32, 42, 62, 82])

    def test_files_hold_the_code_memory_and_the_entry(self):
        data, _ = boot(0x200000)
        files = list(vectors["images"](data, 1))
        self.assertEqual(len(files), 7)
        self.assertTrue(all(len(memory) == 16384 for _, memory in files))
        self.assertIn(("001_0100.bin", raw(shared())), [(name, memory[:720]) for name, memory in files])

    def test_unit_0_packets_go_where_they_say(self):
        data, _ = boot(0x200000)
        files = list(vectors["images"](data, 0))
        self.assertEqual([name for name, _ in files], ["000_0040.bin", "000_00A0.bin"])
        self.assertTrue(all(len(memory) == 4096 and not any(memory[:64]) and any(memory[64:72]) for _, memory in files))

    def test_other_files_give_nothing_or_an_error(self):
        with self.assertRaises(ValueError):
            list(vectors["images"](b"no program" * 40, 1))
        data, _ = boot(0x200000)
        empty = data[:256] + bytes(len(data) - 256)
        self.assertEqual(list(vectors["images"](empty, 1)) + list(vectors["images"](empty, 0)), [])

    def test_a_program_may_not_leave_its_module(self):
        code = module(60)
        code[20] = branch(0x29, 20, 300)
        self.assertIsNone(vectors["reach"](code, 0))


if __name__ == "__main__":
    unittest.main()
