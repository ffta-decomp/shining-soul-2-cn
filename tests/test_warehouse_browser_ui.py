"""Native-layout UI policy tests; Flash/cache ownership is tested separately."""
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
PROBE = r'''
#include <assert.h>
#include <string.h>
#include "warehouse_browser_ui.h"
#include "warehouse_browser.h"
static union { u32 align; u8 bytes[0x644]; } manager;
void *WarehouseBrowserUiHostManager = manager.bytes;
volatile u16 WarehouseBrowserUiHostInput[3];
volatile u16 WarehouseBrowserUiHostHudMap[1024];
static unsigned owner, active, mask, counts[8], selects, mutations, allow_mutation, prints, rows;
static u32 ui;
static u16 caption[32], name[8] = {0xB1,0xDC,0xD5,0xE8,0xFFFD,0,0,0};
static u32 *field(unsigned off) { return (u32 *)(manager.bytes + off); }
u32 WarehouseBrowserReady(void *m) { return m == manager.bytes; }
u32 WarehouseBrowserOwner(void) { return owner; }
u32 WarehouseBrowserCurrentSlot(void) { return active; }
u32 WarehouseBrowserPages(u32 slot) { return slot < 8 && (mask & (1u<<slot)) ? counts[slot] : 0; }
u32 WarehouseBrowserCreatedMask(void) { return mask; }
u32 WarehouseBrowserSelect(void *m, u32 slot) {
    assert(m == manager.bytes && slot < 8); ++selects;
    if (!(mask & (1u<<slot))) return 0;
    owner = slot; *field(0x48) = counts[slot]; return 1;
}
u32 WarehouseBrowserPrepareMutation(void *m) { assert(m == manager.bytes); ++mutations; return allow_mutation; }
const u16 *WarehouseBrowserName(void) { return name; }
u16 *WarehouseBrowserCaption(void) { return caption; }
u32 *WarehouseBrowserUiState(void) { return &ui; }
void WarehouseBrowserUiNativeRows(u32 first, u32 count) { assert(first == 18 && count == 2); ++rows; }
void WarehouseBrowserUiNativePrint(const u16 *p, u32 x, u32 y) {
    assert(p == caption && x == 1 && y == 18); ++prints;
}
static void reset(void) {
    memset(&manager,0,sizeof(manager)); memset((void *)WarehouseBrowserUiHostInput,0,sizeof(WarehouseBrowserUiHostInput));
    memset(counts,0,sizeof(counts));
    *field(0)=4; *field(0x18)=13; *field(0x1C)=22; *field(0x48)=2;
    owner=active=0; mask=5; counts[0]=2; counts[2]=3;
    selects=mutations=prints=rows=ui=0; allow_mutation=1;
}
int main(void) {
    unsigned i;
    reset(); WarehouseBrowserUiHostInput[0]=0x100;
    WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==0 && *field(0x44)==1 && selects==0 && !WarehouseBrowserUiHostInput[0]);
    WarehouseBrowserUiHostInput[0]=0x100; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==2 && *field(0x44)==0 && selects==2 && *field(0x48)==3);
    WarehouseBrowserUiHostInput[0]=0x200; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==0 && *field(0x44)==1);
    /* A bank-held source keeps its owning cache and wraps its own pages. */
    reset(); *field(0x44)=1; *field(0x1C)=13; *(u16 *)(manager.bytes+0xF4)=6;
    WarehouseBrowserUiHostInput[0]=0x100; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==0 && !*field(0x44) && selects==0);
    /* Bag-held records can change target owner without changing bag ownership. */
    reset(); *field(0x44)=1; *field(0x1C)=0; *(u16 *)(manager.bytes+0xF4)=6;
    WarehouseBrowserUiHostInput[0]=0x100; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==2 && *field(0x1C)==0 && *(u16 *)(manager.bytes+0xF4)==6);
    reset(); *field(0x44)=1; *field(0x1C)=0; *(u16 *)(manager.bytes+0xF4)=6;
    WarehouseBrowserUiHostInput[0]=0x101; WarehouseBrowserUiHostInput[1]=0x10;
    WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(owner==2 && !WarehouseBrowserUiHostInput[0] && !WarehouseBrowserUiHostInput[1]);
    /* Foreign mutation reserves cache before native A, including empty-hand
       pickup. Allocation refusal consumes only A; B remains available. */
    reset(); owner=2; *field(0x48)=3; allow_mutation=0;
    WarehouseBrowserUiHostInput[0]=3; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(mutations==1 && WarehouseBrowserUiHostInput[0]==2);
    /* No native foreign page purchase can write active-character progress. */
    reset(); owner=2; *field(0x48)=3; *field(0x18)=14; *field(4)=3;
    WarehouseBrowserUiHostInput[0]=1; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(!WarehouseBrowserUiHostInput[0] && *field(0x18)==14);
    *field(0x18)=15; WarehouseBrowserUiHostInput[0]=1; WarehouseBrowserUiBeforeInput(manager.bytes);
    assert(*field(0x18)==14 && *field(4)==2 && !WarehouseBrowserUiHostInput[0]);
    /* Detail/split overlays never change pages or draw an owner caption. */
    reset(); *field(0x18)=20; WarehouseBrowserUiHostInput[0]=0x300;
    WarehouseBrowserUiBeforeInput(manager.bytes); assert(!selects && !*field(0x44));
    ui=60; WarehouseBrowserUiDrawPost(manager.bytes); assert(!prints);
    /* Caption is persistent native data, bounded to 14 glyphs, and touches
       only the two native footer map rows. */
    reset(); ui=60;
    for(i=0;i<1024;++i) WarehouseBrowserUiHostHudMap[i]=0x1234;
    WarehouseBrowserUiDrawPost(manager.bytes);
    assert(prints==1 && rows==1 && caption[0]==0xF0 && caption[1]==0xFF);
    assert(caption[2]==0xB1 && caption[6]==0xFF && caption[7]==0xF0 && caption[8]==0xA2 && caption[9]==0xF1 && caption[10]==0xFFFD);
    for(i=0;i<1024;++i) assert(WarehouseBrowserUiHostHudMap[i] == (i>=576 && i<640 ? 0 : 0x1234));
    WarehouseBrowserUiHostInput[1]=0x10; WarehouseBrowserUiBeforeInput(manager.bytes);
    WarehouseBrowserUiDrawPost(manager.bytes); assert(prints==1);
    /* Native nonempty-cell description resumes after the toast expires. */
    reset(); *(u16 *)(manager.bytes+0x104)=6; ui=0x100;
    WarehouseBrowserUiDrawPost(manager.bytes); assert(!prints && *(u16 *)(manager.bytes+0x6A)==100);
    reset(); *field(0)=3; WarehouseBrowserUiHostInput[0]=0x100;
    WarehouseBrowserUiBeforeInput(manager.bytes); assert(WarehouseBrowserUiHostInput[0]==0x100 && !selects);
    return 0;
}
'''
class WarehouseBrowserUiCTest(unittest.TestCase):
    def test_actual_c_ui_policy(self):
        compiler = shutil.which("clang") or shutil.which("cc")
        self.assertIsNotNone(compiler)
        with tempfile.TemporaryDirectory(prefix="ss2-bank-ui-") as directory:
            source=Path(directory)/"probe.c"; binary=Path(directory)/"probe"
            source.write_text(PROBE)
            subprocess.run([compiler,"-std=c11","-Wall","-Wextra","-Werror",
                "-DWAREHOUSE_BROWSER_UI_HOST_TEST","-I",str(ROOT/"engine/include"),
                str(ROOT/"engine/warehouse_browser_ui.c"),str(source),"-o",str(binary)],
                check=True,capture_output=True,text=True)
            subprocess.run([str(binary)],check=True,capture_output=True,text=True)
if __name__=="__main__": unittest.main()
