"""Exercise validated native resource traversal and head-only tile preparation."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
#include <assert.h>
#include <string.h>
#include "warehouse_avatar.h"
static union { u32 alignment; u8 bytes[4096]; } rom;
const u8 *WarehouseAvatarHostRom = rom.bytes;
u32 WarehouseAvatarHostRomBytes = sizeof(rom.bytes);
static const u32 ids[9]={0x5000D,0x50022,0x50018,0x5001C,0x50030,0x5002B,0x50014,0x50026,0x50086};
static unsigned raw, calls, fail_resource, short_palette;
static u8 output[128], original[128];
static u16 colors[16], old_colors[16];
u32 WarehouseAvatarHostClassResource(u32 c) { assert(c < 9); raw=c; return ids[c]; }
const u8 *WarehouseAvatarNativeResolve(u32 id) {
    u32 base=ids[raw]&65535; ++calls;
    if(fail_resource) return 0;
    if(id==(0x50000|base)) return rom.bytes;
    if(id==(0x50000|(base+1))) return rom.bytes+512;
    if(id==(0x60000|base)) return rom.bytes+1024;
    if(id==(0x80000|base)) return rom.bytes+2048;
    if(id==(0x60000|(base+1))) return rom.bytes+2560-short_palette;
    assert(0); return 0;
}
static void put16(unsigned off, unsigned v) { rom.bytes[off]=v; rom.bytes[off+1]=v>>8; }
static void put32(unsigned off, u32 v) { put16(off,v); put16(off+2,v>>16); }
static unsigned get_pixel(const u8 *tiles,unsigned width,unsigned x,unsigned y) {
    unsigned tile=(y/8)*(width/8)+x/8;
    return tiles[tile*32+(y%8)*4+x%8/2]>>(4*(x%2))&15;
}
static void reset(void) {
    unsigned x,y,v;
    memset(&rom,0,sizeof(rom));
    put16(0,1); put16(2,9); put32(4,12); put32(8,64);
    put16(14,1); put32(20,12); /* frame 0 => one object at 24 */
    put16(24,0xE3); put16(26,0x81F4); /* native 32x32 unflipped */
    put16(164,8); put32(168,32); put16(192,0); /* animation 8 frame list */
    for(y=0;y<32;++y) for(x=0;x<32;++x) {
        /* Body sentinel 15 must never reach the head crop. */
        v=y>=20 ? 15 : x<4 || x>=28 ? 0 : 1+(x+y)%14;
        rom.bytes[1024+(y/8*4+x/8)*32+y%8*4+x%8/2] |= v<<(4*(x%2));
    }
    for(v=0;v<16;++v) for(x=0;x<16;++x) put16(2048+v*32+x*2,v*16+x);
    memset(output,0xA9,sizeof(output)); memcpy(original,output,sizeof(output));
    memset(colors,0xC7,sizeof(colors)); memcpy(old_colors,colors,sizeof(colors));
    calls=fail_resource=short_palette=0;
}
static void reject(void) {
    assert(!WarehouseAvatarPrepare(0,0,output,colors));
    assert(!memcmp(output,original,sizeof(output)) && !memcmp(colors,old_colors,sizeof(colors)));
}
int main(void) {
    unsigned c,v,x,y;
    for(c=0;c<9;++c) for(v=0;v<16;++v) {
        reset(); assert(WarehouseAvatarPrepare(c,v,output,colors)); assert(raw==c && calls==5);
        assert(WarehouseAvatarPaletteKey(c,v)==(u32)(unsigned long)(rom.bytes+2048));
        for(x=0;x<16;++x) assert(colors[x]==v*16+x);
        for(y=0;y<16;++y) for(x=0;x<16;++x) {
            unsigned value=get_pixel(output,16,x,y);
            assert(value==1+(4+x*3/2+y*5/4)%14 && value!=15);
        }
    }
    reset(); assert(!WarehouseAvatarPaletteKey(9,0) && !WarehouseAvatarPaletteKey(0,16) && calls==0);
    assert(!WarehouseAvatarPrepare(9,0,output,colors) && calls==0);
    assert(!WarehouseAvatarPrepare(0,16,output,colors) && calls==0);
    assert(!WarehouseAvatarPrepare(0,0,output,(u16 *)(output+64)) && calls==0);
    reset(); fail_resource=1; assert(!WarehouseAvatarPaletteKey(0,0)); reject();
    reset(); short_palette=32; assert(!WarehouseAvatarPaletteKey(0,15)); reject();
    reset(); put16(2,8); reject(); /* animation missing */
    reset(); put32(8,0xFFFFFFFF); reject();
    reset(); put32(168,0xFFFFFFF0); reject();
    reset(); put16(192,1); reject(); /* bad frame index */
    reset(); put32(4,508); reject();
    reset(); put16(14,2); reject(); /* multiple objects */
    reset(); put32(20,0xFFFFFFF0); reject();
    reset(); put16(24,0x10E3); reject(); /* bpp/affine/shape flags */
    reset(); put16(26,0x91F4); reject(); /* flipped */
    reset(); put16(26,0xC1F4); reject(); /* 64x64 */
    reset(); put16(28,0x1000); reject(); /* other palette */
    reset(); put16(28,20); reject(); /* source object exceeds pixel section */
    return 0;
}
'''
class WarehouseAvatarTests(unittest.TestCase):
    def test_native_layout_prepare_and_failure_atomicity(self):
        compiler=shutil.which("clang") or shutil.which("cc")
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory(prefix="ss2-avatar-") as directory:
            source=Path(directory)/"probe.c";binary=Path(directory)/"probe"
            source.write_text(PROBE)
            subprocess.run([compiler,"-std=c11","-Wall","-Wextra","-Werror",
                "-DWAREHOUSE_AVATAR_HOST_TEST","-I",str(ROOT/"engine/include"),
                str(ROOT/"engine/warehouse_avatar.c"),str(source),"-o",str(binary)],
                check=True,capture_output=True,text=True)
            subprocess.run([str(binary)],check=True,capture_output=True,text=True)
if __name__=="__main__": unittest.main()
