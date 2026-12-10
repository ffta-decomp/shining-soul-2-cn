#ifndef WAREHOUSE_BROWSER_H
#define WAREHOUSE_BROWSER_H
#include "patch_types.h"
u16 *WarehouseBrowserCaption(void);
u32 *WarehouseBrowserUiState(void);
u8 *WarehouseBrowserPageKeys(void);
u32 WarehouseBrowserClass(void);
u32 WarehouseBrowserAppearance(void);
u8 *WarehouseBrowserAvatarTiles(void);
u16 *WarehouseBrowserAvatarPalette(void);
u32 WarehouseBrowserAvatarAcquire(u32 palette_rom_key,u16 selector);
void WarehouseBrowserAvatarRelease(void);
u16 WarehouseBrowserNativeObjectPaletteAcquire(u32 key,u16 selector);
void WarehouseBrowserNativeObjectPaletteRelease(u16 handle);
u16 WarehouseBrowserNativePaletteAcquire(u32 key,u16 selector);
void WarehouseBrowserNativePaletteRelease(u16 handle);
void WarehouseBrowserNativeLoadPalette(u32 bank,const void *source,u32 banks);
void WarehouseBrowserNativeQueueCopy(const void *source,void *destination,u32 bytes);
u32 WarehouseBrowserReady(void *manager);
u32 WarehouseBrowserOpen(void *manager);
void WarehouseBrowserClose(void *manager);
u32 WarehouseBrowserOwner(void);
u32 WarehouseBrowserCurrentSlot(void);
u32 WarehouseBrowserPages(u32 owner);
u32 WarehouseBrowserCreatedMask(void);
u32 WarehouseBrowserSelect(void *manager, u32 owner);
u32 WarehouseBrowserPrepareMutation(void *manager);
const u16 *WarehouseBrowserName(void);
void WarehouseBrowserReset(void);
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
void WarehouseBrowserCollectIdle(void);
#endif
void WarehouseBrowserInitialize(void);
u32 WarehouseBrowserSave(void);
u32 WarehouseBrowserLoad(u32 slot);
void *WarehouseBrowserNativeAllocate(u32 bytes);
void WarehouseBrowserNativeFree(void *p);
void WarehouseBrowserNativeYield(void);
void WarehouseBrowserNativeRead(u32 sector,u32 offset,void *out,u32 bytes);
u32 WarehouseBrowserNativeProgram(u32 sector,const void *image);
u32 WarehouseBrowserNativeVerify(u32 sector,const void *image);
#ifdef WAREHOUSE_BROWSER_HOST_TEST
u32 WarehouseBrowserHostAllocationValid(const void *pointer,u32 bytes);
u32 WarehouseBrowserHostSourcePending(const void *pointer,u32 bytes);
u32 WarehouseBrowserHostPaletteMatches(u16 handle,u32 key,u16 selector,u32 objects);
extern u8 *WarehouseBrowserHostCharacter;
extern u8 *WarehouseBrowserHostAssociated;
extern u8 *WarehouseBrowserHostGroundItems;
#endif
#endif
