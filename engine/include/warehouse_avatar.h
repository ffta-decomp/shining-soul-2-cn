#ifndef SHINING_SOUL_2_WAREHOUSE_AVATAR_H
#define SHINING_SOUL_2_WAREHOUSE_AVATAR_H
#include "patch_types.h"

/* Pure preparation: native ROM reads only, no allocation, Flash or palette
 * ownership. Failure preserves both output buffers. Raw class 8 is distinct.
 */
u32 WarehouseAvatarPrepare(u32 raw_class, u32 variant, u8 tiles128[128],
                           u16 palette16[16]);
/* True ROM palette-base registry key; pass variant separately as selector.
 * Returns zero on invalid class/variant/resource bounds.
 */
u32 WarehouseAvatarPaletteKey(u32 raw_class, u32 variant);
const u8 *WarehouseAvatarNativeResolve(u32 resource);
#ifdef WAREHOUSE_AVATAR_HOST_TEST
extern const u8 *WarehouseAvatarHostRom;
extern u32 WarehouseAvatarHostRomBytes;
u32 WarehouseAvatarHostClassResource(u32 raw_class);
#endif
#endif
