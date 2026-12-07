/* AU2P consumable stacks. The held record reserves units in the source slot
 * until a placement or a successful single-unit action commits. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    uint16_t kind, id;
    uint32_t attributes, tail[2];
} Item;
_Static_assert(sizeof(Item) == 16, "AU2P item stride");

enum { BAG = 0, SHOP = 11, BANK = 13, AMOUNT = 20, EMPTY_HAND = 22, LIMIT = 9, BAG_SLOTS = 25 };
#define TAG 0x534B3900u
#define HALF(a) (*(volatile uint16_t *)(a))
#define WORD(a) (*(volatile uint32_t *)(a))
#define KEY HALF(0x03001324)
#define REPEAT HALF(0x03001308)

typedef struct {
    uint32_t mode, cursor, previous, timer, digit, digits, state, origin, index, run, flags;
    uint8_t pad[0x44 - 0x2c];
    uint32_t page, pages;
    uint8_t rest[0xe8 - 0x4c];
    int32_t x, y;
    uint32_t current;
    Item held, stock[75];
} Menu;
_Static_assert(offsetof(Menu, held) == 0xf4, "AU2P held record");

static uint8_t *character(void) { return *(uint8_t *volatile *)0x030034e0; }
static Item *bag(void) { return (Item *)(character() + 0x150); }

extern void StackSound(unsigned);
extern unsigned StackDivide(unsigned, unsigned);
extern unsigned StackPrice(const Item *);
extern unsigned StackFindField(void);
extern int StackFindEmptyBag(void);
extern unsigned StackFunds(void);
extern void StackSpend(unsigned);
extern void StackNativeRemove(unsigned, unsigned);
extern void StackNumber(int, int, unsigned, unsigned);
extern void StackQueueCopy(const void *, void *, unsigned);
extern unsigned StackPlayer(void);
extern void StackFindDrop(int *, int *);
extern unsigned StackSpawn(int, int, const Item *);

static int consumable(const Item *it) { return it->kind == 1 && it->id < 100; }
static unsigned quantity(const Item *it)
{
    unsigned n = it->attributes - TAG;
    return consumable(it) && n >= 2 && n <= LIMIT ? n : 1;
}
static void set_amount(Item *it, unsigned n)
{
    if (!n) it->kind = 0;
    else it->attributes = n == 1 ? 0 : TAG + n;
}
static Item *slot(Menu *m, unsigned location, unsigned index)
{
    if (location == BAG && index < 25) return bag() + index;
    if (location == BANK && m->mode == 4 && index < 75 && m->pages <= 5 && index < 15 * m->pages)
        return &m->stock[index];
    return 0;
}
static void release(Menu *m)
{
    m->held = (Item){0};
    m->origin = EMPTY_HAND;
    m->index = 0;
}
static void handled(unsigned sound)
{
    KEY = 0;
    REPEAT = 0;
    /* 0300130C is raw input and becomes the next frame's edge history. */
    StackSound(sound);
}
static int same_type(const Item *a, const Item *b)
{
    return consumable(a) && a->kind == b->kind && a->id == b->id;
}

static int plain_amount(const Item *it)
{
    return it->attributes == 0 || quantity(it) > 1;
}

static int auto_stackable(const Item *it)
{
    if (!consumable(it) || !plain_amount(it)) return 0;
    /* AU2P consumable table +A0 dispatches use. Kind zero is used by keys,
     * collectibles, and quest items whose scripts count occupied records. */
    unsigned effect = HALF(0x0844a820 + it->id * 0xac + 0xa0);
    return (effect >= 1 && effect <= 0xf) || (effect >= 0x11 && effect <= 0x13);
}

static int stack_matches(const Item *dst, const Item *incoming)
{
    /* The native starter at 0801B100 initializes +8 only. Old batteries
     * include the remaining seven bytes from its temporary stack record. */
    return dst != incoming && same_type(dst, incoming) && plain_amount(dst) &&
           (uint8_t)dst->tail[0] == (uint8_t)incoming->tail[0];
}

static unsigned stack_room(const Item *dst, const Item *incoming)
{
    return stack_matches(dst, incoming) ? LIMIT - quantity(dst) : 0;
}

/* Keep acquisition atomic. Start at the last slot, and retain the first
 * empty slot for anything left after compatible stacks have been filled. */
static unsigned bag_remainder(const Item *incoming, Item **empty)
{
    unsigned remaining = quantity(incoming);
    Item *items = bag();
    for (unsigned i = BAG_SLOTS; i && remaining; --i) {
        Item *dst = items + i - 1;
        if (!dst->kind && empty) *empty = dst;
        unsigned room = stack_room(dst, incoming);
        remaining -= room < remaining ? room : remaining;
    }
    return remaining;
}

int StackTryAutoAdd(const Item *incoming)
{
    if (!auto_stackable(incoming)) return -1;
    unsigned amount = quantity(incoming);
    Item *empty = 0;
    unsigned remaining = bag_remainder(incoming, &empty);
    if (remaining == amount) return -1; /* Native insertion chooses the empty slot. */
    if (remaining && !empty) return 0;
    Item *items = bag();
    for (unsigned i = BAG_SLOTS; amount > remaining; --i) {
        Item *dst = items + i - 1;
        unsigned room = stack_room(dst, incoming);
        if (room) {
            unsigned move = amount - remaining;
            if (move > room) move = room;
            set_amount(dst, quantity(dst) + move);
            amount -= move;
        }
    }
    if (remaining) {
        *empty = *incoming;
        set_amount(empty, remaining);
    }
    return 1;
}

unsigned StackPickupRoom(const Item *incoming)
{
    return StackFindEmptyBag() >= 0 || (auto_stackable(incoming) && !bag_remainder(incoming, 0));
}

static int shop_default_slot(const Item *incoming)
{
    if (!auto_stackable(incoming) || quantity(incoming) != 1) return -1;
    Item *items = bag();
    for (unsigned i = BAG_SLOTS; i; --i)
        if (stack_room(items + i - 1, incoming)) return i - 1;
    return -1;
}

static int shop_autostack(Menu *m)
{
    if (m->mode != 3 || m->origin != SHOP || m->index >= 12) return 0;
    unsigned repeat = REPEAT;
    int confirm = m->state == BAG && (KEY & 1) && !(repeat & 0xf0);
    int left_edge = m->cursor == 0 || m->cursor == 3 || m->cursor == 6 || m->cursor == 9;
    int enter_bag = m->state == SHOP &&
                    (((repeat & 0xf0) == 0x20 && left_edge) ||
                     (!(repeat & 0xf0) && (KEY & (1 | 0x100)) == 0x100));
    if (!confirm && !enter_bag) return 0;
    int index = shop_default_slot(&m->held);
    if (index < 0) return 0;
    if (enter_bag) {
        m->state = BAG;
        m->cursor = index;
        m->previous = index + 1;
        handled(0x62);
        return 1;
    }
    unsigned price = StackPrice(&m->held);
    if (price > StackFunds()) {
        handled(0x61);
        return 1;
    }
    Item *dst = bag() + index;
    StackSpend(price);
    set_amount(dst, quantity(dst) + 1);
    if (m->index > 8) StackNativeRemove(SHOP, m->index);
    m->state = SHOP;
    m->cursor = m->index;
    m->previous = m->index + 1;
    HALF((uintptr_t)m + 0x6a) = 100;
    release(m);
    handled(0x63);
    return 1;
}

static void select_amount(Menu *m, Item *src)
{
    unsigned n = m->held.attributes, max = quantity(src);
    unsigned keys = KEY, repeat = REPEAT;
    if (keys & (1 | 2 | 8)) {
        m->state = m->origin;
        m->held = *src;
        if ((keys & 1) && n && n <= max) set_amount(&m->held, n);
        else release(m);
        handled(keys & 1 ? 0xf : 0x10);
    } else if (repeat & (0xf0)) {
        if ((repeat & (0x40 | 0x10)) && n < max) ++n;
        else if ((repeat & (0x80 | 0x20)) && n > 1) --n;
        m->held.attributes = n;
        handled(0x62);
    }
}

/* Only called for a still-occupied stack, so the item being sold cannot
 * supply a free coin slot. Preflight the complete payout before any writes. */
static int sell_one(Item *src)
{
    unsigned price = StackDivide(StackPrice(src), 10);
    if (!price) price = 1;
    Item *slots = bag(), *empty = 0;
    unsigned remaining = price;
    for (unsigned i = 0; i < 25; ++i) {
        if (!slots[i].kind && !empty) empty = &slots[i];
        if (slots[i].kind == 10 && slots[i].attributes < 100000) {
            unsigned room = 100000 - slots[i].attributes;
            remaining -= room < remaining ? room : remaining;
        }
    }
    if (remaining && (!empty || remaining > 100000)) return 0;
    remaining = price;
    for (unsigned i = 0; i < 25 && remaining; ++i) {
        if (slots[i].kind != 10 || slots[i].attributes >= 100000) continue;
        unsigned room = 100000 - slots[i].attributes;
        unsigned add = room < remaining ? room : remaining;
        slots[i].attributes += add;
        remaining -= add;
    }
    if (remaining) *empty = (Item){.kind = 10, .attributes = remaining};
    set_amount(src, quantity(src) - 1);
    return 1;
}

static int drop_one(Item *src)
{
    if (!StackFindField() || WORD(0x03006338) > 49) return 0;
    unsigned who = StackPlayer();
    if (who >= 4) return 0;
    uint8_t *player = (uint8_t *)0x03003ce0 + who * 0x14c;
    int x = *(int *)(player + 0x8c), y = *(int *)(player + 0x90);
    int tx = x, ty = y;
    StackFindDrop(&tx, &ty);
    Item one = *src;
    set_amount(&one, 1);
    if (!tx || !ty || !StackSpawn(x, y, &one)) return 0;
    set_amount(src, quantity(src) - 1);
    return 1;
}

void StackBeforeInput(Menu *m)
{
    if (!m || m->mode < 2 || m->mode > 6 || m->mode == 5 || (m->flags & 3)) return;
    if (shop_autostack(m)) return;
    Item *src = slot(m, m->origin, m->index);
    if (m->state == AMOUNT && src && consumable(&m->held)) {
        select_amount(m, src);
        return;
    }
    if (!(KEY & 1)) return;
    if (REPEAT & 0xf0) {
        /* Let the native directional branch run, without falling through
         * to an unpatched action in a state that ignores this direction. */
        KEY &= ~1u;
        return;
    }
    unsigned index = m->cursor;
    if (m->state == BANK) {
        if (m->page >= 5 || index >= 15) return;
        index += 15 * m->page;
    }
    Item *dst = slot(m, m->state, index);
    if (m->origin == EMPTY_HAND) {
        if (dst && quantity(dst) > 1) {
            m->origin = m->state;
            m->index = index;
            m->held = *dst;
            m->held.attributes = quantity(dst);
            m->timer = m->digit = 0;
            m->digits = 1;
            m->state = AMOUNT;
            handled(0x5e);
        }
        return;
    }
    if (!src || !same_type(src, &m->held)) return;
    unsigned total = quantity(src), take = quantity(&m->held);
    if (take > total) { release(m); handled(0x61); return; }
    if (dst && stack_matches(dst, src) && auto_stackable(src)) {
        unsigned room = LIMIT - quantity(dst);
        unsigned moved = take < room ? take : room;
        if (!moved) { handled(0x61); return; }
        set_amount(dst, quantity(dst) + moved);
        set_amount(src, total - moved);
        release(m);
        handled(0x5f);
        return;
    }
    if (total == 1) return;
    if (dst == src) { release(m); handled(0x10); return; }
    if (dst && !dst->kind) {
        *dst = *src;
        set_amount(dst, take);
        set_amount(src, total - take);
        release(m);
        handled(0x5f);
    } else if (m->state == 12 && m->mode == 3) {
        if (!sell_one(src)) { handled(0x61); return; }
        m->state = m->origin;
        m->cursor = m->index;
        m->previous = m->cursor + 1;
        release(m);
        handled(0x63);
    } else if (m->state == 10) {
        if (!drop_one(src)) { handled(0x61); return; }
        release(m);
        m->state = 21;
        *(uint32_t *)((uint8_t *)m + 0x70) = 0;
        handled(0x60);
    } else if (m->state == 9 || (m->state == 8 && m->origin == BAG)) {
        /* Native use checks HP/status and calls remove only on success.
         * Shortcut assignment stores the item ID and consumes nothing. */
        return;
    } else if (dst && take == total) {
        /* Native whole-item swap copies all 16 bytes. A repair scroll takes
         * the native success path through the single-unit removal hook. */
        return;
    } else if (dst && src->id == 12 && dst->kind >= 2 && dst->kind <= 5 &&
               (dst->tail[0] & 255)) {
        return;
    } else {
        handled(0x61);
    }
}

/* Hook only the native consumption call sites. Whole-record moves retain
 * their native clear semantics. */
void StackRemoveOne(unsigned where, unsigned index)
{
    Menu *m = *(Menu *volatile *)0x03006440;
    Item *it = where == BAG && index < 25 ? &bag()[index] :
               m ? slot(m, where, index) : 0;
    if (it && quantity(it) > 1) set_amount(it, quantity(it) - 1);
    else StackNativeRemove(where, index);
}
void StackClearBag(unsigned index)
{
    if (index < 25) set_amount(&bag()[index], quantity(&bag()[index]) - 1);
}

void StackIcon(int x, int y, const Item *it, unsigned flags)
{
    if (!(flags & 8) || (flags & 1) || !it) return;
    unsigned n = quantity(it);
    if (n > 1 && WORD(0x030028b4) < 126 && WORD(0x03002358) < 398)
        StackNumber(x + 1, y + 8, n, 0);
}
/* 16x16 popup frame in the native numeral OBJ palette 12, in 4bpp tile order. */
static const uint32_t amount_frame[] = {
    0xffffff00u, 0xccccccf0u, 0x333333cfu, 0x333333cfu,
    0x333333cfu, 0x333333cfu, 0x333333cfu, 0x333333cfu,
    0x00ffffffu, 0x0fccccccu, 0xfc333333u, 0xfc333333u,
    0xfc333333u, 0xfc333333u, 0xfc333333u, 0xfc333333u,
    0x333333cfu, 0x333333cfu, 0x333333cfu, 0x333333cfu,
    0x333333cfu, 0x333333cfu, 0xccccccf0u, 0xffffff00u,
    0xfc333333u, 0xfc333333u, 0xfc333333u, 0xfc333333u,
    0xfc333333u, 0xfc333333u, 0x0fccccccu, 0x00ffffffu,
};

void StackDrawAmount(const Menu *m)
{
    int x = m->x - 8, y = m->y <= 40 ? m->y + 8 : m->y - 24;
    if (x < 0 || x > 224 || y < 16 || y > 128 ||
        WORD(0x030028b4) >= 126 || WORD(0x03002358) >= 398)
        return;

    StackNumber(x + 5, y + 10, m->held.attributes, 0);
    unsigned count = WORD(0x030028b4), tile = WORD(0x030028b8);
    if (count >= 128 || tile > 1020 || WORD(0x03002358) >= 400 ||
        WORD(0x030028bc) != 0x06010000 || HALF(0x05000382) != 0x6fff ||
        HALF(0x05000398) != 0x479f)
        return;

    StackQueueCopy(amount_frame, (void *)(0x06010000 + tile * 32), sizeof amount_frame);
    volatile uint16_t *oam = (volatile uint16_t *)(0x03001330 + count * 8);
    oam[0] = y;
    oam[1] = x | 0x4000; /* Square 16x16, 4bpp. */
    oam[2] = tile | 0xc000;
    WORD(0x030028b4) = count + 1;
    WORD(0x030028b8) = tile + 4;
}

unsigned StackBagCount(unsigned id, const Item **found)
{
    const Item *items = bag();
    unsigned sum = 0;
    for (unsigned i = 0; i < 25; ++i)
        if (items[i].kind == 1 && items[i].id == id) {
            sum += quantity(&items[i]);
            if (found) *found = &items[i];
        }
    return sum;
}
