"""Find vector programs in a made-up boot program: no game data and no address of a real one."""

import os
from pathlib import Path
import runpy
import shutil
import struct
import subprocess
import tempfile
import unittest
import zipfile

vectors = runpy.run_path(str(Path(__file__).with_name("Vector-Programs.py")))
ARCHIVE = os.environ.get("RECOMP_BACKEND_ARCHIVE")
COMPILER = shutil.which("clang++") or shutil.which("g++")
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
        self.assertIn(("0000000000000001_0100.bin", raw(shared())), [(name, memory[:720]) for name, memory in files])

    def test_unit_0_packets_go_where_they_say(self):
        data, _ = boot(0x200000)
        files = list(vectors["images"](data, 0))
        self.assertEqual([name[16:] for name, _ in files], ["_0040.bin", "_00A0.bin"])
        self.assertTrue(all(len(memory) == 4096 and not any(memory[:64]) and any(memory[64:72]) for _, memory in files))

    @unittest.skipUnless(ARCHIVE and COMPILER and os.name != "nt", "needs the pinned archive and a compiler")
    def test_unit_0_names_hold_the_key_of_the_runner(self):
        """The translator skips every program whose name holds another number, and the game then interprets it: pictures do not show that."""
        code = [WORK if i % 3 else NOP for i in range(512)]
        code[6], code[7] = branch(0x21, 6, 40), branch(0x29, 7, 100)  # a branch behind a call does not count
        code[20], code[21] = END, NOP
        code[44] = 0x25 << 25 | 1 << 16 | 15 << 11, 0x2FF
        code[60] = 0x40 << 25, 0x2FF | 1 << 31  # a number, not a jump
        code[70], code[71] = back(), NOP
        code[509] = branch(0x28, 509, 300)  # and on over the end of the memory
        code[320] = branch(0x20, 320, 290)
        files = [(key, memory) for key, memory in vectors["images"](boot(0x200000)[0], 0)]
        files += [(f"{vectors['key'](raw(code), entry):016X}_{entry:04X}.bin", raw(code)) for entry in (0, 64, 320, 480, 4000, 4072)]
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            with zipfile.ZipFile(ARCHIVE) as archive:
                for item in archive.infolist():
                    if "/runtime/include/" in item.filename and not item.is_dir():
                        target = work / "include" / item.filename.split("/runtime/include/")[1]
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(archive.read(item))
            (work / "key.cpp").write_text("""#include "ps2/vu_ops.hpp"
#include <cstdio>
#include <cstdlib>
int main(int, char **name) {
    std::vector<unsigned char> code(4096);
    while (*++name) {
        std::FILE *file = std::fopen(*name, "rb");
        const unsigned entry = std::strtoul(*name + 17, nullptr, 16);
        if (!file || std::fread(code.data(), 1, 4096, file) != 4096) return 1;
        std::fclose(file);
        std::printf("%016llX_%04X.bin\\n", (unsigned long long)ps2::vu::program_key(code.data(), ps2::vu::reachable(code.data(), 4095, entry), entry), entry);
    }
}
""", encoding="ascii")
            subprocess.run([COMPILER, "-std=c++20", "-msse4.1", "-I", str(work / "include"), str(work / "key.cpp"), "-o", str(work / "key")], check=True)
            for name, memory in files:
                (work / name).write_bytes(memory)
            names = [name for name, _ in files]
            answer = subprocess.run([str(work / "key"), *names], cwd=work, check=True, capture_output=True, text=True)
            self.assertEqual(answer.stdout.split(), names)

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
