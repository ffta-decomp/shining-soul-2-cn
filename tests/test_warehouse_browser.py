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
    LAZY=False
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(prefix='ss2-browser-')
        so=Path(cls.temp.name)/'browser.so'
        subprocess.run(['clang','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',
            '-DWAREHOUSE_BROWSER_HOST_TEST',*(['-DWAREHOUSE_BROWSER_LAZY_CONTEXT'] if cls.LAZY else []),'-I',str(ROOT/'engine/include'),
            str(ROOT/'engine/warehouse_browser.c'),str(ROOT/'tests/warehouse_browser_host.c'),'-o',str(so)],check=True,capture_output=True)
        cls.lib=C.CDLL(str(so))
        for n in ('Flash','Character','Associated','Ground'):
            getattr(cls.lib,'Fixture'+n).restype=C.POINTER(C.c_ubyte)
        cls.lib.WarehouseBrowserName.restype=C.POINTER(C.c_uint16)
        cls.lib.WarehouseBrowserAvatarTiles.restype=C.POINTER(C.c_ubyte)
        cls.lib.WarehouseBrowserAvatarPalette.restype=C.POINTER(C.c_uint16)
        cls.lib.FixtureConsumed.restype=C.POINTER(C.c_ubyte)
        cls.lib.FixtureQueueSource.argtypes=[C.c_void_p,C.c_uint32]
    @classmethod
    def tearDownClass(cls): cls.temp.cleanup()
    def put(self,p,off,data): C.memmove(C.addressof(p.contents)+off,bytes(data),len(data))
    def get(self,p,off,size): return C.string_at(C.addressof(p.contents)+off,size)
    def setUp(self):
        self.lib.FixtureReset(); self.lib.FixturePaletteReset(); self.flash=self.lib.FixtureFlash(); self.char=self.lib.FixtureCharacter()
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
        struct.pack_into('<HH',a,0x10,n+2,n+3)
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
        self.assertEqual(self.lib.FixtureLiveAllocations(),int(self.LAZY))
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
        self.assertEqual(self.lib.FixtureLiveAllocations(),1+int(self.LAZY))
    def test_allocation_failure_blocks_action_and_held_item_blocks_switch(self):
        self.open(); self.select(1); before=self.stock()
        self.lib.FixtureFailAllocations(1)
        self.assertEqual(self.lib.WarehouseBrowserPrepareMutation(self.m),0)
        self.assertEqual(self.stock(),before); self.assertEqual(self.lib.FixtureLiveAllocations(),int(self.LAZY))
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
    def test_avatar_metadata_is_cached_and_palette_lease_has_owned_lifetime(self):
        self.open()
        self.assertEqual(self.lib.WarehouseBrowserClass(),2)
        self.assertEqual(self.lib.WarehouseBrowserAppearance(),3)
        self.select(1)
        self.assertEqual(self.lib.WarehouseBrowserClass(),3)
        self.assertEqual(self.lib.WarehouseBrowserAppearance(),4)
        reads=self.lib.FixtureReads()
        for _ in range(60):
            self.lib.WarehouseBrowserClass(); self.lib.WarehouseBrowserAppearance()
        self.assertEqual(self.lib.FixtureReads(),reads)
        self.lib.FixturePaletteSeed(4,17,0,1)
        self.lib.FixturePaletteSeed(5,29,1,2)
        self.lib.FixtureObjectPaletteSeed(4,88,0,1)
        self.lib.FixtureObjectPaletteSeed(5,89,0,1)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,2),6)
        for _ in range(60):
            self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,2),6)
        self.assertEqual(self.lib.FixturePaletteAcquires(),1)
        self.assertEqual(self.lib.FixturePaletteRefs(6),1)
        self.assertEqual(self.lib.FixtureReads(),reads)
        self.select(0)
        self.assertEqual(self.lib.FixturePaletteReleases(),1)
        self.assertEqual(self.lib.FixturePaletteRefs(6),0)
        self.assertEqual(self.lib.FixtureObjectPaletteRefs(6),0)
        self.assertEqual(self.lib.FixturePaletteRefs(4),1)
        self.assertEqual(self.lib.FixturePaletteRefs(5),2)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),6)
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.lib.FixturePaletteRefs(6),0)

    def test_avatar_palette_exhaustion_reset_and_successful_load_release(self):
        self.open()
        for handle in range(4,7): self.lib.FixturePaletteSeed(handle,handle,0,1)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),0xFFFF)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x02012340,0),0xFFFF)
        self.assertEqual(self.lib.FixturePaletteReleases(),0)
        self.lib.FixturePaletteReset()
        self.lib.FixtureObjectPaletteSeed(5,100,2,2)
        self.lib.FixtureObjectPaletteSeed(6,100,0,4)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),4)
        self.assertEqual(self.lib.WarehouseBrowserLoad(0),1)
        self.assertEqual(self.lib.FixturePaletteRefs(4),0)
        self.open()
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),4)
        self.lib.WarehouseBrowserReset()
        self.assertEqual(self.lib.FixturePaletteRefs(4),0)
        self.assertEqual(self.lib.FixturePaletteReleases(),2)

    def test_avatar_release_never_decrements_reassigned_native_slot(self):
        self.open()
        self.lib.FixtureObjectPaletteSeed(5,100,2,2)
        self.lib.FixtureObjectPaletteSeed(6,100,0,4)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),4)
        # A native scene reset can clear/reassign a slot; our stale local
        # handle must neither claim nor release its replacement owner.
        self.lib.FixturePaletteSeed(4,77,2,3)
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.lib.FixturePaletteRefs(4),3)
        self.assertEqual(self.lib.FixturePaletteReleases(),0)
        self.assertEqual(self.lib.FixtureObjectPaletteRefs(4),0)
        self.assertEqual(self.lib.FixtureObjectPaletteRefs(5),2)
        self.assertEqual(self.lib.FixtureObjectPaletteRefs(6),4)

    def test_dual_palette_mismatched_or_exhausted_leases_unwind_both(self):
        self.open()
        # Both registries empty: object prefers6, enemy prefers4, so reject
        # conservatively and return both references rather than claiming either.
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),0xFFFF)
        self.assertEqual(self.lib.FixturePaletteRefs(4),0)
        self.assertEqual(self.lib.FixtureObjectPaletteRefs(6),0)
        for h in range(4,7): self.lib.FixtureObjectPaletteSeed(h,100+h,0,2)
        self.assertEqual(self.lib.WarehouseBrowserAvatarAcquire(0x08012340,0),0xFFFF)
        self.assertEqual(self.lib.FixturePaletteRefs(4),0)
        self.assertTrue(all(self.lib.FixtureObjectPaletteRefs(h)==2 for h in range(4,7)))

    def test_save_failure_keeps_pending_and_full_verify_address_checked(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,91)); self.lib.WarehouseBrowserClose(self.m)
        self.lib.FixtureFailVerify(0x0E000000)
        self.assertNotEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureWrites(),1)
        self.assertEqual(self.lib.FixtureLiveAllocations(),1+int(self.LAZY))
        self.lib.FixtureFailVerify(0)
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

class LazyBrowserTests(BrowserTests):
    LAZY=True

    def test_all_seven_foreign_caches_are_bounded_and_freed_after_save(self):
        for slot in range(2,8):
            self.native_pair(slot,item(2,slot),1,slot)
        self.open()
        for slot in range(1,8):
            self.assertEqual(self.select(slot),1)
            self.assertEqual(self.lib.WarehouseBrowserPrepareMutation(self.m),1)
            self.put(self.m,0x104,item(6,80+slot))
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.lib.FixtureLiveAllocations(),8)
        self.assertLessEqual(self.lib.FixturePeakBytes(),512+7*1200+4096)
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertLessEqual(self.lib.FixturePeakBytes(),512+7*1200+4096)
        for slot in range(1,8):
            self.assertEqual(self.get(self.flash,slot*4096+0x2E8,16),item(6,80+slot))

    def test_unopened_save_has_no_browser_allocation(self):
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        before=self.lib.FixtureAllocationCalls()
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureAllocationCalls()-before,1)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

    def test_open_failure_is_native_own_bank_safe_and_single_sector_select(self):
        before=self.get(self.m,0,0x624)
        self.lib.FixtureFailAllocations(1)
        self.assertEqual(self.lib.WarehouseBrowserOpen(self.m),0)
        self.assertEqual(self.get(self.m,0,0x624),before)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.open(); calls=self.lib.FixtureAllocationCalls()
        self.assertEqual(self.select(1),1)
        self.assertEqual(self.lib.FixtureAllocationCalls()-calls,1)
        self.assertLess(self.lib.FixturePeakBytes(),8192)
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.lib.FixtureLiveAllocations(),1)
        self.lib.WarehouseBrowserCollectIdle()
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertEqual(self.lib.WarehouseBrowserOwner(),8)

    def test_load_busy_both_allocations_release_scratch_and_preserve_live(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,71)); self.lib.WarehouseBrowserClose(self.m)
        for stage in (1,2):
            before=self.get(self.char,0,0xCAC)
            associated=self.get(self.lib.FixtureAssociated(),0,0x51C)
            count=self.lib.FixtureAllocationCalls()
            self.lib.FixtureFailAllocationOnCall(count+stage)
            self.assertEqual(self.lib.WarehouseBrowserLoad(0),2)
            self.assertEqual(self.get(self.char,0,0xCAC),before)
            self.assertEqual(self.get(self.lib.FixtureAssociated(),0,0x51C),associated)
            self.assertEqual(self.lib.FixtureLiveAllocations(),2)
            self.assertEqual(self.lib.FixtureYields(),0)
        self.lib.FixtureFailAllocationOnCall(0)
        self.assertEqual(self.lib.WarehouseBrowserLoad(0),1)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

    def test_bad_load_checksums_preserve_live_and_pending_dirty(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,71)); self.lib.WarehouseBrowserClose(self.m)
        before=self.get(self.char,0,0xCAC)
        for offset in (0xCAC,0x8000+0x51C):
            self.flash[offset]^=1
            self.assertEqual(self.lib.WarehouseBrowserLoad(0),0)
            self.assertEqual(self.get(self.char,0,0xCAC),before)
            self.assertEqual(self.lib.FixtureLiveAllocations(),2)
            self.flash[offset]^=1

    def test_clean_collector_waits_for_tiles_and_palette_queued_sources(self):
        self.open(); tiles=self.lib.WarehouseBrowserAvatarTiles(); palette=self.lib.WarehouseBrowserAvatarPalette()
        self.put(tiles,0,bytes([0x5A])*128)
        self.lib.FixtureQueueSource(tiles,96); self.lib.FixtureQueueSource(palette,32)
        self.lib.WarehouseBrowserClose(self.m)
        self.lib.WarehouseBrowserCollectIdle()
        self.assertEqual(self.lib.FixtureLiveAllocations(),1)
        self.assertEqual(self.get(tiles,0,96),bytes([0x5A])*96)
        self.lib.FixtureDrainQueue()
        self.assertEqual(self.lib.FixtureConsumedBytes(),128)
        self.assertEqual(self.get(self.lib.FixtureConsumed(),0,96),bytes([0x5A])*96)
        self.lib.WarehouseBrowserCollectIdle()
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

    def test_reset_pins_closed_context_until_queue_drains_without_double_free(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        tiles=self.lib.WarehouseBrowserAvatarTiles(); self.put(tiles,0,bytes([0xC7])*128)
        self.lib.FixtureQueueSource(tiles,128); self.lib.FixtureDrainOnYield(1)
        self.lib.WarehouseBrowserReset()
        self.assertEqual(self.lib.FixtureYields(),1)
        self.assertEqual(self.lib.FixtureConsumedBytes(),128)
        self.assertEqual(self.get(self.lib.FixtureConsumed(),0,128),bytes([0xC7])*128)
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)
        self.assertEqual(self.lib.WarehouseBrowserOwner(),8)
        self.lib.WarehouseBrowserReset()

    def test_save_success_defers_browser_collection_until_source_consumed(self):
        self.open(); self.select(1); self.lib.WarehouseBrowserPrepareMutation(self.m)
        self.put(self.m,0x104,item(2,90))
        tiles=self.lib.WarehouseBrowserAvatarTiles(); self.lib.FixtureQueueSource(tiles,96)
        self.lib.WarehouseBrowserClose(self.m)
        self.assertEqual(self.lib.WarehouseBrowserSave(),0)
        self.assertEqual(self.lib.FixtureLiveAllocations(),1)
        self.lib.FixtureDrainQueue(); self.lib.WarehouseBrowserCollectIdle()
        self.assertEqual(self.lib.FixtureLiveAllocations(),0)

if __name__=='__main__': unittest.main()
