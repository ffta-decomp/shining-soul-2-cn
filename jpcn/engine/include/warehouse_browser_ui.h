#ifndef SHINING_SOUL_2_WAREHOUSE_BROWSER_UI_H
#define SHINING_SOUL_2_WAREHOUSE_BROWSER_UI_H
#include "patch_types.h"

void WarehouseBrowserUiBeforeInput(void *manager);
void WarehouseBrowserUiAfterInput(void *manager);

#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
extern void *WarehouseBrowserUiHostManager;
extern volatile u16 WarehouseBrowserUiHostInput[3];
extern volatile u16 WarehouseBrowserUiHostHudMap[1024];
#endif
#endif
