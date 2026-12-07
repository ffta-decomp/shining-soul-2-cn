"""Install AU2P stack hooks against authenticated retail instructions."""
import struct


def install(rom, symbols):
    def patch(offset, original, data):
        expected = bytes.fromhex(original)
        if len(expected) != len(data) or rom[offset:offset+len(data)] != expected:
            raise ValueError(f"AU2P item stack hook mismatch at {offset:#x}")
        rom[offset:offset+len(data)] = data

    def jump(symbol):
        return struct.pack("<HHI", 0x4b00, 0x4718, symbols[symbol] | 1)

    patch(0x5ab20, "f0b5071c38880349", jump("StackAddHook"))
    patch(0x68700, "f4f74efc01214942", jump("StackPickupSpaceHook"))
    patch(0x5fc80, "f0b557464e464546e0b48ab0",
          struct.pack("<HHHHI", 0xb410, 0x4c01, 0x4720, 0x46c0, symbols["StackIconHook"] | 1))
    patch(0x5d580, "011c182908d80548", jump("StackClearBag"))
    patch(0x80210, "101ce83000680830", jump("StackAmountDrawHook"))
    patch(0x61168, "0023a82149008c46", jump("StackFieldCount"))
    patch(0x80e50, "002309480068a824", jump("StackMenuCount"))
    # The replaced bag-count loop jumps past this space. Use it as a
    # near Thumb veneer for the three authenticated consumption calls.
    patch(0x80e58, "6400011908880128", jump("StackRemoveHook"))
    for offset, original in ((0x7e46a, "fdf785fc"), (0x7c9f8, "fff7bef9"), (0x7eb9e, "fdf7ebf8")):
        delta = (0x80e58 - offset - 4) // 2
        patch(offset, original, struct.pack("<HH", 0xf000 | ((delta >> 11) & 0x7ff), 0xf800 | (delta & 0x7ff)))
