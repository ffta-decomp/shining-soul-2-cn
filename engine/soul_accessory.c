#include "soul_accessory.h"

extern void NativeQueueCopy(const void *source, void *destination, u32 bytes);

#ifdef SS2_AU2P_SOUL_ACCESSORY
#define CHARACTER_PTR 0x030034E0u
#define MENU_PTR 0x03006440u
#define ACTOR_BASE 0x03003CE0u
#define ACTOR_STRIDE 0x14Cu
#define ACTOR_SOUL 0xC6u
#define INPUT_PRESSED 0x03001324u
#define INPUT_DIRECTION 0x03001308u
#define INPUT_REPEAT 0x0300130Cu
#define RING_TABLE 0x084303B8u
#define RING_STRIDE 0xB4u
#define RING_PROPERTIES 0xA0u
#define COPY_QUEUE 0x0300235Cu
#define COPY_COUNT 0x03002358u
#define HUD_MAP 0x03005740u
#else
#define CHARACTER_PTR 0x03003580u
#define MENU_PTR 0x03006500u
#define ACTOR_BASE 0x03003D80u
#define ACTOR_STRIDE 0x154u
#define ACTOR_SOUL 0xCEu
#define INPUT_PRESSED 0x030013C4u
#define INPUT_DIRECTION 0x030013A8u
#define INPUT_REPEAT 0x030013ACu
#define RING_TABLE 0x083A3084u
#define RING_STRIDE 0x18Cu
#define RING_PROPERTIES 0x178u
#define COPY_QUEUE 0x030023FCu
#define COPY_COUNT 0x030023F8u
#define HUD_MAP 0x03005800u
#endif

static u8 *current_character(void)
{
#ifdef SOUL_ACCESSORY_HOST_TEST
    return SoulAccessoryHostCharacter;
#else
    u32 address = *(volatile u32 *)CHARACTER_PTR;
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
        manager != *(void *volatile *)MENU_PTR)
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
    return *(void *volatile *)MENU_PTR;
#endif
}

static volatile u16 *input(u32 which)
{
#ifdef SOUL_ACCESSORY_HOST_TEST
    return &SoulAccessoryHostInput[which];
#else
    if (which == 0u)
        return (volatile u16 *)INPUT_PRESSED;
    if (which == 1u)
        return (volatile u16 *)INPUT_DIRECTION;
    if (which == 2u)
        return (volatile u16 *)INPUT_REPEAT;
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
    return (const u8 *)(RING_TABLE + item->id * RING_STRIDE);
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
        u8 *actor = (u8 *)(ACTOR_BASE + player * ACTOR_STRIDE);
#endif
        *(volatile u16 *)(actor + ACTOR_SOUL) = 0;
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

static u32 map_row_equal(const volatile u16 *row, const u16 expected[4])
{
    u32 i;
    for (i = 0u; i < 4u; ++i)
        if (row[i] != expected[i])
            return 0;
    return 1;
}

/* A map may still contain our previous frame's ACC cells while a native
 * full-map reload is already queued. Account for the future overwrite so the
 * frame-tail patch cannot disappear for one frame after VBlank. */
static u32 pending_slot_rows(u32 count, u32 *mask)
{
    *mask = 0u;
#ifdef SOUL_ACCESSORY_HOST_TEST
    (void)count;
    *mask = SoulAccessoryHostPendingRows & 7u;
#else
    u32 queue = *(volatile u32 *)COPY_QUEUE;
    u32 index, row;
    if (!count)
        return 1;
    if (count > 400u || (queue & 3u) || queue < 0x02000000u ||
        queue > 0x02040000u - count * 12u)
        return 0;
    for (index = 0u; index < count; ++index) {
        const volatile u32 *entry = (const volatile u32 *)(queue + index * 12u);
        u32 destination = entry[1];
        u32 bytes = (entry[2] & 0x7FFFFFFFu) & ~3u;
        if (!bytes)
            continue;
        for (row = 0u; row < 3u; ++row) {
            u32 target = 0x0600D1C0u + row * 64u;
            if (destination <= target ? target - destination < bytes :
                destination - target < 8u)
                *mask |= 1u << row;
        }
    }
#endif
    return 1;
}

void SoulAccessoryMatchSlotArt(void)
{
    static const u16 accessory[3][4] = {
        {0u, 0x18Au, 0x18Bu, 0u},
        {0u, 0x1AAu, 0x1ABu, 0u},
        {0u, 0x4Fu, 0x50u, 0u}
    };
    static const u16 soul[3][4] = {
        {0x1D5u, 0x1D6u, 0x1D7u, 0u},
        {0x1F5u, 0x1F6u, 0x1F7u, 0u},
        {0x53u, 0x54u, 0x55u, 0u}
    };
    static const u16 partial_caption[4] = {0u, 0x4Fu, 0x55u, 0u};
    void *manager = current_menu();
    volatile u16 *source;
    volatile u16 *destination;
    u32 mode, row, copies = 0u, queue_count, pending, changed = 0u;
#ifdef SOUL_ACCESSORY_HOST_TEST
    if (!manager || manager != SoulAccessoryHostManager ||
        SoulAccessoryHostBgControl != 0x9A01u)
        return;
    source = SoulAccessoryHostSlotSource;
    destination = SoulAccessoryHostSlotDestination;
    queue_count = SoulAccessoryHostQueueCount;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x144u ||
        *(volatile u16 *)0x0400000Cu != 0x9A01u)
        return;
    source = (volatile u16 *)0x0600D2C0u;
    destination = (volatile u16 *)0x0600D1C0u;
    queue_count = *(volatile u32 *)COPY_COUNT;
#endif
    mode = *(volatile u32 *)manager;
    if ((mode != 2u && mode != 3u && mode != 4u && mode != 6u) ||
        !pending_slot_rows(queue_count, &pending))
        return;
    /* Authenticate every row before queuing any write. Recognize the old
     * six-byte caption copy's native word-truncated state as well. */
    for (row = 0u; row < 3u; ++row) {
        volatile u16 *target = destination + row * 32u;
        if (!map_row_equal(source + row * 32u, accessory[row]))
            return;
        if (map_row_equal(target, accessory[row])) {
            if (pending & (1u << row)) {
                changed |= 1u << row;
                ++copies;
            }
            continue;
        }
        if (!map_row_equal(target, soul[row]) &&
            !(row == 2u && map_row_equal(target, partial_caption)))
            return;
        changed |= 1u << row;
        ++copies;
    }
    if (!copies || queue_count > 400u - copies)
        return;
    /* Flush uses CpuSet32 and rounds short lengths down to whole words.
     * Four aligned cells include a verified zero padding cell; copying eight
     * bytes preserves it and transfers all three visible cells. Frame-tail
     * insertion orders these patches after native full-map reloads. */
    for (row = 0u; row < 3u; ++row)
        if (changed & (1u << row))
            NativeQueueCopy((const void *)(source + row * 32u),
                            (void *)(destination + row * 32u), 8u);
}

void SoulAccessoryAfterInput(void *manager)
{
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
        SoulAccessoryNativeApplyProperties(first + RING_PROPERTIES, stats, modifiers);
    if (second)
        SoulAccessoryNativeApplyProperties(second + RING_PROPERTIES, stats, modifiers);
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
    map = (volatile u16 *)HUD_MAP;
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
