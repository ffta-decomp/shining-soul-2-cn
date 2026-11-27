#ifndef SHINING_SOUL_2_WAREHOUSE_BROWSER_UI_H
#define SHINING_SOUL_2_WAREHOUSE_BROWSER_UI_H
#include "patch_types.h"

void WarehouseBrowserUiBeforeInput(void *manager);
void WarehouseBrowserUiAfterInput(void *manager);
void WarehouseBrowserUiDrawPost(void *manager);
void WarehouseBrowserUiNativeRows(u32 first, u32 count);
void WarehouseBrowserUiNativePrint(const u16 *name, u32 tile_x, u32 tile_y);

#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
extern void *WarehouseBrowserUiHostManager;
extern volatile u16 WarehouseBrowserUiHostInput[3];
extern volatile u16 WarehouseBrowserUiHostHudMap[1024];
#endif
#endif
