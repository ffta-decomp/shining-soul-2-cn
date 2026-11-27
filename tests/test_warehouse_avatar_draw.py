"""Compile the actual frame renderer against bounded OAM/queue service mocks."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''
#include <assert.h>
#include <string.h>
#include "warehouse_browser.h"
#include "warehouse_avatar.h"
void WarehouseAvatarDraw(void);
u32 WarehouseAvatarHostOamCount,WarehouseAvatarHostTileCursor;
u32 WarehouseAvatarHostVramBase,WarehouseAvatarHostCopyCount;
u16 WarehouseAvatarHostDisplay;
volatile u16 WarehouseAvatarHostOam[512];
void *WarehouseAvatarHostManager;
u32 WarehouseAvatarHostPending;
static u32 manager[0x189],tile_words[32],palette_words[8],stamp;
static u32 ready,owner,kind,variant,lease,key,fail_prepare,null_outputs;
static u32 prepares,keys,acquires,loads,copies,last_bytes,last_destination,palette_queued;
static const void *last_source;
static u8 queued[96];
u32 WarehouseBrowserReady(void *m) { return ready && m && m==WarehouseAvatarHostManager; }
u32 WarehouseBrowserOwner(void) { return owner; }
u32 WarehouseBrowserClass(void) { return kind; }
u32 WarehouseBrowserAppearance(void) { return variant; }
u32 *WarehouseBrowserUiState(void) { return null_outputs&1 ? 0 : &stamp; }
u8 *WarehouseBrowserAvatarTiles(void) { return null_outputs&2 ? 0 : (u8 *)tile_words; }
u16 *WarehouseBrowserAvatarPalette(void) { return null_outputs&4 ? 0 : (u16 *)palette_words; }
u32 WarehouseAvatarPrepare(u32 c,u32 v,u8 *tiles,u16 *palette) {
    u32 i; assert(c==kind && v==variant); ++prepares;
    if(fail_prepare) return 0;
    for(i=0;i<128;++i) tiles[i]=(u8)i;
    palette[0]=0; palette[1]=0;
    for(i=2;i<15;++i) palette[i]=(u16)i;
    palette[15]=0x7fff; return 1;
}
u32 WarehouseAvatarPaletteKey(u32 c,u32 v) { assert(c==kind && v==variant); ++keys; return key; }
u32 WarehouseBrowserAvatarAcquire(u32 k,u16 v) { assert(k==key && v==variant); ++acquires; return lease; }
void WarehouseBrowserNativeLoadPalette(u32 bank,const void *p,u32 banks) {
    assert(bank==16+lease && banks==1 && p==palette_words); ++loads;
    if(palette_queued) { ++WarehouseAvatarHostCopyCount; palette_queued=0; }
}
void WarehouseBrowserNativeQueueCopy(const void *p,void *destination,u32 bytes) {
    assert(p==tile_words && bytes==96); ++copies; ++WarehouseAvatarHostCopyCount;
    last_source=p; last_bytes=bytes; last_destination=(u32)(unsigned long)destination;
    memcpy(queued,p,96);
}
static void frame(void) {
    u32 i;
    WarehouseAvatarHostOamCount=3; WarehouseAvatarHostTileCursor=100;
    WarehouseAvatarHostCopyCount=7; palette_queued=1;
    for(i=0;i<128;++i) { WarehouseAvatarHostOam[i*4]=0x200; WarehouseAvatarHostOam[i*4+1]=0; WarehouseAvatarHostOam[i*4+2]=0; WarehouseAvatarHostOam[i*4+3]=0xA55A; }
    /* Three original normal4bpp objects use unrelated bank0. */
    for(i=0;i<3;++i) { WarehouseAvatarHostOam[i*4]=0; WarehouseAvatarHostOam[i*4+2]=0; }
}
static void reset(void) {
    memset(manager,0,sizeof manager); memset(tile_words,0xA9,sizeof tile_words);
    memset(palette_words,0,sizeof palette_words); memset(queued,0,sizeof queued);
    manager[0]=4; manager[0x18/4]=13; WarehouseAvatarHostManager=manager;
    WarehouseAvatarHostDisplay=0x1F40; WarehouseAvatarHostVramBase=0x06010000;
    WarehouseAvatarHostPending=0; ready=1; owner=kind=variant=stamp=0;
    lease=4; key=0x08001200; prepares=keys=acquires=loads=copies=0;
    fail_prepare=null_outputs=0; frame();
}
static void no_draw(void) { WarehouseAvatarDraw(); assert(!copies && !loads); }
static void budgets_and_metadata(void) {
    reset(); WarehouseAvatarHostOamCount=127; no_draw(); assert(!prepares);
    reset(); WarehouseAvatarHostTileCursor=1022; no_draw(); assert(!prepares);
    reset(); WarehouseAvatarHostCopyCount=399; no_draw(); assert(!prepares);
    reset(); WarehouseAvatarHostVramBase=0x06000000; no_draw();
    reset(); WarehouseAvatarHostDisplay=0x1F00; no_draw();
    reset(); WarehouseAvatarHostDisplay=0x0F40; no_draw();
    reset(); ready=0; no_draw();
    reset(); WarehouseAvatarHostManager=0; no_draw();
    reset(); manager[0]=3; no_draw();
    reset(); manager[0x18/4]=12; no_draw();
    reset(); manager[0x28/4]=1; no_draw();
    reset(); owner=8; no_draw(); assert(!prepares);
    reset(); kind=9; no_draw(); assert(!prepares);
    reset(); variant=16; no_draw(); assert(!prepares);
    for(u32 i=1;i<=4;i<<=1) { reset(); null_outputs=i; no_draw(); assert(!prepares); }
}
static void exact_allocation_and_packing(void) {
    reset(); WarehouseAvatarHostOamCount=126; WarehouseAvatarHostTileCursor=1021;
    WarehouseAvatarHostCopyCount=398;
    WarehouseAvatarDraw();
    assert(copies==1 && loads==1 && last_bytes==96 && last_source==tile_words);
    assert(last_destination==0x06017FA0 && last_destination+last_bytes==0x06018000);
    assert(WarehouseAvatarHostCopyCount==400 && WarehouseAvatarHostOamCount==128 && WarehouseAvatarHostTileCursor==1024);
    assert(WarehouseAvatarHostOam[504]==(60|0x8000));
    assert(WarehouseAvatarHostOam[505]==166 && WarehouseAvatarHostOam[506]==(1021|0x4000));
    assert(WarehouseAvatarHostOam[508]==80 && WarehouseAvatarHostOam[509]==166);
    assert(WarehouseAvatarHostOam[510]==(1023|0x4000));
    assert(WarehouseAvatarHostOam[507]==0xA55A && WarehouseAvatarHostOam[511]==0xA55A);
    for(u32 i=0;i<32;++i) { assert(queued[i]==i); assert(queued[32+i]==64+i); }
    /* Authored owner1: bright top stem at(3,0), dark lower-right shadow. */
    assert((queued[64+1]>>4)==15);
    assert((queued[64+4+2]&15)==1);
    assert(tile_words[24]==key); /* Fourth tile holds key, outside96B FIFO. */
}
static void cache_and_pending_lifetime(void) {
    u8 before[128];
    reset(); WarehouseAvatarDraw(); assert(prepares==1 && keys==1);
    frame(); WarehouseAvatarDraw(); assert(prepares==1 && keys==1 && copies==2);
    WarehouseAvatarHostPending=1; owner=1; memcpy(before,tile_words,128);
    frame(); WarehouseAvatarDraw();
    assert(prepares==1 && copies==2 && !memcmp(before,tile_words,128));
    WarehouseAvatarHostPending=0; frame(); WarehouseAvatarDraw();
    assert(prepares==2 && keys==2 && copies==3);
    /* A queued cache may be reused unchanged; only repurposing is blocked. */
    WarehouseAvatarHostPending=1; frame(); WarehouseAvatarDraw();
    assert(prepares==2 && copies==4);
}
static void collisions_and_failures(void) {
    reset(); WarehouseAvatarHostOam[2]=0x4000; no_draw(); assert(acquires==1);
    reset(); WarehouseAvatarHostOam[0]=0x200; WarehouseAvatarHostOam[2]=0x4000;
    WarehouseAvatarDraw(); assert(copies==1); /* Disabled normal OBJ. */
    reset(); WarehouseAvatarHostOam[0]=0x300; WarehouseAvatarHostOam[2]=0x4000;
    no_draw(); /* Affine double-size remains visible. */
    reset(); WarehouseAvatarHostOam[0]=0x2000; no_draw(); /*8bpp uses allbanks.*/
    reset(); fail_prepare=1; no_draw(); assert(prepares==1 && !acquires && !stamp);
    reset(); key=0; no_draw(); assert(prepares==1 && !acquires && !stamp);
    reset(); lease=0xFFFF; no_draw(); assert(prepares==1 && stamp);
    lease=4; frame(); WarehouseAvatarDraw(); assert(prepares==1 && copies==1);
}
int main(void) { budgets_and_metadata(); exact_allocation_and_packing(); cache_and_pending_lifetime(); collisions_and_failures(); return 0; }
'''

@unittest.skipUnless(shutil.which('clang'),'host clang required')
class AvatarDrawTests(unittest.TestCase):
    def test_actual_c_frame_cache_budget_and_ownership(self):
        with tempfile.TemporaryDirectory(prefix='ss2-avatar-draw-') as d:
            source=Path(d)/'probe.c'; source.write_text(PROBE)
            output=Path(d)/'probe'
            subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',
                '-DWAREHOUSE_AVATAR_DRAW_HOST_TEST','-I',str(ROOT/'engine/include'),
                str(ROOT/'engine/warehouse_avatar_draw.c'),str(source),'-o',str(output)],
                check=True,capture_output=True)
            result=subprocess.run([str(output)],capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)

if __name__=='__main__': unittest.main()
