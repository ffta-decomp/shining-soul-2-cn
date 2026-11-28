/* Host-only native Flash/heap boundary for service-level transaction tests. */
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include "warehouse_browser.h"
static u8 flash[0x10000], character_bytes[0xEAC], associated_bytes[0x51C], ground_bytes[0x200];
u8 *WarehouseBrowserHostCharacter = character_bytes;
u8 *WarehouseBrowserHostAssociated = associated_bytes;
u8 *WarehouseBrowserHostGroundItems = ground_bytes;
static u32 reads, peak_bytes, current_bytes;
static void *allocations[64];
static u32 allocation_sizes[64], allocation_calls, fail_on_call;
static const u8 *queued_sources[16];
static u32 queued_sizes[16], queued_count, drain_on_yield;
static u8 consumed[512];
static u32 consumed_bytes;
static u32 writes, write_mask, fail_allocations, live_allocations, yields, fail_program, fail_verify;
void FixtureReset(void) { memset(flash,255,sizeof flash); memset(character_bytes,0,sizeof character_bytes); memset(associated_bytes,0,sizeof associated_bytes); memset(ground_bytes,0,sizeof ground_bytes); memset(allocations,0,sizeof allocations); memset(allocation_sizes,0,sizeof allocation_sizes); allocation_calls=fail_on_call=queued_count=drain_on_yield=consumed_bytes=0; reads=peak_bytes=current_bytes=0; writes=write_mask=fail_allocations=live_allocations=yields=fail_program=fail_verify=0; }
u8 *FixtureFlash(void) { return flash; }
u8 *FixtureCharacter(void) { return character_bytes; }
u8 *FixtureAssociated(void) { return associated_bytes; }
u8 *FixtureGround(void) { return ground_bytes; }
u32 FixtureReads(void) { return reads; }
u32 FixturePeakBytes(void) { return peak_bytes; }
u32 FixtureWrites(void) { return writes; }
u32 FixtureWriteMask(void) { return write_mask; }
u32 FixtureLiveAllocations(void) { return live_allocations; }
u32 FixtureYields(void) { return yields; }
void FixtureFailAllocations(u32 count) { fail_allocations=count; }
void FixtureFailVerify(u32 value) { fail_verify=value; }
void FixtureFailProgram(u32 enabled) { fail_program=enabled; }
void FixtureFailAllocationOnCall(u32 n) { fail_on_call=n; }
u32 FixtureAllocationCalls(void) { return allocation_calls; }
u32 FixtureCurrentBytes(void) { return current_bytes; }
void FixtureQueueSource(const void *source,u32 bytes) { if(queued_count>=16) abort(); queued_sources[queued_count]=source; queued_sizes[queued_count++]=bytes; }
void FixtureDrainQueue(void) {
    consumed_bytes=0;
    for(u32 i=0;i<queued_count;++i) {
        if(consumed_bytes+queued_sizes[i]>sizeof consumed) abort();
        memcpy(consumed+consumed_bytes,queued_sources[i],queued_sizes[i]); consumed_bytes+=queued_sizes[i];
    }
    queued_count=0;
}
void FixtureDrainOnYield(u32 yes) { drain_on_yield=yes; }
u32 FixtureConsumedBytes(void) { return consumed_bytes; }
u8 *FixtureConsumed(void) { return consumed; }
u32 WarehouseBrowserHostAllocationValid(const void *p,u32 bytes) {
    for(u32 i=0;i<64;++i) if(allocations[i]==p && allocation_sizes[i]>=bytes) return 1;
    return 0;
}
u32 WarehouseBrowserHostSourcePending(const void *p,u32 bytes) {
    uintptr_t base=(uintptr_t)p;
    for(u32 i=0;i<queued_count;++i) {
        uintptr_t q=(uintptr_t)queued_sources[i]; u32 n=queued_sizes[i];
        if(q<=base ? base-q<n : q-base<bytes) return 1;
    }
    return 0;
}
void *WarehouseBrowserNativeAllocate(u32 bytes) {
    ++allocation_calls;
    if(fail_on_call && allocation_calls==fail_on_call) return NULL;
    if(fail_allocations) { --fail_allocations; return NULL; }
    void *p=malloc(bytes);
    if(p) {
        u32 i; for(i=0;i<64;++i) if(!allocations[i]) break;
        if(i==64) abort(); allocations[i]=p; allocation_sizes[i]=bytes;
        ++live_allocations; current_bytes+=bytes; if(current_bytes>peak_bytes) peak_bytes=current_bytes;
    }
    return p;
}
void WarehouseBrowserNativeFree(void *p) {
    if(!p) return;
    u32 i; for(i=0;i<64;++i) if(allocations[i]==p) break;
    if(i==64 || WarehouseBrowserHostSourcePending(p,allocation_sizes[i])) abort();
    --live_allocations; current_bytes-=allocation_sizes[i]; allocations[i]=NULL; allocation_sizes[i]=0; free(p);
}
void WarehouseBrowserNativeYield(void) {
    ++yields;
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
    /* A collector tick during Reset must not reclaim its pinned local ctx. */
    WarehouseBrowserCollectIdle();
#endif
    if(drain_on_yield) FixtureDrainQueue();
}
void WarehouseBrowserNativeRead(u32 sector,u32 offset,void *out,u32 bytes) { if(sector>=16 || offset+bytes>0x1000) abort(); ++reads; memcpy(out,flash+sector*0x1000+offset,bytes); }
u32 WarehouseBrowserNativeProgram(u32 sector,const void *image) { if(sector>=16) abort(); if(fail_program) return 1; memcpy(flash+sector*0x1000,image,0x1000); ++writes; write_mask |= 1u<<sector; return 0; }
u32 WarehouseBrowserNativeVerify(u32 sector,const void *image) { return fail_verify ? fail_verify : memcmp(flash+sector*0x1000,image,0x1000)!=0; }

/* Independent three-slot native palette registry mock. No heap allocation. */
static u32 object_key[3],object_selector[3],object_refs[3],object_acquires,object_releases;
static u32 palette_key[3], palette_selector[3], palette_refs[3], palette_acquires, palette_releases;
void FixturePaletteReset(void) { memset(object_key,0,sizeof object_key); memset(object_selector,0,sizeof object_selector); memset(object_refs,0,sizeof object_refs); object_acquires=object_releases=0; memset(palette_key,0,sizeof palette_key); memset(palette_selector,0,sizeof palette_selector); memset(palette_refs,0,sizeof palette_refs); palette_acquires=palette_releases=0; }
void FixturePaletteSeed(u32 handle,u32 key,u32 selector,u32 refs) { if(handle<4 || handle>6) abort(); palette_key[handle-4]=key; palette_selector[handle-4]=selector; palette_refs[handle-4]=refs; }
u32 FixturePaletteRefs(u32 handle) { return palette_refs[handle-4]; }
u32 FixturePaletteAcquires(void) { return palette_acquires; }
u32 FixturePaletteReleases(void) { return palette_releases; }
u16 WarehouseBrowserNativePaletteAcquire(u32 key,u16 selector) {
    u32 n; ++palette_acquires;
    for(n=0;n<3;++n) if(palette_refs[n] && palette_key[n]==key && palette_selector[n]==selector) { ++palette_refs[n]; return (u16)(n+4); }
    for(n=0;n<3;++n) if(!palette_refs[n]) { palette_key[n]=key; palette_selector[n]=selector; palette_refs[n]=1; return (u16)(n+4); }
    return 0xFFFF;
}
void WarehouseBrowserNativePaletteRelease(u16 handle) { if(handle<4 || handle>6) abort(); ++palette_releases; if(palette_refs[handle-4]) --palette_refs[handle-4]; }

u32 WarehouseBrowserHostPaletteMatches(u16 handle,u32 key,u16 selector,u32 objects) { if(handle<4 || handle>6) return 0; u32 n=handle-4; return objects ? object_refs[n] && object_key[n]==key && object_selector[n]==selector : palette_refs[n] && palette_key[n]==key && palette_selector[n]==selector; }
void FixtureObjectPaletteSeed(u32 handle,u32 key,u32 selector,u32 refs) { if(handle<4 || handle>6) abort(); object_key[handle-4]=key; object_selector[handle-4]=selector; object_refs[handle-4]=refs; }
u32 FixtureObjectPaletteRefs(u32 handle) { return object_refs[handle-4]; }
u32 FixtureObjectPaletteReleases(void) { return object_releases; }
u16 WarehouseBrowserNativeObjectPaletteAcquire(u32 key,u16 selector) {
    int n; ++object_acquires;
    for(n=2;n>=0;--n) if(object_refs[n] && object_key[n]==key && object_selector[n]==selector) { ++object_refs[n]; return (u16)(n+4); }
    for(n=2;n>=0;--n) if(!object_refs[n]) { object_key[n]=key; object_selector[n]=selector; object_refs[n]=1; return (u16)(n+4); }
    return 0xFFFF;
}
void WarehouseBrowserNativeObjectPaletteRelease(u16 handle) { if(handle<4 || handle>6) abort(); ++object_releases; if(object_refs[handle-4]) --object_refs[handle-4]; }
