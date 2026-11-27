"""Actual C slot-art service with deferred native-word-copy queue fixtures."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PROBE=r'''
#include <assert.h>
#include <string.h>
#include "soul_accessory.h"
static union { u32 aligned; u8 bytes[0x400]; } manager,character;
u8 *SoulAccessoryHostCharacter=character.bytes;
void *SoulAccessoryHostManager=manager.bytes;
u8 SoulAccessoryHostPlayers[4*0x154];
volatile u16 SoulAccessoryHostInput[4];
u16 SoulAccessoryHostBgControl,SoulAccessoryHostHudBgControl;
volatile u16 SoulAccessoryHostHudMap[64];
u32 SoulAccessoryHostQueueCount,SoulAccessoryHostPendingRows;
volatile u16 SoulAccessoryHostSlotSource[68],SoulAccessoryHostSlotDestination[68];
static const u16 art[3][4]={{0,0x18A,0x18B,0},{0,0x1AA,0x1AB,0},{0,0x4F,0x50,0}};
static const u16 old[3][4]={{0x1D5,0x1D6,0x1D7,0},{0x1F5,0x1F6,0x1F7,0},{0x53,0x54,0x55,0}};
struct Copy { const void *source; void *destination; u32 bytes,fullmap; };
static struct Copy events[8];
static u32 event_count,patches;
static u16 native_source[68],native_destination[68];
const void *SoulAccessoryHostRingDefinition(u32 id) { (void)id; return 0; }
u32 SoulAccessoryNativeLocalPlayer(void) { return 0; }
u32 SoulAccessoryNativeApplyProperties(const void *p,void *s,void *m) { (void)p;(void)s;(void)m;return 0; }
void NativeQueueCopy(const void *source,void *destination,u32 bytes) {
    unsigned offset=(unsigned)((const u16 *)source-(const u16 *)SoulAccessoryHostSlotSource);
    assert(offset==0 || offset==32 || offset==64);
    assert(destination==(void *)(SoulAccessoryHostSlotDestination+offset));
    assert(bytes==8 && !(bytes&3) && SoulAccessoryHostQueueCount<400);
    assert(event_count<8);
    events[event_count++]=(struct Copy){source,destination,bytes,0};
    ++SoulAccessoryHostQueueCount; ++patches;
}
static void native_reload(void) {
    assert(event_count<8 && SoulAccessoryHostQueueCount<400);
    events[event_count++]=(struct Copy){0,0,0,1}; ++SoulAccessoryHostQueueCount; SoulAccessoryHostPendingRows=7;
}
static void flush(void) {
    for(u32 n=0;n<event_count;++n) {
        const struct Copy *c=&events[n];
        if(c->fullmap) {
            memcpy((void *)SoulAccessoryHostSlotSource,native_source,sizeof native_source);
            memcpy((void *)SoulAccessoryHostSlotDestination,native_destination,sizeof native_destination);
        } else {
            /* Real native013CC..13DA: CpuSet32 truncates bytes to words. */
            memcpy(c->destination,c->source,(c->bytes>>2)*4);
        }
    }
    event_count=0; SoulAccessoryHostQueueCount=SoulAccessoryHostPendingRows=0;
}
static void reset(void) {
    memset(&manager,0,sizeof manager); memset(&character,0,sizeof character);
    SoulAccessoryHostManager=manager.bytes; *(u32 *)manager.bytes=2;
    SoulAccessoryHostBgControl=0x9A01; SoulAccessoryHostQueueCount=SoulAccessoryHostPendingRows=event_count=patches=0;
    for(u32 i=0;i<68;++i) {
        SoulAccessoryHostSlotSource[i]=(u16)(0xB000+i);
        SoulAccessoryHostSlotDestination[i]=(u16)(0xC000+i);
        native_source[i]=(u16)(0xD000+i); native_destination[i]=(u16)(0xE000+i);
    }
    for(u32 r=0;r<3;++r) {
        memcpy((void *)(SoulAccessoryHostSlotSource+r*32),art[r],8);
        memcpy((void *)(SoulAccessoryHostSlotDestination+r*32),old[r],8);
        memcpy(native_source+r*32,art[r],8); memcpy(native_destination+r*32,old[r],8);
    }
}
static void matched(void) {
    for(u32 r=0;r<3;++r) assert(!memcmp((const void *)(SoulAccessoryHostSlotDestination+r*32),art[r],8));
}
static void only_rectangle_changed(const u16 before[68]) {
    for(u32 i=0;i<68;++i) if(i%32>=4) assert(SoulAccessoryHostSlotDestination[i]==before[i]);
}
static void modes_and_deferred_source(void) {
    for(u32 mode=2;mode<=6;++mode) if(mode!=5) {
        u16 before[68]; reset(); *(u32 *)manager.bytes=mode;
        memcpy(before,(const void *)SoulAccessoryHostSlotDestination,sizeof before);
        SoulAccessoryMatchSlotArt(); assert(patches==3 && event_count==3);
        /* Enqueuing must not mutate VRAM before the native VBlank drain. */
        assert(!memcmp(before,(const void *)SoulAccessoryHostSlotDestination,sizeof before));
        for(u32 n=0;n<3;++n) { assert(events[n].bytes==8); assert(events[n].source==(const void *)(SoulAccessoryHostSlotSource+n*32)); }
        flush(); matched(); only_rectangle_changed(before);
        SoulAccessoryMatchSlotArt(); assert(patches==3 && event_count==0);
    }
}
static void guards_and_preflight(void) {
    for(u32 r=0;r<3;++r) for(u32 cell=0;cell<4;++cell) {
        reset(); SoulAccessoryHostSlotSource[r*32+cell]^=1;
        SoulAccessoryMatchSlotArt(); assert(!patches && !event_count);
        reset(); SoulAccessoryHostSlotDestination[r*32+cell]=0x7FFF;
        SoulAccessoryMatchSlotArt(); assert(!patches && !event_count);
    }
    reset(); SoulAccessoryHostQueueCount=398; SoulAccessoryMatchSlotArt(); assert(!patches);
    SoulAccessoryHostQueueCount=397; SoulAccessoryMatchSlotArt(); assert(patches==3 && SoulAccessoryHostQueueCount==400);
    for(u32 mode=0;mode<=7;++mode) if(mode<2 || mode>6 || mode==5) {
        reset(); *(u32 *)manager.bytes=mode; SoulAccessoryMatchSlotArt(); assert(!patches);
    }
    reset(); SoulAccessoryHostBgControl=0; SoulAccessoryMatchSlotArt(); assert(!patches);
    reset(); SoulAccessoryHostManager=0; SoulAccessoryMatchSlotArt(); assert(!patches);
}
static void partial_recovery(void) {
    reset();
    for(u32 r=0;r<3;++r) memcpy((void *)(SoulAccessoryHostSlotDestination+r*32),art[r],8);
    SoulAccessoryHostSlotDestination[66]=0x55;
    SoulAccessoryHostQueueCount=399; SoulAccessoryMatchSlotArt();
    assert(patches==1 && events[0].source==(const void *)(SoulAccessoryHostSlotSource+64));
    flush(); matched();
}
static void pending_mask_budget(void) {
    reset();
    for(u32 r=0;r<3;++r) memcpy((void *)(SoulAccessoryHostSlotDestination+r*32),art[r],8);
    SoulAccessoryHostPendingRows=2; SoulAccessoryHostQueueCount=400;
    SoulAccessoryMatchSlotArt(); assert(!patches);
    SoulAccessoryHostQueueCount=399; SoulAccessoryMatchSlotArt();
    assert(patches==1 && events[0].source==(const void *)(SoulAccessoryHostSlotSource+32));
    flush(); matched();
    SoulAccessoryHostPendingRows=7; SoulAccessoryHostQueueCount=398;
    SoulAccessoryMatchSlotArt(); assert(patches==1 && event_count==0);
}
static void native_reload_before_patch(void) {
    reset(); native_reload(); SoulAccessoryMatchSlotArt();
    assert(event_count==4 && events[0].fullmap && patches==3);
    flush(); matched(); only_rectangle_changed(native_destination);
}
static void already_matched_then_pending_reload(void) {
    reset();
    for(u32 r=0;r<3;++r) memcpy((void *)(SoulAccessoryHostSlotDestination+r*32),art[r],8);
    native_reload(); SoulAccessoryMatchSlotArt();
    flush(); matched();
}
int main(int argc,char **argv) {
    (void)argv;
    if(argc>1) { already_matched_then_pending_reload(); return 0; }
    modes_and_deferred_source(); guards_and_preflight(); partial_recovery(); pending_mask_budget(); native_reload_before_patch(); return 0;
}
'''

@unittest.skipUnless(shutil.which('clang'),'host clang required')
class AccessoryArtTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='ss2-accessory-art-')
        source=Path(cls.temp.name)/'probe.c';source.write_text(PROBE)
        cls.output=Path(cls.temp.name)/'probe'
        result=subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror',
            '-DSOUL_ACCESSORY_HOST_TEST','-I',str(ROOT/'engine/include'),
            str(ROOT/'engine/soul_accessory.c'),str(source),'-o',str(cls.output)],capture_output=True,text=True)
        if result.returncode: raise RuntimeError(result.stderr)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def run_probe(self,*args):
        result=subprocess.run([str(self.output),*args],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
    def test_actual_c_aligned_deferred_rows_guards_and_original_reload(self):
        self.run_probe()
    def test_already_acc_before_pending_fullmap_reload_stays_acc(self):
        self.run_probe('already-matched-reload')

if __name__=='__main__': unittest.main()
