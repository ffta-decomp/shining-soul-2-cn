#include "soul_forge_native.h"

#define MODE 0x00u
#define CURSOR 0x04u
#define PREVIOUS 0x08u
#define ANIMATION_DONE 0x0Cu
#define ANIMATION_STEP 0x10u
#define STATE 0x18u
#define FLAGS 0x28u
#define HELD 0xF4u
#define TRAY 0x104u
#define CURRENCY 0x134u
#define KEY_A 0x01u
#define KEY_B 0x02u
#define KEY_RIGHT 0x10u
#define KEY_DOWN 0x80u

static volatile u32 *word_at(void *manager, u32 offset)
{
    return (volatile u32 *)((u8 *)manager + offset);
}

static SoulForgeItem *item_at(void *manager, u32 offset)
{
    return (SoulForgeItem *)((u8 *)manager + offset);
}

static volatile u16 *input(u32 which)
{
#ifdef SOUL_FORGE_HOST_TEST
    return &SoulForgeHostInput[which];
#elif defined(SS2_AU2P_SOUL_FORGE)
    if (which == 0u)
        return (volatile u16 *)0x03001324u;
    if (which == 1u)
        return (volatile u16 *)0x03001308u;
    return (volatile u16 *)0x0300130Cu;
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

static u32 manager_valid(void *manager)
{
#ifdef SOUL_FORGE_HOST_TEST
    if (!manager || manager != SoulForgeHostManager)
        return 0;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x144u ||
#ifdef SS2_AU2P_SOUL_FORGE
        manager != *(void *volatile *)0x03006440u)
#else
        manager != *(void *volatile *)0x03006500u)
#endif
        return 0;
#endif
    return *word_at(manager, MODE) == 6u;
}

static u32 soul_metadata(u32 id)
{
#ifdef SOUL_FORGE_HOST_TEST
    return SoulForgeHostSoulMetadata(id);
#elif defined(SS2_AU2P_SOUL_FORGE)
    return *(const u32 *)(0x0844EB50u + id * 0xB0u + 0xA4u);
#else
    return *(const u32 *)(0x083E664Cu + id * 0x188u + 0x17Cu);
#endif
}

static u32 shape_valid(const SoulForgeItem slots[3])
{
    return slots && slots[0].kind == 2u && slots[1].kind == 0u &&
           slots[2].kind == 7u && slots[0].id < SOUL_FORGE_WEAPON_COUNT &&
           slots[2].id < SOUL_FORGE_SOUL_COUNT && slots[0].status == 0u &&
           slots[0].enhancement <= SOUL_FORGE_MAX_ENHANCEMENT;
}

u32 SoulForgeEvaluate(const SoulForgeItem slots[3], u32 metadata,
                     SoulForgeItem *output)
{
    u32 level = metadata & 15u;
    u32 enhanced;
    if (!shape_valid(slots) || (metadata >> 4) > 7u ||
        level < 1u || level > 5u)
        return 0;
    enhanced = slots[0].enhancement + level;
    if (enhanced > SOUL_FORGE_MAX_ENHANCEMENT)
        return 0;
    if (output) {
        u32 byte;
        /* Explicit byte writes keep this freestanding on ARM7TDMI even when
         * the two-byte-aligned native record would make Clang emit memcpy.
         */
        for (byte = 0; byte < sizeof(*output); ++byte)
            ((volatile u8 *)output)[byte] = ((const u8 *)slots)[byte];
        output->enhancement = (u8)enhanced;
    }
    return 1;
}

static u32 recipe_valid(void *manager, SoulForgeItem *output)
{
    SoulForgeItem *slots = item_at(manager, TRAY);
    if (!shape_valid(slots) || item_at(manager, HELD)->kind ||
        item_at(manager, CURRENCY)->kind)
        return 0;
    return SoulForgeEvaluate(slots, soul_metadata(slots[2].id), output);
}

static u32 special_item(u32 kind)
{
    return kind == 2u || kind == 7u;
}

static u32 custom_items(void *manager)
{
    SoulForgeItem *slots = item_at(manager, TRAY);
    return special_item(item_at(manager, HELD)->kind) ||
           special_item(slots[0].kind) || special_item(slots[1].kind) ||
           special_item(slots[2].kind);
}

static void consume_keys(u16 pressed, u16 repeated)
{
    *input(0) &= (u16)~pressed;
    *input(1) &= (u16)~repeated;
    *input(2) &= (u16)~repeated;

}

static u32 right_held(void *manager)
{
#ifdef SS2_AU2P_SOUL_FORGE
    if (*word_at(manager, FLAGS) & 1u)
        return 0;
#else
    (void)manager;
#endif
#ifdef SOUL_FORGE_HOST_TEST
    return SoulForgeHostHeld & KEY_RIGHT;
#else
    return (~*(volatile u16 *)0x04000130u) & KEY_RIGHT;
#endif
}

static void return_to_tray(void *manager)
{
    *word_at(manager, FLAGS) &= ~(SOUL_FORGE_PENDING | 4u);
    *word_at(manager, STATE) = 16u;
    *word_at(manager, CURSOR) = 0u;
    *word_at(manager, PREVIOUS) = 100u;
    *word_at(manager, ANIMATION_DONE) = 0u;
    *word_at(manager, ANIMATION_STEP) = 0u;
    consume_keys(KEY_A | KEY_B, KEY_RIGHT | KEY_DOWN);
}

void SoulForgeBeforeInput(void *manager)
{
    SoulForgeItem *held;
    u32 state;
    u32 cursor;
    u32 tagged;
    if (!manager_valid(manager))
        return;
    state = *word_at(manager, STATE);
    cursor = *word_at(manager, CURSOR);
    tagged = *word_at(manager, FLAGS) & SOUL_FORGE_PENDING;
    held = item_at(manager, HELD);
    if (*word_at(manager, FLAGS) & SOUL_FORGE_ADMISSION) {
        if (state == 16u && right_held(manager)) {
            *word_at(manager, CURSOR) = 0u;
            cursor = 0u;
            consume_keys(0u, KEY_RIGHT);
        } else {
            *word_at(manager, FLAGS) &= ~SOUL_FORGE_ADMISSION;
        }
    }

    if (tagged && (state == 18u || state == 19u)) {
        SoulForgeItem result;
        /* A stale or changed tray must never fall into native random forging. */
        if (!recipe_valid(manager, &result)) {
            return_to_tray(manager);
            return;
        }
        if (state == 18u) {
            if ((*input(0) & KEY_B) ||
                ((*input(0) & KEY_A) && cursor != 0u))
                return_to_tray(manager);
            /* Native Yes enters its normal animation. Its currency record is
             * authenticated empty, so clearing that kind does not charge gold.
             */
            return;
        }
        if (*word_at(manager, ANIMATION_DONE)) {
            /* No allocation, RNG, scheduler yield or fallible insertion occurs
             * between the revalidation and these two ownership updates.
             */
            item_at(manager, TRAY)->enhancement = result.enhancement;
            SoulForgeNativeRemoveLocation(16u, 2u);
            return_to_tray(manager);
        }
        return;
    }

    if (tagged)
        *word_at(manager, FLAGS) &= ~SOUL_FORGE_PENDING;

    if (state == 0u && (cursor == 4u || cursor == 9u || cursor == 14u ||
                        cursor == 19u || cursor == 24u) &&
        special_item(held->kind) && (*input(1) & KEY_RIGHT)) {
        *word_at(manager, FLAGS) |= SOUL_FORGE_ADMISSION;
        *word_at(manager, STATE) = 16u;
        *word_at(manager, CURSOR) = 0u;
        *word_at(manager, PREVIOUS) = 1u;
        consume_keys(0u, KEY_RIGHT);
        return;
    }

    if (state != 16u)
        return;
    if (held->kind && custom_items(manager)) {
        u32 admitted = (cursor == 0u && held->kind == 2u &&
                        held->id < SOUL_FORGE_WEAPON_COUNT && !held->status) ||
                       (cursor == 2u && held->kind == 7u &&
                        held->id < SOUL_FORGE_SOUL_COUNT);
        if (!admitted)
            consume_keys(KEY_A, 0u);
        return;
    }
    if (recipe_valid(manager, (SoulForgeItem *)0) && (*input(1) & KEY_DOWN)) {
        *word_at(manager, FLAGS) |= SOUL_FORGE_PENDING;
        *word_at(manager, STATE) = 18u;
        *word_at(manager, CURSOR) = 0u;
        *word_at(manager, PREVIOUS) = 100u;
        *word_at(manager, 0x54u) = 0u;
        *word_at(manager, 0x58u) = 0u;
        *word_at(manager, 0x5Cu) = 0u;
        *word_at(manager, 0x60u) = 11u;
        consume_keys(KEY_A | KEY_B, KEY_DOWN);
    } else if (custom_items(manager)) {
        /* Keep invalid ordered layouts on the tray instead of entering the
         * original currency/material transaction through Down navigation.
         */
        consume_keys(0u, KEY_DOWN);
    }
}

void SoulForgeAfterInput(void *manager)
{
    u32 state;
    if (!manager_valid(manager))
        return;
    state = *word_at(manager, STATE);
    if (*word_at(manager, FLAGS) & SOUL_FORGE_ADMISSION) {
        if (state == 16u && right_held(manager))
            *word_at(manager, CURSOR) = 0u;
        else
            *word_at(manager, FLAGS) &= ~SOUL_FORGE_ADMISSION;
    }
    if ((*word_at(manager, FLAGS) & SOUL_FORGE_PENDING) &&
        state != 18u && state != 19u)
        *word_at(manager, FLAGS) &= ~SOUL_FORGE_PENDING;
    if (custom_items(manager)) {
        if (state == 16u && recipe_valid(manager, (SoulForgeItem *)0))
            *word_at(manager, FLAGS) |= 4u;
        else
            *word_at(manager, FLAGS) &= ~4u;
    }
}
