/* Host-only native Flash/heap boundary for service-level transaction tests. */
#include <stdlib.h>
#include <string.h>
#include "warehouse_browser.h"
static u8 flash[0x10000], character_bytes[0xEAC], associated_bytes[0x51C], ground_bytes[0x200];
u8 *WarehouseBrowserHostCharacter = character_bytes;
u8 *WarehouseBrowserHostAssociated = associated_bytes;
u8 *WarehouseBrowserHostGroundItems = ground_bytes;
static u32 reads, peak_bytes, current_bytes;
static u32 writes, write_mask, fail_allocations, live_allocations, yields, fail_program, fail_verify;
void FixtureReset(void) { memset(flash,255,sizeof flash); memset(character_bytes,0,sizeof character_bytes); memset(associated_bytes,0,sizeof associated_bytes); memset(ground_bytes,0,sizeof ground_bytes); reads=peak_bytes=current_bytes=0; writes=write_mask=fail_allocations=live_allocations=yields=fail_program=fail_verify=0; }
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
void *WarehouseBrowserNativeAllocate(u32 bytes) { if(fail_allocations) { --fail_allocations; return NULL; } u32 *p=malloc(bytes+sizeof(u32)); if(p) { *p=bytes; ++live_allocations; current_bytes+=bytes; if(current_bytes>peak_bytes) peak_bytes=current_bytes; return p+1; } return NULL; }
void WarehouseBrowserNativeFree(void *memory) { if(memory) { --live_allocations; current_bytes-=((u32 *)memory)[-1]; free((u32 *)memory-1); } }
void WarehouseBrowserNativeYield(void) { ++yields; }
void WarehouseBrowserNativeRead(u32 sector,u32 offset,void *out,u32 bytes) { if(sector>=16 || offset+bytes>0x1000) abort(); ++reads; memcpy(out,flash+sector*0x1000+offset,bytes); }
u32 WarehouseBrowserNativeProgram(u32 sector,const void *image) { if(sector>=16) abort(); if(fail_program) return 1; memcpy(flash+sector*0x1000,image,0x1000); ++writes; write_mask |= 1u<<sector; return 0; }
u32 WarehouseBrowserNativeVerify(u32 sector,const void *image) { return fail_verify ? fail_verify : memcmp(flash+sector*0x1000,image,0x1000)!=0; }
