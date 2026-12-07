"""Real ARM/link/install regressions; synthetic ROMs contain no game resources.

Set SS2_TEST_ROM explicitly to the repaired SC input for original-ROM replay and
legacy-output hash checks. This never discovers ROMs or claims runtime acceptance.
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bps_patch
import build
from common import integer, sha256

COMBINED = ROOT / "config/profiles/pgcg-suni007-sc-combined.json"
GEAR = ROOT / "config/profiles/pgcg-suni007-sc-enhancements.json"
BANK = ROOT / "config/profiles/pgcg-suni007-sc-warehouse-browser.json"
LEGACY_HASHES = {
    GEAR: "90fafad88d0c1b79e796585c11f3e935d8603d2a88c1d959d908fc9940c5aad1",
    BANK: "f1d4eb3672ed0279dd4ea2e6d1665856470b5ff066fed2ef730ea50c6a37d6c4",
}


def read(path):
    return json.loads(path.read_text())


def at(profile, offset):
    return [h for h in profile["hooks"] if integer(h["offset"], "offset") == offset]


def synthetic(profile):
    image = bytearray(profile["rom"]["size"])
    for h in profile["hooks"]:
        offset = integer(h["offset"], "offset")
        image[offset:offset + len(bytes.fromhex(h["expected"]))] = bytes.fromhex(h["expected"])
    return bytes(image)


class CombinedProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not COMBINED.exists():
            raise unittest.SkipTest("combined profile not generated yet")
        cls.profile = read(COMBINED)

    def test_single_dispatch_and_complete_legacy_hook_coverage(self):
        p = self.profile
        for name in ("WAREHOUSE_BROWSER_WITH_GEAR", "SOUL_ACCESSORY_ENABLED",
                     "WAREHOUSE_BROWSER_LAZY_CONTEXT"):
            self.assertEqual(p["defines"].get(name), 1)
        for offset, name in ((0x7CA04, "WarehouseBrowserInputBridge"),
                             (0x8B1C, "CombinedFrameBridge")):
            self.assertEqual(len(at(p, offset)), 1)
            self.assertEqual(at(p, offset)[0]["symbol"], name)
        for offset in (0x7CA00, 0x8B18):
            self.assertEqual(len(at(p, offset)), 1)
        self.assertEqual(bytes.fromhex(at(p, 0x1356C)[0]["data"]), struct.pack("<I", 0xCB4))
        replaced = {0x7CA00, 0x7CA04, 0x8B18, 0x8B1C, 0x1356C}
        for legacy in (read(GEAR), read(BANK)):
            for hook in legacy["hooks"]:
                offset = integer(hook["offset"], "offset")
                if offset in replaced:
                    continue
                self.assertEqual(len(at(p, offset)), 1)
                installed = at(p, offset)[0]
                for key in ("kind", "expected", "data", "symbol", "thumb"):
                    self.assertEqual(installed.get(key), hook.get(key), (hex(offset), key))

    def test_installer_refuses_competing_dispatchers(self):
        image = synthetic(self.profile)
        build.validate_install(self.profile, image)
        for offset in (0x7CA04, 0x8B1C):
            p = copy.deepcopy(self.profile)
            p["hooks"].append(copy.deepcopy(at(p, offset)[0]))
            with self.assertRaisesRegex(ValueError, "Overlapping"):
                build.validate_install(p, image)

    @unittest.skipUnless(shutil.which("clang") and shutil.which("arm-none-eabi-ld"),
                         "ARM toolchain unavailable")
    def test_linked_symbols_reproducible_install_and_bps(self):
        explicit = os.environ.get("SS2_TEST_ROM")
        image = Path(explicit).read_bytes() if explicit else synthetic(self.profile)
        if explicit:
            self.assertEqual(sha256(image), self.profile["rom"]["sha256"])
        with tempfile.TemporaryDirectory(prefix="ss2-combined-") as folder:
            parent = Path(folder)
            rom = parent / "input.gba"
            rom.write_bytes(image)
            profile = copy.deepcopy(self.profile)
            profile["rom"]["sha256"] = sha256(image)
            profile_path = parent / "profile.json"
            profile_path.write_text(json.dumps(profile))
            results = []
            for index in range(2):
                output = parent / f"combined-{index}"
                with contextlib.redirect_stdout(io.StringIO()):
                    report = build.main(["--mode", "patch", "--rom", str(rom),
                        "--profile", str(profile_path), "--output-dir", str(output)])
                results.append(output)
                symbols = report["compilation"]["symbols"]
                for name in ("CombinedFrameBridge", "WarehouseBrowserInputBridge",
                             "HealthbarDraw", "WarehouseAvatarDraw",
                             "SoulForgeBeforeInput", "SoulAccessoryBeforeInput"):
                    self.assertIn(name, symbols)
                patched = (output / "shining-soul-2.gba").read_bytes()
                for offset, name in ((0x7CA04, "WarehouseBrowserInputBridge"),
                                     (0x8B1C, "CombinedFrameBridge")):
                    self.assertEqual(struct.unpack_from("<I", patched, offset)[0], symbols[name] | 1)
                self.assertEqual(bps_patch.apply(image, (output / "patch.bps").read_bytes()), patched)
            for name in ("shining-soul-2.gba", "payload.bin", "patch.bps"):
                self.assertEqual((results[0] / name).read_bytes(), (results[1] / name).read_bytes())
            # Optional Info must disappear from both native title sites and
            # linked code/data; the shared gameplay entrypoints remain unique.
            disabled = parent / "without-info"
            with contextlib.redirect_stdout(io.StringIO()):
                off = build.main(["--mode", "patch", "--rom", str(rom),
                    "--profile", str(profile_path), "--output-dir", str(disabled), "--disable-info"])
            off_rom = (disabled / "shining-soul-2.gba").read_bytes()
            self.assertNotIn("info", off["compilation"])
            self.assertFalse(any(name.startswith("TitleInfo") or name == "info_pages"
                                 for name in off["compilation"]["symbols"]))
            info_hooks = [h for h in profile["hooks"] if h.get("feature") == "info"]
            self.assertEqual(len(info_hooks), 5)
            for hook in info_hooks:
                offset = integer(hook["offset"], "offset")
                expected = bytes.fromhex(hook["expected"])
                self.assertEqual(off_rom[offset:offset + len(expected)], expected)
            self.assertEqual(bps_patch.apply(image, (disabled / "patch.bps").read_bytes()), off_rom)
            # Function addresses can relocate when Info is omitted. Resolve
            # each surviving pointer against that build's real ELF symbols.
            for hook in build.without_info(profile)["hooks"]:
                offset = integer(hook["offset"], "offset")
                if hook["kind"] == "pointer32":
                    target = off["compilation"]["symbols"][hook["symbol"]]
                    self.assertEqual(struct.unpack_from("<I", off_rom, offset)[0],
                                     target | int(hook["thumb"]))
            if explicit:
                for legacy, expected in LEGACY_HASHES.items():
                    output = parent / legacy.stem
                    with contextlib.redirect_stdout(io.StringIO()):
                        build.main(["--mode", "patch", "--rom", str(rom), "--profile", str(legacy),
                                    "--output-dir", str(output)])
                    self.assertEqual(sha256((output / "shining-soul-2.gba").read_bytes()), expected)
                    self.assertEqual(bps_patch.apply(image, (output / "patch.bps").read_bytes()),
                                     (output / "shining-soul-2.gba").read_bytes())


class TitleInfoNativeCTest(unittest.TestCase):
    def test_actual_input_and_bounded_frame_submission(self):
        compiler = shutil.which("clang") or shutil.which("cc")
        self.assertIsNotNone(compiler)
        probe = r'''
#include <assert.h>
#include <string.h>
#include "info_title.h"
u32 TitleInfoHostContext[2],TitleInfoHostValid;
u32 TitleInfoHostCount,TitleInfoHostTile,TitleInfoHostCopies,TitleInfoHostBase;
u16 TitleInfoHostPressed,TitleInfoHostRepeat,TitleInfoHostDisplay;
u16 TitleInfoHostColor1,TitleInfoHostColor15;
volatile u16 TitleInfoHostOam[512];
static unsigned calls;
void NativeQueueCopy(const void *src,void *dst,u32 size) {
 assert(src && (unsigned long)dst==0x06010000u+384u*32u && size==20480u); ++calls;
}
static void reset(void) {
 TitleInfoHostContext[0]=TITLE_INFO_SIGNATURE;TitleInfoHostContext[1]=0;
 TitleInfoHostValid=1;TitleInfoHostCount=88;TitleInfoHostTile=384;
 TitleInfoHostCopies=399;TitleInfoHostBase=0x06010000;
 TitleInfoHostPressed=TitleInfoHostRepeat=0;TitleInfoHostDisplay=0x1240;
 TitleInfoHostColor1=0x24e0;TitleInfoHostColor15=0xffff;calls=0;
 for(unsigned i=0;i<512;++i) TitleInfoHostOam[i]=0x1357;
}
int main(void) {
 reset();TitleInfoHostPressed=4;assert(!TitleInfoInput(1));assert(!TitleInfoHostContext[1]);
 assert(TitleInfoInput(0));assert(TitleInfoHostContext[1]==1&&!TitleInfoHostPressed);
 TitleInfoHostRepeat=0x80;assert(TitleInfoInput(0));assert(TitleInfoHostContext[1]==257);
 TitleInfoHostPressed=0x200;assert(TitleInfoInput(0));assert(TitleInfoHostContext[1]==1);
 TitleInfoHostRepeat=0x40;assert(TitleInfoInput(0));assert(TitleInfoHostContext[1]==769);
 TitleInfoDraw();assert(calls==1&&TitleInfoHostCount==128&&TitleInfoHostTile==1024);
 assert((TitleInfoHostOam[0]&0x300)==0x200);assert(TitleInfoHostOam[3]==0x1357);
 assert(TitleInfoHostOam[88*4]==0&&TitleInfoHostOam[88*4+1]==0x8000);
 assert(TitleInfoHostOam[127*4]==128&&TitleInfoHostOam[127*4+1]==(0x8000|224));
 assert(TitleInfoHostOam[127*4+2]==(0xe000|1008));
 for(unsigned i=0;i<128;++i) assert(TitleInfoHostOam[i*4+3]==0x1357);
 reset();TitleInfoHostPressed=4;assert(TitleInfoInput(0));TitleInfoHostPressed=2|8;
 assert(TitleInfoInput(0));assert(!TitleInfoHostContext[1]&&!TitleInfoHostPressed);
 TitleInfoDraw();assert(!calls);
 for(unsigned bad=0;bad<7;++bad) {
  reset();TitleInfoHostContext[1]=1;
  switch(bad){case 0:TitleInfoHostCount=89;break;case 1:TitleInfoHostTile=385;break;
   case 2:TitleInfoHostCopies=400;break;case 3:TitleInfoHostBase=0x06000000;break;
   case 4:TitleInfoHostColor1=0;break;case 5:TitleInfoHostColor15=0;break;
   case 6:TitleInfoHostDisplay=0;break;}
  TitleInfoDraw();assert(!calls&&!TitleInfoHostContext[1]);
  assert(TitleInfoHostOam[0]==0x1357); /* refusal changes no native objects */
 }
 reset();TitleInfoHostValid=0;TitleInfoHostPressed=4;assert(!TitleInfoInput(0));
 TitleInfoDraw();assert(!calls);
 reset();TitleInfoHostContext[0]=0;TitleInfoHostPressed=4;assert(!TitleInfoInput(0));
 reset();TitleInfoHostContext[1]=0xff01;assert(TitleInfoInput(0));assert(!TitleInfoHostContext[1]);
 return 0;
}
'''
        with tempfile.TemporaryDirectory(prefix="ss2-info-test-") as folder:
            temp = Path(folder)
            (temp / "info_pages.h").write_text(
                '#define INFO_PAGE_COUNT 4\n#define INFO_PAGE_BYTES 20480\n'
                'static const u32 info_pages[4][5120] = {{0}};\n')
            (temp / "probe.c").write_text(probe)
            binary = temp / "probe"
            import subprocess
            subprocess.run([compiler, "-std=c11", "-Wall", "-Wextra", "-Werror",
                "-DTITLE_INFO_HOST_TEST", "-I", str(ROOT / "engine/include"), "-I", str(temp),
                str(ROOT / "engine/info_title.c"), str(temp / "probe.c"), "-o", str(binary)],
                check=True, capture_output=True, text=True)
            subprocess.run([str(binary)], check=True, capture_output=True, text=True)


if __name__ == "__main__":
    unittest.main()
