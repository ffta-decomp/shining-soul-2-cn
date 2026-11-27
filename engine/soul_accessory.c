#include "soul_accessory.h"

extern void NativeQueueCopy(const void *source, void *destination, u32 bytes);

static u8 *current_character(void)
{
#ifdef SOUL_ACCESSORY_HOST_TEST
    return SoulAccessoryHostCharacter;
#else
    u32 address = *(volatile u32 *)0x03003580u;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x158u)
        return (u8 *)0;
    return (u8 *)address;
#endif
}

static u32 manager_valid(void *manager)
{
    u32 mode;
#ifdef SOUL_ACCESSORY_HOST_TEST
    if (!manager || manager != SoulAccessoryHostManager)
        return 0;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x144u ||
        manager != *(void *volatile *)0x03006500u)
        return 0;
#endif
    mode = *(volatile u32 *)manager;
    return mode == 2u || mode == 3u;
}

static void *current_menu(void)
{
#ifdef SOUL_ACCESSORY_HOST_TEST
    return SoulAccessoryHostManager;
#else
    return *(void *volatile *)0x03006500u;
#endif
}

static volatile u16 *input(u32 which)
{
#ifdef SOUL_ACCESSORY_HOST_TEST
    return &SoulAccessoryHostInput[which];
#else
    if (which == 0u)
        return (volatile u16 *)0x030013C4u;
    if (which == 1u)
        return (volatile u16 *)0x030013A8u;
    if (which == 2u)
        return (volatile u16 *)0x030013ACu;
    return (volatile u16 *)0x030013C0u;
#endif
}

static void consume(u16 pressed, u16 repeated)
{
    *input(0) &= (u16)~pressed;
    *input(1) &= (u16)~repeated;
    *input(2) &= (u16)~repeated;
}

static u32 ring_valid(const SoulForgeItem *item)
{
    return item && item->kind == 6u && item->id < SOUL_ACCESSORY_RING_COUNT;
}

static const u8 *ring_definition(const SoulForgeItem *item)
{
    if (!ring_valid(item))
        return (const u8 *)0;
#ifdef SOUL_ACCESSORY_HOST_TEST
    return (const u8 *)SoulAccessoryHostRingDefinition(item->id);
#else
    return (const u8 *)(0x083A3084u + item->id * 0x18Cu);
#endif
}

void SoulAccessoryDisableActivation(void)
{
    u8 *character = current_character();
    u32 player;
    if (!character)
        return;
    /* These two native activation bytes are derived state, not item identity.
     * Existing kind-7 records remain intact and can be removed into the bag.
     */
    character[SOUL_ACCESSORY_SLOT_OFFSET + 9u] = 0;
    character[SOUL_ACCESSORY_SLOT_OFFSET + 10u] = 0;
    player = SoulAccessoryNativeLocalPlayer();
    if (player < 4u) {
#ifdef SOUL_ACCESSORY_HOST_TEST
        u8 *actor = SoulAccessoryHostPlayers + player * 0x154u;
#else
        u8 *actor = (u8 *)(0x03003D80u + player * 0x154u);
#endif
        *(volatile u16 *)(actor + 0xCEu) = 0;
    }
}

void SoulAccessoryBeforeInput(void *manager)
{
    u8 *bytes = (u8 *)manager;
    SoulForgeItem *held;
    u32 state;
    u32 cursor;
    if (!manager_valid(manager))
        return;
    SoulAccessoryDisableActivation();
    state = *(volatile u32 *)(bytes + 0x18u);
    cursor = *(volatile u32 *)(bytes + 4u);
    held = (SoulForgeItem *)(bytes + 0xF4u);

    if (ring_valid(held) && state == 0u &&
        (cursor == 0u || cursor == 5u || cursor == 10u ||
         cursor == 15u || cursor == 20u) && (*input(1) & 0x20u)) {
        *(volatile u32 *)(bytes + 0x18u) = 5u;
        *(volatile u32 *)(bytes + 4u) = 0u;
        *(volatile u32 *)(bytes + 8u) = 1u;
        consume(0u, 0x20u);
        return;
    }
    if (ring_valid(held) && state == 6u && (*input(1) & 0x40u)) {
        *(volatile u32 *)(bytes + 0x18u) = 5u;
        *(volatile u32 *)(bytes + 4u) = 0u;
        *(volatile u32 *)(bytes + 8u) = 1u;
        consume(0u, 0x40u);
        return;
    }
    if (state != 5u)
        return;
    if (held->kind && !ring_valid(held))
        consume(1u, 0u);
    if (ring_valid(held) && (*input(1) & 0x80u)) {
        *(volatile u32 *)(bytes + 0x18u) = 6u;
        *(volatile u32 *)(bytes + 4u) = 0u;
        *(volatile u32 *)(bytes + 8u) = 1u;
        consume(0u, 0x80u);
    }
}

static void relabel_caption(void *manager)
{
    u32 mode;
    volatile u16 *source;
    volatile u16 *destination;
#ifdef SOUL_ACCESSORY_HOST_TEST
    if (!manager || manager != SoulAccessoryHostManager)
        return;
    if (SoulAccessoryHostBgControl != 0x9A01u ||
        SoulAccessoryHostQueueCount >= 400u)
        return;
    source = SoulAccessoryHostCaptionSource;
    destination = SoulAccessoryHostCaptionDestination;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x144u ||
        manager != *(void *volatile *)0x03006500u ||
        *(volatile u16 *)0x0400000Cu != 0x9A01u ||
        *(volatile u32 *)0x030023F8u >= 400u)
        return;
    source = (volatile u16 *)0x0600D340u;
    destination = (volatile u16 *)0x0600D240u;
#endif
    mode = *(volatile u32 *)manager;
    if ((mode != 2u && mode != 3u && mode != 6u) ||
        source[0] != 0u || source[1] != 0x4Fu || source[2] != 0x50u ||
        destination[0] != 0x53u || destination[1] != 0x54u ||
        destination[2] != 0x55u)
        return;
    /* Reuse the original ACC caption's three map cells. Source is persistent
     * VRAM until the existing VBlank copy queue flush, never a stack buffer.
     */
    NativeQueueCopy((const void *)source, (void *)destination, 6u);
}

void SoulAccessoryAfterInput(void *manager)
{
    relabel_caption(manager);
    if (manager_valid(manager))
        SoulAccessoryDisableActivation();
}

void SoulAccessoryApplyRingProperties(const void *original_ring, void *stats,
                                     void *modifiers,
                                     const SoulForgeItem *preview)
{
    u8 *character = current_character();
    const u8 *first = (const u8 *)original_ring;
    const u8 *second = (const u8 *)0;
    void *menu = current_menu();
    if (character) {
        second = ring_definition((const SoulForgeItem *)(character +
                                  SOUL_ACCESSORY_SLOT_OFFSET));
        /* The native preview treats any kind-6 item as the original ring.
         * When focused on the new slot, restore the original ring selection
         * and preview the proposed second accessory instead.
         */
        if (ring_valid(preview) && manager_valid(menu) &&
            *(volatile u32 *)((u8 *)menu + 0x18u) == 5u) {
            first = ring_definition((const SoulForgeItem *)(character +
                                    SOUL_ACCESSORY_ORIGINAL_RING_OFFSET));
            second = ring_definition(preview);
        }
    }
    if (first)
        SoulAccessoryNativeApplyProperties(first + 0x178u, stats, modifiers);
    if (second)
        SoulAccessoryNativeApplyProperties(second + 0x178u, stats, modifiers);
}

void SoulAccessoryClearSoulHud(void)
{
    volatile u16 *map;
    u32 i;
#ifdef SOUL_ACCESSORY_HOST_TEST
    if (SoulAccessoryHostHudBgControl != 0x1C08u)
        return;
    map = SoulAccessoryHostHudMap;
#else
    if (*(volatile u16 *)0x04000008u != 0x1C08u)
        return;
    map = (volatile u16 *)0x03005800u;
#endif
    /* The native HUD refreshes this two-row shadow before the final render
     * pass. Tile zero in its charblock is transparent; only the six exact
     * SOUL label/gauge cells are removed, preserving HP/SP and blink cells.
     */
    for (i = 0u; i < 6u; ++i)
        if (map[16u + i] != 0xF011u + i)
            return;
    for (i = 0u; i < 6u; ++i)
        map[16u + i] = 0u;
}
