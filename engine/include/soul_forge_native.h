#ifndef SHINING_SOUL_2_SOUL_FORGE_NATIVE_H
#define SHINING_SOUL_2_SOUL_FORGE_NATIVE_H

#include "patch_types.h"

typedef struct {
    u16 kind;
    u16 id;
    u16 modifier;
    u8 enhancement;
    u8 grade;
    u8 status;
    u8 active;
    u8 reserved[6];
} SoulForgeItem;

_Static_assert(sizeof(SoulForgeItem) == 16, "native item record width");

#define SOUL_FORGE_WEAPON_COUNT 747u
#define SOUL_FORGE_SOUL_COUNT 40u
#define SOUL_FORGE_MAX_ENHANCEMENT 20u
#define SOUL_FORGE_ADMISSION 0x20000000u
#define SOUL_FORGE_PENDING 0x40000000u

/* A pure preflight: failure leaves output untouched; success changes only the
 * copied weapon's enhancement byte. The caller supplies verified metadata.
 */
u32 SoulForgeEvaluate(const SoulForgeItem slots[3], u32 soul_metadata,
                     SoulForgeItem *output);
void SoulForgeBeforeInput(void *manager);
void SoulForgeAfterInput(void *manager);

/* Defined by a real Thumb BX import shim, never an absolute NOTYPE symbol. */
void SoulForgeNativeRemoveLocation(u32 location, u32 index);

#ifdef SOUL_FORGE_HOST_TEST
extern void *SoulForgeHostManager;
extern volatile u16 SoulForgeHostInput[4];
extern u16 SoulForgeHostHeld;
u32 SoulForgeHostSoulMetadata(u32 id);
#endif

#endif
