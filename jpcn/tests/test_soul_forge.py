"""Exercise the actual C policy and menu service with isolated native bindings."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PROBE = r'''
#include <assert.h>
#include <string.h>
#include "soul_forge_native.h"

void *SoulForgeHostManager;
volatile u16 SoulForgeHostInput[4];
u16 SoulForgeHostHeld;
static u32 reads, removals;
static u32 metadata = 2;
static union { u32 alignment; u8 bytes[0x144]; } manager;
u32 SoulForgeHostSoulMetadata(u32 id) {
    assert(id < 40); ++reads; return metadata;
}
void SoulForgeNativeRemoveLocation(u32 location, u32 index) {
    assert(location == 16 && index == 2);
    ((SoulForgeItem *)(manager.bytes + 0x104))[index].kind = 0;
    ++removals;
}
static u32 *word(u32 offset) { return (u32 *)(manager.bytes + offset); }
static SoulForgeItem *slots(void) { return (SoulForgeItem *)(manager.bytes + 0x104); }
static SoulForgeItem *held(void) { return (SoulForgeItem *)(manager.bytes + 0xF4); }
static void reset(void) {
    unsigned i;
    memset(&manager, 0, sizeof(manager));
    SoulForgeHostManager = manager.bytes;
    *word(0) = 6; *word(0x18) = 16;
    for (i = 0; i < 4; ++i) SoulForgeHostInput[i] = 0;
    SoulForgeHostHeld = 0;
    reads = removals = 0; metadata = 2;
    memset(slots(), 0x5A, 48);
    slots()[0].kind = 2; slots()[0].id = 0; slots()[0].status = 0;
    slots()[0].enhancement = 3;
    slots()[1].kind = 0;
    slots()[2].kind = 7; slots()[2].id = 1;
}
static void expect_reject(void) {
    SoulForgeItem original[3], output, untouched;
    memcpy(original, slots(), 48); memset(&output, 0xA9, 16); untouched = output;
    assert(!SoulForgeEvaluate(slots(), metadata, &output));
    assert(!memcmp(slots(), original, 48)); assert(!memcmp(&output, &untouched, 16));
}
int main(void) {
    SoulForgeItem original[3], output;
    unsigned i, old, level;
    /* All native-boundary combinations, including absent +N, exact cap and
       overflow: every successful output preserves the other 15 bytes. */
    for (old = 0; old <= 20; ++old) for (level = 1; level <= 5; ++level) {
        reset(); slots()[0].enhancement = old;
        memcpy(original, slots(), 48);
        if (old + level <= 20) {
            assert(SoulForgeEvaluate(slots(), level, &output));
            for (i = 0; i < 16; ++i)
                assert(((u8 *)&output)[i] == (i == 6 ? old + level : ((u8 *)original)[i]));
            assert(!memcmp(original, slots(), 48));
        } else { metadata = level; expect_reject(); }
    }
    reset(); slots()[0].id = 746; assert(SoulForgeEvaluate(slots(), 2, &output));
    slots()[0].id = 747; expect_reject();
    reset(); slots()[2].id = 39; assert(SoulForgeEvaluate(slots(), 5, &output));
    slots()[2].id = 40; expect_reject();
    reset(); slots()[0].status = 1; expect_reject();
    reset(); slots()[0].enhancement = 255; expect_reject();
    reset(); slots()[1].kind = 9; expect_reject();
    reset(); slots()[0].kind = 7; slots()[2].kind = 2; expect_reject();
    for (i = 0; i < 4; ++i) {
        reset(); metadata = (u32[]){0, 6, 15, 0x82}[i]; expect_reject();
    }
    /* Enter deterministic confirmation without touching any item or currency. */
    reset(); memcpy(original, slots(), 48); SoulForgeHostInput[1] = 0x80;
    SoulForgeBeforeInput(manager.bytes);
    assert(*word(0x18) == 18 && *word(0x4) == 0);
    assert(*word(0x28) & SOUL_FORGE_PENDING);
    assert(!memcmp(original, slots(), 48) && removals == 0);
    assert(!(SoulForgeHostInput[1] & 0x80));
    /* The native animation is modeled by state 19 and its completion word.
       No commit occurs until completion, then exactly one soul is consumed. */
    *word(0x18) = 19; *word(0x0C) = 0;
    SoulForgeBeforeInput(manager.bytes); assert(removals == 0 && slots()[0].enhancement == 3);
    *word(0x0C) = 1; SoulForgeHostInput[0] = 1;
    SoulForgeBeforeInput(manager.bytes);
    assert(removals == 1 && slots()[0].enhancement == 5 && slots()[2].kind == 0);
    assert(*word(0x18) == 16 && !(*word(0x28) & SOUL_FORGE_PENDING));
    assert(!(SoulForgeHostInput[0] & 1));
    for (i = 0; i < 16; ++i)
        assert(((u8 *)&slots()[0])[i] == (i == 6 ? 5 : ((u8 *)&original[0])[i]));
    assert(!memcmp(&slots()[1], &original[1], 16));
    assert(!memcmp((u8 *)&slots()[2] + 2, (u8 *)&original[2] + 2, 14));
    SoulForgeBeforeInput(manager.bytes); assert(removals == 1 && slots()[0].enhancement == 5);
    /* Cancel and changed-animation inputs leave all item bytes recoverable. */
    reset(); memcpy(original, slots(), 48); *word(0x28) = SOUL_FORGE_PENDING;
    *word(0x18) = 18; SoulForgeHostInput[0] = 2;
    SoulForgeBeforeInput(manager.bytes);
    assert(removals == 0 && !memcmp(original, slots(), 48) && *word(0x18) == 16);
    reset(); memcpy(original, slots(), 48); *word(0x28) = SOUL_FORGE_PENDING;
    *word(0x18) = 18; *word(4) = 1; SoulForgeHostInput[0] = 1;
    SoulForgeBeforeInput(manager.bytes);
    assert(removals == 0 && !memcmp(original, slots(), 48) && *word(0x18) == 16);
    reset(); *word(0x28) = SOUL_FORGE_PENDING; *word(0x18) = 19; *word(0xC) = 1;
    slots()[2].id = 40; memcpy(original, slots(), 48);
    SoulForgeBeforeInput(manager.bytes);
    assert(removals == 0 && reads == 0 && !memcmp(original, slots(), 48));
    assert(*word(0x18) == 16 && !(*word(0x28) & SOUL_FORGE_PENDING));
    /* Right-edge admission, slot-role refusal, and recomputed readiness. */
    reset(); *word(0x18) = 0; *word(4) = 4; held()->kind = 2;
    SoulForgeHostInput[1] = 0x10; SoulForgeHostInput[3] = 0x50; SoulForgeHostHeld = 0x10;
    SoulForgeBeforeInput(manager.bytes);
    assert(*word(0x18) == 16 && *word(4) == 0 && !(SoulForgeHostInput[1] & 0x10));
    assert(SoulForgeHostInput[3] == 0x50); /* debounce source is untouched */
    /* Native working repeats can be republished on subsequent held frames.
       Only the admission direction is suppressed until physical release. */
    for (i = 0; i < 3; ++i) {
        SoulForgeHostInput[1] = 0x50; SoulForgeHostInput[2] = 0x10;
        SoulForgeBeforeInput(manager.bytes);
        assert(SoulForgeHostInput[1] == 0x40 && SoulForgeHostInput[2] == 0);
        *word(4) = 1; /* model a native same-frame move */
        SoulForgeAfterInput(manager.bytes); assert(*word(4) == 0);
    }
    SoulForgeHostHeld = 0; SoulForgeBeforeInput(manager.bytes);
    assert(!(*word(0x28) & SOUL_FORGE_ADMISSION));
    SoulForgeHostHeld = 0x10; SoulForgeHostInput[1] = 0x10;
    SoulForgeBeforeInput(manager.bytes); assert(SoulForgeHostInput[1] == 0x10);
    *word(4) = 2; SoulForgeHostInput[0] = 1;
    SoulForgeBeforeInput(manager.bytes); assert(!(SoulForgeHostInput[0] & 1));
    held()->kind = 0; SoulForgeAfterInput(manager.bytes); assert(*word(0x28) & 4);
    slots()[0].enhancement = 20; SoulForgeAfterInput(manager.bytes); assert(!(*word(0x28) & 4));
    /* Ordinary ore forging is not reclassified or charged by the new service. */
    reset(); held()->kind = 9;
    for (i = 0; i < 3; ++i) slots()[i].kind = 9;
    *word(0x28) = 4; SoulForgeHostInput[0] = 1; SoulForgeHostInput[1] = 0x80;
    memcpy(original, slots(), 48); SoulForgeBeforeInput(manager.bytes); SoulForgeAfterInput(manager.bytes);
    assert(*word(0x28) == 4 && *word(0x18) == 16 && removals == 0 && reads == 0);
    assert(SoulForgeHostInput[0] == 1 && SoulForgeHostInput[1] == 0x80);
    assert(!memcmp(original, slots(), 48));
    for (i = 18; i <= 19; ++i) {
        *word(0x18) = i; *word(0x0C) = 1;
        SoulForgeBeforeInput(manager.bytes); SoulForgeAfterInput(manager.bytes);
        assert(*word(0x18) == i && *word(0x28) == 4 && removals == 0);
        assert(!memcmp(original, slots(), 48));
    }
    return 0;
}
'''


class SoulForgeCTest(unittest.TestCase):
    def test_native_c_policy_and_transaction(self):
        compiler = shutil.which("clang") or shutil.which("cc")
        self.assertIsNotNone(compiler, "a host C compiler is required")
        with tempfile.TemporaryDirectory(prefix="ss2-soul-forge-test-") as directory:
            probe = Path(directory) / "probe.c"
            binary = Path(directory) / "probe"
            probe.write_text(PROBE)
            subprocess.run([
                compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                "-DSOUL_FORGE_HOST_TEST", "-I", str(ROOT / "engine/include"),
                str(ROOT / "engine/soul_forge.c"), str(probe), "-o", str(binary),
            ], check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
