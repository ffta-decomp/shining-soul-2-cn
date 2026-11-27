"""Exercise the second-accessory policy against native-layout records."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
#include <assert.h>
#include <string.h>
#include "soul_accessory.h"
static union { u32 alignment; u8 bytes[0x400]; } character, manager;
u8 *SoulAccessoryHostCharacter = character.bytes;
void *SoulAccessoryHostManager = manager.bytes;
u8 SoulAccessoryHostPlayers[4 * 0x154];
volatile u16 SoulAccessoryHostInput[4];
u16 SoulAccessoryHostBgControl;
u16 SoulAccessoryHostHudBgControl;
volatile u16 SoulAccessoryHostHudMap[64];
u32 SoulAccessoryHostQueueCount;
volatile u16 SoulAccessoryHostCaptionSource[3], SoulAccessoryHostCaptionDestination[3];
static unsigned queues;
void NativeQueueCopy(const void *source, void *destination, u32 bytes) {
    assert(source == (const void *)SoulAccessoryHostCaptionSource);
    assert(destination == (void *)SoulAccessoryHostCaptionDestination && bytes == 6);
    memcpy(destination, source, bytes); ++queues;
}
static u8 definitions[96][0x18C];
static unsigned calls, selected[2], player;
const void *SoulAccessoryHostRingDefinition(u32 id) { assert(id < 96); return definitions[id]; }
u32 SoulAccessoryNativeLocalPlayer(void) { return player; }
u32 SoulAccessoryNativeApplyProperties(const void *properties, void *stats, void *modifiers) {
    unsigned i;
    assert(stats == (void *)1 && modifiers == (void *)2 && calls < 2);
    for (i = 0; i < 96; ++i) if (properties == definitions[i] + 0x178) break;
    assert(i < 96); selected[calls++] = i; return 0;
}
static u32 *word(u32 offset) { return (u32 *)(manager.bytes + offset); }
static SoulForgeItem *slot(u32 offset) { return (SoulForgeItem *)(character.bytes + offset); }
static SoulForgeItem *held(void) { return (SoulForgeItem *)(manager.bytes + 0xF4); }
static void reset(void) {
    memset(&character, 0, sizeof(character)); memset(&manager, 0, sizeof(manager));
    memset(SoulAccessoryHostPlayers, 0, sizeof(SoulAccessoryHostPlayers));
    memset((void *)SoulAccessoryHostInput, 0, sizeof(SoulAccessoryHostInput));
    *word(0) = 2; calls = player = queues = 0; SoulAccessoryHostBgControl = 0; SoulAccessoryHostQueueCount = 0;
    slot(0x138)->kind = 6; slot(0x138)->id = 95;
    slot(0x148)->kind = 6; slot(0x148)->id = 3;
}
int main(void) {
    SoulForgeItem before, preview;
    unsigned i;
    reset(); SoulAccessoryApplyRingProperties(definitions[3], (void *)1, (void *)2, 0);
    assert(calls == 2 && selected[0] == 3 && selected[1] == 95);
    /* New-slot preview replaces only the new accessory, preserving the first. */
    reset(); preview = *slot(0x138); preview.id = 4; *word(0x18) = 5;
    SoulAccessoryApplyRingProperties(definitions[4], (void *)1, (void *)2, &preview);
    assert(calls == 2 && selected[0] == 3 && selected[1] == 4);
    /* Original-slot preview remains the native first-ring selection. */
    reset(); *word(0x18) = 6;
    SoulAccessoryApplyRingProperties(definitions[4], (void *)1, (void *)2, &preview);
    assert(calls == 2 && selected[0] == 4 && selected[1] == 95);
    reset(); slot(0x138)->kind = 7;
    SoulAccessoryApplyRingProperties(definitions[3], (void *)1, (void *)2, 0);
    assert(calls == 1 && selected[0] == 3);
    slot(0x138)->kind = 6; slot(0x138)->id = 96; calls = 0;
    SoulAccessoryApplyRingProperties(0, (void *)1, (void *)2, 0); assert(calls == 0);
    /* Old souls retain identity and all payload bytes; only derived activation
       bytes 9/A and local runtime charge are cleared. Other players remain. */
    reset(); memset(slot(0x138), 0x5A, 16); slot(0x138)->kind = 7;
    before = *slot(0x138); player = 2;
    memset(SoulAccessoryHostPlayers, 0xA9, sizeof(SoulAccessoryHostPlayers));
    SoulAccessoryDisableActivation();
    for (i = 0; i < 16; ++i)
        assert(((u8 *)slot(0x138))[i] == ((i == 9 || i == 10) ? 0 : ((u8 *)&before)[i]));
    for (i = 0; i < sizeof(SoulAccessoryHostPlayers); ++i)
        assert(SoulAccessoryHostPlayers[i] == ((i == 2 * 0x154 + 0xCE || i == 2 * 0x154 + 0xCF) ? 0 : 0xA9));
    /* UI permits a ring in the repurposed slot and leaves native A ownership
       handling intact; an old soul can be picked up but not re-equipped. */
    reset(); held()->kind = 6; held()->id = 95; SoulAccessoryHostInput[1] = 0x20;
    SoulAccessoryHostInput[3] = 0x20; SoulAccessoryBeforeInput(manager.bytes);
    assert(*word(0x18) == 5 && !SoulAccessoryHostInput[1] && SoulAccessoryHostInput[3] == 0x20);
    SoulAccessoryHostInput[0] = 1; SoulAccessoryBeforeInput(manager.bytes); assert(SoulAccessoryHostInput[0] == 1);
    held()->id = 96; SoulAccessoryBeforeInput(manager.bytes); assert(!SoulAccessoryHostInput[0]);
    held()->kind = 7; SoulAccessoryHostInput[0] = 1; SoulAccessoryBeforeInput(manager.bytes); assert(!SoulAccessoryHostInput[0]);
    held()->kind = 0; SoulAccessoryHostInput[0] = 1; SoulAccessoryBeforeInput(manager.bytes); assert(SoulAccessoryHostInput[0] == 1);
    reset(); held()->kind = 6; held()->id = 1; *word(0x18) = 6;
    SoulAccessoryHostInput[1] = 0x40; SoulAccessoryBeforeInput(manager.bytes); assert(*word(0x18) == 5);
    SoulAccessoryHostInput[1] = 0x80; SoulAccessoryBeforeInput(manager.bytes); assert(*word(0x18) == 6);
    reset(); *word(0) = 6; held()->kind = 6; SoulAccessoryHostInput[1] = 0x20;
    SoulAccessoryBeforeInput(manager.bytes); assert(*word(0x18) == 0 && SoulAccessoryHostInput[1] == 0x20);
    /* Exact resource guards, queue capacity, forge-mode availability and
       idempotence: only the three native caption map cells are copied. */
    reset(); *word(0) = 6; SoulAccessoryHostBgControl = 0x9A01;
    SoulAccessoryHostCaptionSource[0] = 0; SoulAccessoryHostCaptionSource[1] = 0x4F; SoulAccessoryHostCaptionSource[2] = 0x50;
    SoulAccessoryHostCaptionDestination[0] = 0x53; SoulAccessoryHostCaptionDestination[1] = 0x54; SoulAccessoryHostCaptionDestination[2] = 0x55;
    SoulAccessoryHostQueueCount = 400; SoulAccessoryAfterInput(manager.bytes); assert(queues == 0);
    SoulAccessoryHostQueueCount = 399; SoulAccessoryAfterInput(manager.bytes); assert(queues == 1);
    SoulAccessoryAfterInput(manager.bytes); assert(queues == 1);
    /* Static HUD removal authenticates layout and all six cells before
       writing. Other HP/SP/blink cells survive byte-for-byte. */
    for (i = 0; i < 64; ++i) SoulAccessoryHostHudMap[i] = 0xF001 + i;
    SoulAccessoryHostHudBgControl = 0; SoulAccessoryClearSoulHud();
    assert(SoulAccessoryHostHudMap[16] == 0xF011);
    SoulAccessoryHostHudBgControl = 0x1C08; SoulAccessoryHostHudMap[20] = 0x1234;
    SoulAccessoryClearSoulHud(); assert(SoulAccessoryHostHudMap[16] == 0xF011);
    SoulAccessoryHostHudMap[20] = 0xF015; SoulAccessoryClearSoulHud();
    for (i = 0; i < 64; ++i)
        assert(SoulAccessoryHostHudMap[i] == (i >= 16 && i <= 21 ? 0 : 0xF001 + i));
    SoulAccessoryClearSoulHud(); /* already clear is a safe no-op */
    return 0;
}
'''

class SoulAccessoryCTest(unittest.TestCase):
    def test_record_preservation_dual_properties_and_ui_policy(self):
        compiler = shutil.which("clang") or shutil.which("cc")
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory(prefix="ss2-soul-accessory-") as directory:
            source = Path(directory) / "probe.c"
            binary = Path(directory) / "probe"
            source.write_text(PROBE)
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                "-DSOUL_ACCESSORY_HOST_TEST", "-I", str(ROOT / "engine/include"),
                str(ROOT / "engine/soul_accessory.c"), str(source), "-o", str(binary)],
                check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True, capture_output=True, text=True)

if __name__ == "__main__":
    unittest.main()
