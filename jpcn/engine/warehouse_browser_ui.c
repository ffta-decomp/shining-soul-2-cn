#include "warehouse_browser_ui.h"
#include "warehouse_browser.h"

#define KEY_A 1u
#define KEY_B 2u
#define KEY_R 0x100u
#define KEY_L 0x200u
#define EMPTY_HAND 22u

static volatile u32 *field(void *manager, u32 offset)
{
    return (volatile u32 *)((u8 *)manager + offset);
}

static volatile u16 *input(u32 index)
{
#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
    return &WarehouseBrowserUiHostInput[index];
#else
    if (!index)
        return (volatile u16 *)0x030013C4u;
    if (index == 1u)
        return (volatile u16 *)0x030013A8u;
    return (volatile u16 *)0x030013ACu;
#endif
}

static u32 valid_manager(void *manager)
{
#ifdef WAREHOUSE_BROWSER_UI_HOST_TEST
    if (!manager || manager != WarehouseBrowserUiHostManager)
        return 0;
#else
    u32 address = (u32)manager;
    if ((address & 3u) || address < 0x02000000u ||
        address > 0x02040000u - 0x644u ||
        manager != *(void *volatile *)0x03006500u)
        return 0;
#endif
    return *field(manager, 0u) == 4u && WarehouseBrowserReady(manager);
}

static void consume(u16 pressed)
{
    *input(0u) &= (u16)~pressed;
}

static void refresh(void *manager)
{
    u32 state = *field(manager, 0x18u);
    u32 cursor = *field(manager, 4u);
    *field(manager, 8u) = 100u;
    *(volatile u16 *)((u8 *)manager + 0x6Au) = 100u;
    *field(manager, 0x2Cu) = 1u;
    if (state == 13u && cursor < 15u)
        *field(manager, 0xF0u) = (u32)(unsigned long)((u8 *)manager + 0x104u +
                               (*field(manager, 0x44u) * 15u + cursor) * 16u);
}

static void turn_page(void *manager, u32 reverse)
{
    u32 owner = WarehouseBrowserOwner();
    u32 pages;
    u32 page = *field(manager, 0x44u);
    u32 step;
    if (owner >= 8u)
        return;
    pages = WarehouseBrowserPages(owner);
    if (pages < 1u || pages > 5u || page >= pages)
        return;
    if ((!reverse && page + 1u < pages) || (reverse && page)) {
        *field(manager, 0x44u) = reverse ? page - 1u : page + 1u;
        refresh(manager);
        return;
    }
    /* Native bank pickups retain source ownership until placement, including
     * direct currency-count updates. Do not replace their backing cache.
     * A bag-held item still belongs to the active character and may cross.
     */
    if (*field(manager, 0x1Cu) != 13u) {
        for (step = 1u; step <= 8u; ++step) {
            u32 next = reverse ? (owner + 8u - step) & 7u : (owner + step) & 7u;
            if (!WarehouseBrowserSelect(manager, next))
                continue;
            pages = WarehouseBrowserPages(next);
            if (pages < 1u || pages > 5u)
                return; /* Storage authenticates pages before exposing owner. */
            *field(manager, 0x48u) = pages;
            *field(manager, 0x44u) = reverse ? pages - 1u : 0u;
            refresh(manager);
            return;
        }
        return;
    }
    *field(manager, 0x44u) = reverse ? pages - 1u : 0u;
    refresh(manager);
}

void WarehouseBrowserUiBeforeInput(void *manager)
{
    u32 state;
    u32 foreign;
    u16 pressed;
    if (!valid_manager(manager))
        return;
    state = *field(manager, 0x18u);
    foreign = WarehouseBrowserOwner() != WarehouseBrowserCurrentSlot();
    pressed = *input(0u);

    /* The original purchase path writes active-character +72. Foreign banks
     * expose existing unlocked pages only; neither money nor progress changes.
     */
    if (foreign && state == 15u) {
        *field(manager, 0x18u) = 14u;
        *field(manager, 4u) = *field(manager, 0x48u) - 1u;
        consume(KEY_A | KEY_B | KEY_L | KEY_R);
        refresh(manager);
        return;
    }
    if (foreign && state == 14u && (pressed & KEY_A) &&
        *field(manager, 4u) >= *field(manager, 0x48u))
        consume(KEY_A);

    if (foreign && (pressed & KEY_A) &&
        (state == 13u || *field(manager, 0x1Cu) == 13u) &&
        !WarehouseBrowserPrepareMutation(manager))
        consume(KEY_A);

    if (!(pressed & (KEY_L | KEY_R)))
        return;
    /* A page/owner change and an ownership transaction must never share the
     * same native input pass: target cache reservation was checked above for
     * the old owner. Require a fresh A after navigation.
     */
    consume(KEY_L | KEY_R | KEY_A | KEY_B);
    *input(1u) &= (u16)~0xF0u;
    *input(2u) &= (u16)~0xF0u;
    if (state == 20u || (*field(manager, 0x28u) & 1u))
        return;
    turn_page(manager, (pressed & KEY_L) != 0u);
}

void WarehouseBrowserUiAfterInput(void *manager)
{
    u32 owner;
    u32 pages;
    if (!valid_manager(manager))
        return;
    owner = WarehouseBrowserOwner();
    if (owner >= 8u)
        return;
    pages = WarehouseBrowserPages(owner);
    if (pages < 1u || pages > 5u)
        return;
    *field(manager, 0x48u) = pages;
    if (*field(manager, 0x44u) >= pages) {
        *field(manager, 0x44u) = 0u;
        refresh(manager);
    }
}
