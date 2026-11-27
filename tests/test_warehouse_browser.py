"""Independent old-format Flash tests for lazy personal-warehouse browsing."""
import ctypes as C
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]

def item(kind,ident): return struct.pack('<HH12x',kind,ident)
def checksum(payload): return bytes([(~sum(payload))&255])

@unittest.skipUnless(shutil.which('clang'),'host clang required')
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='ss2-browser-')
        so=Path(cls.temp.name)/'browser.so'
        subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',
            '-DWAREHOUSE_BROWSER_HOST_TEST','-I',str(ROOT/'engine/include'),
            str(ROOT/'engine/warehouse_browser.c'),str(ROOT/'tests/warehouse_browser_host.c'),'-o',str(so)],check=True,capture_output=True)
        cls.lib=C.CDLL(str(so))
        for n in ('Flash','Character','Associated','Ground'):
            getattr(cls.lib,'Fixture'+n).restype=C.POINTER(C.c_ubyte)
        cls.lib.WarehouseBrowserName.restype=C.POINTER(C.c_uint16)
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def put(self,p,off,data): C.memmove(C.addressof(p.contents)+off,bytes(data),len(data))
    def get(self,p,off,size): return C.string_at(C.addressof(p.contents)+off,size)
    def setUp(self):
        self.lib.FixtureReset(); self.flash=self.lib.FixtureFlash(); self.char=self.lib.FixtureCharacter()
        self.manager=(C.c_ubyte*0x624)(); self.m=C.cast(self.manager,C.POINTER(C.c_ubyte))
        self.put(self.m,0,struct.pack('<I',4)); self.put(self.m,0x1C,struct.pack('<I',22))
        self.native_pair(0,item(2,11),1,0x11)
        self.native_pair(1,item(7,22),2,0x77)
        self.assertEqual(self.lib.WarehouseBrowserLoad(0),1)
    def tearDown(self):
        self.lib.WarehouseBrowserReset()
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
    def native_pair(self,n,items,pages,personal):
        a=bytearray((i*7+personal)&255 for i in range(0x1000))
        a[0:16]=struct.pack('<8H',0x41+n,*([0xFFFD]*7))
        struct.pack_into('<H',a,0x14,n); struct.pack_into('<H',a,0x72,pages)
        a[0x2E8:0x798]=items+bytes(0x4B0-len(items)); a[0xCAC:0xCAD]=checksum(a[:0xCAC])
        b=bytearray((i*3+personal)&255 for i in range(0x1000)); b[0x51C:0x51D]=checksum(b[:0x51C])
        self.put(self.flash,n*0x1000,a); self.put(self.flash,(n+8)*0x1000,b)
    def open(self): self.assertEqual(self.lib.WarehouseBrowserOpen(self.m),1)
    def select(self,n): return self.lib.WarehouseBrowserSelect(self.m,n)
    def stock(self): return self.get(self.m,0x104,0x4B0)
    def test_lazy_reads_and_no_dirty_allocation_for_browsing(self):
        self.open(); before=self.lib.FixtureReads()
        for _ in range(60): self.assertEqual(self.lib.WarehouseBrowserReady(self.m),1)
        self.assertEqual(self.lib.FixtureReads(),before)
        self.assertEqual(self.select(1),1)
        self.assertEqual(self.stock()[:16],item(7,22))
        self.assertEqual(self.lib.FixtureReads(),before+2)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertEqual(self.select(2),0); reads=self.lib.FixtureReads()
        self.assertEqual(self.select(2),0); self.assertEqual(self.lib.FixtureReads(),reads)
        self.assertEqual(self.lib.WarehouseBrowserOwner(),1)
    def test_native_format_writeback_preserves_all_unrelated_bytes_and_sectors(self):
        original=self.get(self.flash,0,0x10000)
        self.open(); self.assertEqual(self.select(1),1)
        self.assertEqual(self.lib.WarehouseBrowserPrepareMutation(self.m),1)
        self.put(self.m,0x104,item(6,93))
        # Simulate native withdrawal into the active bag, independent of stock.
        self.put(self.char,0x100,item(7,22))
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.get(self.char,0x2E8,16),item(2,11))
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        output=self.get(self.flash,0,0x10000)
        self.assertEqual(self.lib.FixtureWriteMask(),(1<<0)|(1<<8)|(1<<1))
        self.assertEqual(output[0x9000:0xA000],original[0x9000:0xA000])
        foreign=output[0x1000:0x2000]; old=original[0x1000:0x2000]
        self.assertEqual(foreign[0x2E8:0x2F8],item(6,93))
        allowed=set(range(0x2E8,0x798))|{0x72,0x73,0xCAC}
        self.assertTrue(all(a==b for i,(a,b) in enumerate(zip(foreign,old)) if i not in allowed))
        for n in range(16):
            if n not in (0,1,8): self.assertEqual(output[n*4096:(n+1)*4096],original[n*4096:(n+1)*4096])
        self.assertEqual(foreign[0xCAC:0xCAD],checksum(foreign[:0xCAC]))
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertLessEqual(self.lib.FixturePeakBytes(),8192+1200)
        self.assertEqual(self.lib.WarehouseBrowserLoad(1),1)
        self.assertEqual(self.get(self.char,0x2E8,16),item(6,93))
    def test_reopen_retains_dirty_but_own_ram_remains_authoritative(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,91)); self.lib.WarehouseBrowserClose(self.m)
        self.put(self.char,0x2E8,item(2,17))
        self.open(); self.assertEqual(self.stock()[:16],item(2,17))
        self.select(1); self.assertEqual(self.stock()[:16],item(2,91))
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.get(self.char,0x2E8,16),item(2,17))
    def test_stale_foreign_owner_rejected_before_any_physical_write(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,41)); self.lib.WarehouseBrowserClose(self.m)
        self.native_pair(1,item(2,77),2,0x55)
        before=self.get(self.flash,0,0x10000)
        self.assertNotEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureWrites(),0)
        self.assertEqual(self.get(self.flash,0,0x10000),before)
        self.assertEqual(self.lib.FixtureLiveAllocations(),1)
    def test_allocation_failure_blocks_action_and_held_item_blocks_switch(self):
        self.open(); self.select(1); before=self.stock()
        self.lib.FixtureFailAllocations(1)
        self.assertEqual(self.lib.WarehouseBrowserPrepareMutation(self.m),0)
        self.assertEqual(self.stock(),before); self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.put(self.m,0xF4,item(2,1)); self.assertEqual(self.select(0),0)
        self.put(self.m,0xF4,bytes(16)); self.put(self.m,0x1C,struct.pack('<I',13))
        self.assertEqual(self.select(0),0)
        self.put(self.m,0xF4,item(2,1)); self.put(self.m,0x1C,struct.pack('<I',0))
        self.assertEqual(self.select(0),1)
        self.assertEqual(self.get(self.m,0xF4,16),item(2,1))
    def test_load_and_reset_free_unsaved_dirty_cache(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,91)); self.lib.WarehouseBrowserClose(self.m)
        before=self.get(self.flash,0,0x10000)
        self.assertEqual(self.lib.WarehouseBrowserLoad(0),1)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertEqual(before,self.get(self.flash,0,0x10000))
        self.open(); self.select(1); self.assertEqual(self.stock()[:16],item(7,22))
    def test_paired_checksums_disable_ghost_owner_and_unsaved_active_allowed(self):
        self.flash[0x9000+0x51C]^=1
        self.open(); self.assertEqual(self.select(1),0)
        self.assertEqual(self.lib.WarehouseBrowserCreatedMask(),1)
        self.lib.WarehouseBrowserClose(self.m)
        self.lib.WarehouseBrowserReset()
        self.put(self.char,0x14,struct.pack('<H',7))
        self.open(); self.assertEqual(self.lib.WarehouseBrowserCurrentSlot(),7)
        self.assertEqual(self.lib.WarehouseBrowserCreatedMask(),1<<7)
    def test_save_failure_keeps_pending_and_full_verify_address_checked(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,91)); self.lib.WarehouseBrowserClose(self.m)
        self.lib.FixtureFailVerify(0x0E000000)
        self.assertNotEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureWrites(),1)
        self.assertEqual(self.lib.FixtureLiveAllocations(),1)
        self.lib.FixtureFailVerify(0)
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

if __name__=='__main__': unittest.main()
