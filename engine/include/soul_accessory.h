#ifndef SHINING_SOUL_2_SOUL_ACCESSORY_H
#define SHINING_SOUL_2_SOUL_ACCESSORY_H

#include "soul_forge_native.h"

#define SOUL_ACCESSORY_RING_COUNT 96u
#ifdef SS2_AU2P_SOUL_ACCESSORY
#define SOUL_ACCESSORY_SLOT_OFFSET 0x130u
#define SOUL_ACCESSORY_ORIGINAL_RING_OFFSET 0x140u
#else
#define SOUL_ACCESSORY_SLOT_OFFSET 0x138u
#define SOUL_ACCESSORY_ORIGINAL_RING_OFFSET 0x148u
#endif

void SoulAccessoryBeforeInput(void *manager);
void SoulAccessoryAfterInput(void *manager);
void SoulAccessoryDisableActivation(void);
void SoulAccessoryClearSoulHud(void);
void SoulAccessoryMatchSlotArt(void);
void SoulAccessoryApplyRingProperties(const void *original_ring, void *stats,
                                     void *modifiers,
                                     const SoulForgeItem *preview);
u32 SoulAccessoryNativeApplyProperties(const void *properties, void *stats,
                                      void *modifiers);
u32 SoulAccessoryNativeLocalPlayer(void);

#ifdef SOUL_ACCESSORY_HOST_TEST
extern u8 *SoulAccessoryHostCharacter;
extern void *SoulAccessoryHostManager;
extern u8 SoulAccessoryHostPlayers[4 * 0x154];
extern volatile u16 SoulAccessoryHostInput[4];
extern u16 SoulAccessoryHostBgControl;
extern u16 SoulAccessoryHostHudBgControl;
extern volatile u16 SoulAccessoryHostHudMap[64];
extern u32 SoulAccessoryHostQueueCount;
extern u32 SoulAccessoryHostPendingRows;
extern volatile u16 SoulAccessoryHostSlotSource[68];
extern volatile u16 SoulAccessoryHostSlotDestination[68];
const void *SoulAccessoryHostRingDefinition(u32 id);
#endif

#endif
