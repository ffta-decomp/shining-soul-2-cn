#include "warehouse_browser.h"

#define SECTOR_BYTES 0x1000u
#define CHARACTER_BYTES 0xCACu
#define ASSOCIATED_BYTES 0x51Cu
#define STASH_OFFSET 0x2E8u
#define PAGE_OFFSET 0x72u
#define ITEMS_BYTES 0x4B0u
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
#define TAIL_BYTES 8u
#define TAIL_MAGIC 0x57424C31u
#else
#define TAIL_BYTES 0x200u
#endif
#define FAILURE 0xFFFFu
#define CONTEXT_MAGIC 0x57425232u

struct Owner {
    u32 primary_crc, associated_crc;
    u16 name[8];
    u16 character_class, appearance;
    u16 pages;
    u8 known, valid;
    u8 *dirty;
};
struct Browser {
    u32 magic;
    u32 active, selected;
    u8 open, page_keys;
    u32 ui_state;
    union { u16 caption[32]; u32 tiles[32]; } avatar;
    u16 avatar_palette[16];
    u32 palette_key;
    u16 palette_lease, palette_selector;
    u32 palette_owner;
    struct Owner owners[8];
};
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
_Static_assert(sizeof(struct Browser) <= 512u, "bounded lazy browser");
#ifndef WAREHOUSE_BROWSER_HOST_TEST
_Static_assert(sizeof(void *) == 4u && TAIL_BYTES == 8u, "ARM owner tail");
#endif
#else
_Static_assert(sizeof(struct Browser) <= TAIL_BYTES, "bounded character-owned tail");
#endif
_Static_assert(__builtin_offsetof(struct Browser, ui_state) == 16u, "key state fits the existing context");
_Static_assert(__builtin_offsetof(struct Browser, avatar) % 4u == 0u, "tile queue source alignment");
_Static_assert(__builtin_offsetof(struct Browser, avatar_palette) % 4u == 0u, "palette queue source alignment");

static void copy_bytes(void *destination, const void *source, u32 bytes)
{
    u8 *d = (u8 *)destination;
    const u8 *s = (const u8 *)source;
    while (bytes--)
        *d++ = *s++;
}

static void fill_bytes(void *destination, u8 value, u32 bytes)
{
    u8 *d = (u8 *)destination;
    while (bytes--)
        *d++ = value;
}

static u16 read16(const u8 *p)
{
    return (u16)(p[0] | (u16)p[1] << 8);
}

static u32 read32(const u8 *p)
{
    return (u32)p[0] | (u32)p[1] << 8 | (u32)p[2] << 16 | (u32)p[3] << 24;
}

static void write16(u8 *p, u16 value)
{
    p[0] = (u8)value;
    p[1] = (u8)(value >> 8);
}

static void write32(u8 *p, u32 value)
{
    p[0] = (u8)value;
    p[1] = (u8)(value >> 8);
    p[2] = (u8)(value >> 16);
    p[3] = (u8)(value >> 24);
}

static u8 sum_complement(const u8 *p, u32 size)
{
    u32 sum = 0;
    while (size--)
        sum += *p++;
    return (u8)~sum;
}

static u32 crc32(const u8 *bytes, u32 size, u32 zero_offset, u32 zero_size)
{
    u32 crc = 0xFFFFFFFFu;
    u32 index;
    for (index = 0; index < size; ++index) {
        u32 value = (index >= zero_offset && index - zero_offset < zero_size) ? 0u : bytes[index];
        u32 bit;
        crc ^= value;
        for (bit = 0; bit < 8u; ++bit)
            crc = (crc >> 1) ^ ((0u - (crc & 1u)) & 0xEDB88320u);
    }
    return ~crc;
}

static u8 *character(void)
{
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    return WarehouseBrowserHostCharacter;
#else
    u32 address = *(volatile u32 *)0x03003580u;
    if ((address & 3u) || address < 0x02000010u || address > 0x02040000u - CHARACTER_BYTES - TAIL_BYTES)
        return (u8 *)0;
    /* Native heap header: allocated bit in prev, next physical header at+4.
     * Reject old savestate heaps whose character block predates our tail. */
    {
        u32 header=address-16u;
        u32 next=*(volatile u32 *)(header+4u);
        if(!(*(volatile u32 *)header & 0x80000000u) || (next & 3u) ||
           next < address + CHARACTER_BYTES + TAIL_BYTES || next > 0x0203FFF0u ||
           (*(volatile u32 *)next & 0x7FFFFFFFu) != header)
            return (u8 *)0;
    }
    return (u8 *)address;
#endif
}

static u8 *associated(void)
{
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    return WarehouseBrowserHostAssociated;
#else
    u32 address = *(volatile u32 *)0x030042D0u;
    if ((address & 3u) || address < 0x02000000u || address > 0x02040000u - ASSOCIATED_BYTES)
        return (u8 *)0;
    return (u8 *)address;
#endif
}

static u8 *ground_items(void)
{
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    return WarehouseBrowserHostGroundItems;
#else
    u32 address = *(volatile u32 *)0x03005E18u;
    if ((address & 3u) || address < 0x02000000u || address > 0x02040000u - 0x200u)
        return (u8 *)0;
    return (u8 *)address;
#endif
}

#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
static void store_context(struct Browser *ctx)
{
    u8 *save=character();
    if(!save) return;
    /* Byte copies keep the 32-bit ARM layout and avoid unaligned host pointers. */
    copy_bytes(save+CHARACTER_BYTES+4u,&ctx,sizeof(ctx));
    write32(save+CHARACTER_BYTES,TAIL_MAGIC);
}
static struct Browser *context(void)
{
    u8 *save=character(); struct Browser *ctx;
    if(!save || read32(save+CHARACTER_BYTES)!=TAIL_MAGIC) return (struct Browser *)0;
    copy_bytes(&ctx,save+CHARACTER_BYTES+4u,sizeof(ctx));
    if(!ctx) return ctx;
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    if(!WarehouseBrowserHostAllocationValid(ctx,sizeof(*ctx))) return (struct Browser *)0;
#else
    {
        u32 address=(u32)ctx,next,header;
        if((address&3u) || address<0x02000010u || address>0x02040000u-sizeof(*ctx)) return (struct Browser *)0;
        header=address-16u; next=*(volatile u32 *)(header+4u);
        if(!(*(volatile u32 *)header&0x80000000u) || (next&3u) ||
           next<address+sizeof(*ctx) || next>0x0203FFF0u ||
           (*(volatile u32 *)next&0x7FFFFFFFu)!=header) return (struct Browser *)0;
    }
#endif
    return ctx->magic==CONTEXT_MAGIC ? ctx : (struct Browser *)0;
}
static u32 pending_context(const struct Browser *ctx)
{
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    return WarehouseBrowserHostSourcePending(ctx,sizeof(*ctx));
#else
    u32 count=*(volatile u32 *)0x030023F8u;
    u32 queue=*(volatile u32 *)0x030023FCu,index,base=(u32)ctx;
    if(!count) return 0;
    if(count>400u || (queue&3u) || queue<0x02000000u || queue>0x02040000u-count*12u) return 1;
    for(index=0;index<count;++index) {
        const volatile u32 *entry=(const volatile u32 *)(queue+index*12u);
        u32 source=entry[0],bytes=(entry[2]&0x7FFFFFFFu)&~3u;
        if(bytes && (source<=base ? base-source<bytes : source-base<sizeof(*ctx))) return 1;
    }
    return 0;
#endif
}
void WarehouseBrowserCollectIdle(void)
{
    struct Browser *ctx=context(); u32 n;
    if(!ctx || ctx->open) return; /* open1, or pinned/destroying2 */
    for(n=0;n<8u;++n) if(ctx->owners[n].dirty) return;
    if(pending_context(ctx)) return;
    WarehouseBrowserAvatarRelease();
    store_context((struct Browser *)0);
    WarehouseBrowserNativeFree(ctx);
}
#else
static struct Browser *context(void)
{
    u8 *save = character();
    return save ? (struct Browser *)(void *)(save + CHARACTER_BYTES) : (struct Browser *)0;
}
#endif
static u32 pages_valid(u32 pages) { return pages >= 1u && pages <= 5u; }
static void release_pair(void *a,void *b) { if(a) WarehouseBrowserNativeFree(a); if(b) WarehouseBrowserNativeFree(b); }
static u32 pair_valid(const u8 *a,const u8 *b)
{
    return a[CHARACTER_BYTES] == sum_complement(a,CHARACTER_BYTES) &&
           b[ASSOCIATED_BYTES] == sum_complement(b,ASSOCIATED_BYTES) &&
           pages_valid(read16(a + PAGE_OFFSET));
}
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
void WarehouseBrowserInitialize(void) { store_context((struct Browser *)0); }
void WarehouseBrowserReset(void)
{
    struct Browser *ctx=context(); u32 n;
    if(!ctx) { store_context((struct Browser *)0); return; }
    /* Pin and stop new renderer submissions before yielding for VBlank. */
    ctx->open=2u;
    while(pending_context(ctx)) WarehouseBrowserNativeYield();
    WarehouseBrowserAvatarRelease();
    for(n=0;n<8u;++n) if(ctx->owners[n].dirty) WarehouseBrowserNativeFree(ctx->owners[n].dirty);
    store_context((struct Browser *)0);
    WarehouseBrowserNativeFree(ctx);
}
#else
void WarehouseBrowserInitialize(void)
{
    struct Browser *ctx = context();
    if(ctx) fill_bytes(ctx,0,TAIL_BYTES);
}
void WarehouseBrowserReset(void)
{
    struct Browser *ctx = context();
    u32 n;
    if(!ctx || ctx->magic != CONTEXT_MAGIC) return;
    WarehouseBrowserAvatarRelease();
    for(n=0;n<8u;++n) if(ctx->owners[n].dirty) WarehouseBrowserNativeFree(ctx->owners[n].dirty);
    fill_bytes(ctx,0,TAIL_BYTES);
}
#endif
u32 WarehouseBrowserOpen(void *manager)
{
    struct Browser *ctx=context();
    u8 *save=character();
    u8 *m=manager;
    u32 slot;
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
    if(!save || !m || read32(m)!=4u || read32(save+CHARACTER_BYTES)!=TAIL_MAGIC) return 0;
#else
    if(!ctx || !m || read32(m)!=4u) return 0;
#endif
    slot=read16(save+0x14u);
    if(slot>=8u || !pages_valid(read16(save+PAGE_OFFSET))) return 0;
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
    if(!ctx) {
        ctx=WarehouseBrowserNativeAllocate(sizeof(*ctx));
        if(!ctx) return 0;
        fill_bytes(ctx,0,sizeof(*ctx)); ctx->magic=CONTEXT_MAGIC; ctx->active=slot;
        store_context(ctx);
    }
#endif
    if(ctx->magic!=CONTEXT_MAGIC) {        fill_bytes(ctx,0,TAIL_BYTES);
        ctx->magic=CONTEXT_MAGIC; ctx->active=slot;
    }
    if(ctx->active!=slot) return 0;
    ctx->selected=slot; ctx->open=1; ctx->page_keys=0;
    ctx->owners[slot].known=ctx->owners[slot].valid=1;
    ctx->owners[slot].character_class=read16(save+0x10u);
    ctx->owners[slot].appearance=read16(save+0x12u);
    ctx->owners[slot].pages=read16(save+PAGE_OFFSET);
    copy_bytes(ctx->owners[slot].name,save,16);
    copy_bytes(m+0x104u,save+STASH_OFFSET,ITEMS_BYTES);
    write32(m+0x48u,ctx->owners[slot].pages);
    return 1;
}
u32 WarehouseBrowserReady(void *manager)
{
    struct Browser *ctx=context();
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
    return ctx && ctx->magic==CONTEXT_MAGIC && ctx->open==1u && manager && read32(manager)==4u;
#else
    return ctx && ctx->magic==CONTEXT_MAGIC && ctx->open && manager && read32(manager)==4u;
#endif
}
u16 *WarehouseBrowserCaption(void) { struct Browser *c=context(); return c && c->magic==CONTEXT_MAGIC ? c->avatar.caption : (u16 *)0; }
u32 *WarehouseBrowserUiState(void) { struct Browser *c=context(); return c && c->magic==CONTEXT_MAGIC ? &c->ui_state : (u32 *)0; }
u8 *WarehouseBrowserPageKeys(void)
{
    struct Browser *ctx = context();
    return ctx && ctx->magic == CONTEXT_MAGIC ? &ctx->page_keys : (u8 *)0;
}

u32 WarehouseBrowserOwner(void) { struct Browser *c=context(); return c && c->magic==CONTEXT_MAGIC ? c->selected : 8u; }
u32 WarehouseBrowserCurrentSlot(void) { struct Browser *c=context(); return c && c->magic==CONTEXT_MAGIC ? c->active : 8u; }
u32 WarehouseBrowserPages(u32 owner)
{
    struct Browser *c=context();
    if(!c || c->magic!=CONTEXT_MAGIC || owner>=8u || !c->owners[owner].valid) return 0;
    /* Native own-page purchases immediately update live character+72. */
    return owner==c->active ? read16(character()+PAGE_OFFSET) : c->owners[owner].pages;
}
u32 WarehouseBrowserCreatedMask(void)
{
    struct Browser *c=context(); u32 n,mask=0;
    if(c && c->magic==CONTEXT_MAGIC) for(n=0;n<8u;++n) if(c->owners[n].valid) mask |= 1u<<n;
    return mask;
}
const u16 *WarehouseBrowserName(void)
{
    struct Browser *c=context();
    return c && c->magic==CONTEXT_MAGIC && c->selected<8u ? c->owners[c->selected].name : (const u16 *)0;
}
static void flush_window(struct Browser *ctx,u8 *m)
{
    struct Owner *owner=&ctx->owners[ctx->selected];
    if(ctx->selected==ctx->active) {
        copy_bytes(character()+STASH_OFFSET,m+0x104u,ITEMS_BYTES);
        if(pages_valid(read32(m+0x48u))) {
            owner->pages=(u16)read32(m+0x48u);
            write16(character()+PAGE_OFFSET,owner->pages);
        }
    } else if(owner->dirty) copy_bytes(owner->dirty,m+0x104u,ITEMS_BYTES);
}
u32 WarehouseBrowserPrepareMutation(void *manager)
{
    struct Browser *ctx=context(); struct Owner *owner;
    if(!WarehouseBrowserReady(manager)) return 0;
    if(ctx->selected==ctx->active) return 1;
    owner=&ctx->owners[ctx->selected];
    if(!owner->dirty) {
        owner->dirty=WarehouseBrowserNativeAllocate(ITEMS_BYTES);
        if(!owner->dirty) return 0;
        copy_bytes(owner->dirty,(u8 *)manager+0x104u,ITEMS_BYTES);
    }
    return 1;
}
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
u32 WarehouseBrowserSelect(void *manager,u32 slot)
{
    struct Browser *ctx=context(); struct Owner *owner; u8 *m=manager,*buffer=(u8 *)0;
    const u8 *items; u32 associated_crc;
    if(!WarehouseBrowserReady(manager) || slot>=8u) return 0;
    if(!((!read16(m+0xF4u) && read32(m+0x1Cu)==22u) ||
         (read16(m+0xF4u) && read32(m+0x1Cu)==0u))) return 0;
    if(slot==ctx->selected) return 1;
    owner=&ctx->owners[slot];
    if(slot==ctx->active) items=character()+STASH_OFFSET;
    else if(owner->dirty) items=owner->dirty;
    else {
        if(owner->known && !owner->valid) return 0;
        buffer=WarehouseBrowserNativeAllocate(SECTOR_BYTES);
        if(!buffer) return 0;
        WarehouseBrowserNativeRead(slot+8u,0,buffer,ASSOCIATED_BYTES+1u);
        if(buffer[ASSOCIATED_BYTES]!=sum_complement(buffer,ASSOCIATED_BYTES)) goto invalid;
        associated_crc=crc32(buffer,ASSOCIATED_BYTES,0,0);
        WarehouseBrowserNativeRead(slot,0,buffer,SECTOR_BYTES);
        if(buffer[CHARACTER_BYTES]!=sum_complement(buffer,CHARACTER_BYTES) || !pages_valid(read16(buffer+PAGE_OFFSET))) goto invalid;
        owner->known=owner->valid=1; owner->pages=read16(buffer+PAGE_OFFSET);
        owner->associated_crc=associated_crc; owner->primary_crc=crc32(buffer,CHARACTER_BYTES,0,0);
        copy_bytes(owner->name,buffer,16); owner->character_class=read16(buffer+0x10u); owner->appearance=read16(buffer+0x12u);
        items=buffer+STASH_OFFSET;
    }
    WarehouseBrowserAvatarRelease(); flush_window(ctx,m); copy_bytes(m+0x104u,items,ITEMS_BYTES);
    ctx->selected=slot;
    if(slot==ctx->active) owner->pages=read16(character()+PAGE_OFFSET);
    write32(m+0x48u,owner->pages); write32(m+0x44u,0);
    if(buffer) WarehouseBrowserNativeFree(buffer);
    return 1;
invalid:
    owner->known=1; owner->valid=0; WarehouseBrowserNativeFree(buffer); return 0;
}
#else
u32 WarehouseBrowserSelect(void *manager,u32 slot)
{
    struct Browser *ctx=context(); struct Owner *owner; u8 *m=manager;
    u8 *a=(u8 *)0,*b=(u8 *)0; const u8 *items;
    if(!WarehouseBrowserReady(manager) || slot>=8u) return 0;
    /* Active bag ownership survives an owner switch. Bank-held source13
     * retains its original staged owner until the item has been placed. */
    if(!((!read16(m+0xF4u) && read32(m+0x1Cu)==22u) ||
         (read16(m+0xF4u) && read32(m+0x1Cu)==0u))) return 0;
    if(slot==ctx->selected) return 1;
    owner=&ctx->owners[slot];
    if(slot==ctx->active) items=character()+STASH_OFFSET;
    else if(owner->dirty) items=owner->dirty;
    else {
        if(owner->known && !owner->valid) return 0;
        a=WarehouseBrowserNativeAllocate(SECTOR_BYTES); b=WarehouseBrowserNativeAllocate(SECTOR_BYTES);
        if(!a || !b) { release_pair(a,b); return 0; }
        WarehouseBrowserNativeRead(slot,0,a,SECTOR_BYTES);
        WarehouseBrowserNativeRead(slot+8u,0,b,SECTOR_BYTES);
        owner->known=1;
        if(!pair_valid(a,b)) { owner->valid=0; release_pair(a,b); return 0; }
        owner->valid=1; owner->pages=read16(a+PAGE_OFFSET);
        owner->primary_crc=crc32(a,CHARACTER_BYTES,0,0);
        owner->associated_crc=crc32(b,ASSOCIATED_BYTES,0,0);
        copy_bytes(owner->name,a,16);
        owner->character_class=read16(a+0x10u);
        owner->appearance=read16(a+0x12u);
        items=a+STASH_OFFSET;
    }
    WarehouseBrowserAvatarRelease();
    flush_window(ctx,m);
    copy_bytes(m+0x104u,items,ITEMS_BYTES);
    ctx->selected=slot;
    if(slot==ctx->active) owner->pages=read16(character()+PAGE_OFFSET);
    write32(m+0x48u,owner->pages);
    write32(m+0x44u,0);
    release_pair(a,b);
    return 1;
}
#endif
void WarehouseBrowserClose(void *manager)
{
    struct Browser *ctx=context(); u8 *m=manager;
    if(!WarehouseBrowserReady(manager)) return;
    WarehouseBrowserAvatarRelease();
    flush_window(ctx,m);
    copy_bytes(m+0x104u,character()+STASH_OFFSET,ITEMS_BYTES);
    write32(m+0x48u,read16(character()+PAGE_OFFSET));
    ctx->selected=ctx->active; ctx->open=0;
}
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
u32 WarehouseBrowserSave(void)
{
    struct Browser *ctx=context(); u8 *save=character(),*state=associated(),*ground=ground_items(),*buffer;
    u32 slot,n,result=FAILURE;
    if(!save || !state || !ground) return FAILURE;
    slot=read16(save+0x14u);
    if(slot>=8u || !pages_valid(read16(save+PAGE_OFFSET)) || (ctx && ctx->open)) return FAILURE;
    buffer=WarehouseBrowserNativeAllocate(SECTOR_BYTES);
    if(!buffer) return FAILURE;
    if(ctx) ctx->open=2u; /* Pin across native calls; collector cannot race. */
    if(ctx) for(n=0;n<8u;++n) if(ctx->owners[n].dirty) {
        struct Owner *owner=&ctx->owners[n];
        if(n==slot || !owner->valid || !pages_valid(owner->pages)) goto done;
        WarehouseBrowserNativeRead(n+8u,0,buffer,ASSOCIATED_BYTES+1u);
        if(buffer[ASSOCIATED_BYTES]!=sum_complement(buffer,ASSOCIATED_BYTES) ||
           crc32(buffer,ASSOCIATED_BYTES,0,0)!=owner->associated_crc) goto done;
        WarehouseBrowserNativeRead(n,0,buffer,SECTOR_BYTES);
        if(buffer[CHARACTER_BYTES]!=sum_complement(buffer,CHARACTER_BYTES) ||
           crc32(buffer,CHARACTER_BYTES,0,0)!=owner->primary_crc) goto done;
    }
    copy_bytes(state+0x1DCu,ground,0x200u);
    WarehouseBrowserNativeRead(slot,0,buffer,SECTOR_BYTES);
    copy_bytes(buffer,save,CHARACTER_BYTES); buffer[CHARACTER_BYTES]=sum_complement(buffer,CHARACTER_BYTES);
    if((WarehouseBrowserNativeProgram(slot,buffer)&0xFFFFu) || WarehouseBrowserNativeVerify(slot,buffer)) goto done;
    WarehouseBrowserNativeRead(slot+8u,0,buffer,SECTOR_BYTES);
    copy_bytes(buffer,state,ASSOCIATED_BYTES); buffer[ASSOCIATED_BYTES]=sum_complement(buffer,ASSOCIATED_BYTES);
    if((WarehouseBrowserNativeProgram(slot+8u,buffer)&0xFFFFu) || WarehouseBrowserNativeVerify(slot+8u,buffer)) goto done;
    if(ctx) for(n=0;n<8u;++n) if(ctx->owners[n].dirty) {
        struct Owner *owner=&ctx->owners[n];
        WarehouseBrowserNativeRead(n,0,buffer,SECTOR_BYTES);
        copy_bytes(buffer+STASH_OFFSET,owner->dirty,ITEMS_BYTES); write16(buffer+PAGE_OFFSET,owner->pages);
        buffer[CHARACTER_BYTES]=sum_complement(buffer,CHARACTER_BYTES);
        if((WarehouseBrowserNativeProgram(n,buffer)&0xFFFFu) || WarehouseBrowserNativeVerify(n,buffer)) goto done;
        owner->primary_crc=crc32(buffer,CHARACTER_BYTES,0,0);
        WarehouseBrowserNativeFree(owner->dirty); owner->dirty=(u8 *)0;
    }
    result=0;
done:
    WarehouseBrowserNativeFree(buffer);
    if(ctx) ctx->open=0;
    if(!result) WarehouseBrowserCollectIdle();
    return result;
}
u32 WarehouseBrowserLoad(u32 slot)
{
    u8 *save=character(),*state=associated(),*a,*b; u32 result=0;
    if(slot>=8u || !save || !state) return 0;
    a=WarehouseBrowserNativeAllocate(SECTOR_BYTES);
    if(!a) return 2u; /* Bridge yields/retries without retaining scratch. */
    b=WarehouseBrowserNativeAllocate(0x520u);
    if(!b) { WarehouseBrowserNativeFree(a); return 2u; }
    WarehouseBrowserNativeRead(slot,0,a,SECTOR_BYTES); WarehouseBrowserNativeRead(slot+8u,0,b,ASSOCIATED_BYTES+1u);
    if(!pair_valid(a,b)) goto done;
    WarehouseBrowserReset(); copy_bytes(save,a,CHARACTER_BYTES); copy_bytes(state,b,ASSOCIATED_BYTES); result=1;
done: release_pair(a,b); return result;
}
#else
u32 WarehouseBrowserSave(void)
{
    struct Browser *ctx=context(); u8 *save=character(),*state=associated(),*ground=ground_items();
    u8 *a,*b; u32 slot,n; u32 result=FAILURE;
    if(!save || !state || !ground) return FAILURE;
    slot=read16(save+0x14u);
    if(slot>=8u || !pages_valid(read16(save+PAGE_OFFSET)) || (ctx->magic==CONTEXT_MAGIC && ctx->open)) return FAILURE;
    a=WarehouseBrowserNativeAllocate(SECTOR_BYTES); b=WarehouseBrowserNativeAllocate(SECTOR_BYTES);
    if(!a || !b) { release_pair(a,b); return FAILURE; }
    /* Finish every foreign owner preflight before the first physical write. */
    if(ctx->magic==CONTEXT_MAGIC) for(n=0;n<8u;++n) if(ctx->owners[n].dirty) {
        struct Owner *owner=&ctx->owners[n];
        if(n==slot || !owner->valid || !pages_valid(owner->pages)) goto done;
        WarehouseBrowserNativeRead(n,0,a,SECTOR_BYTES); WarehouseBrowserNativeRead(n+8u,0,b,SECTOR_BYTES);
        if(!pair_valid(a,b) || crc32(a,CHARACTER_BYTES,0,0)!=owner->primary_crc ||
           crc32(b,ASSOCIATED_BYTES,0,0)!=owner->associated_crc) goto done;
    }
    copy_bytes(state+0x1DCu,ground,0x200u);
    WarehouseBrowserNativeRead(slot,0,a,SECTOR_BYTES); WarehouseBrowserNativeRead(slot+8u,0,b,SECTOR_BYTES);
    copy_bytes(a,save,CHARACTER_BYTES); copy_bytes(b,state,ASSOCIATED_BYTES);
    a[CHARACTER_BYTES]=sum_complement(a,CHARACTER_BYTES); b[ASSOCIATED_BYTES]=sum_complement(b,ASSOCIATED_BYTES);
    if((WarehouseBrowserNativeProgram(slot,a)&0xFFFFu) || WarehouseBrowserNativeVerify(slot,a) ||
       (WarehouseBrowserNativeProgram(slot+8u,b)&0xFFFFu) || WarehouseBrowserNativeVerify(slot+8u,b)) goto done;
    if(ctx->magic==CONTEXT_MAGIC) for(n=0;n<8u;++n) if(ctx->owners[n].dirty) {
        struct Owner *owner=&ctx->owners[n];
        WarehouseBrowserNativeRead(n,0,a,SECTOR_BYTES);
        copy_bytes(a+STASH_OFFSET,owner->dirty,ITEMS_BYTES); write16(a+PAGE_OFFSET,owner->pages);
        a[CHARACTER_BYTES]=sum_complement(a,CHARACTER_BYTES);
        if((WarehouseBrowserNativeProgram(n,a)&0xFFFFu) || WarehouseBrowserNativeVerify(n,a)) goto done;
        owner->primary_crc=crc32(a,CHARACTER_BYTES,0,0);
        WarehouseBrowserNativeFree(owner->dirty); owner->dirty=(u8 *)0;
    }
    result=0;
done: release_pair(a,b); return result;
}
u32 WarehouseBrowserLoad(u32 slot)
{
    u8 *save=character(),*state=associated(),*a,*b; u32 result=0;
    if(slot>=8u || !save || !state) return 0;
    while((a=WarehouseBrowserNativeAllocate(SECTOR_BYTES))==(u8 *)0) WarehouseBrowserNativeYield();
    while((b=WarehouseBrowserNativeAllocate(SECTOR_BYTES))==(u8 *)0) WarehouseBrowserNativeYield();
    WarehouseBrowserNativeRead(slot,0,a,SECTOR_BYTES); WarehouseBrowserNativeRead(slot+8u,0,b,SECTOR_BYTES);
    if(!pair_valid(a,b)) goto done;
    WarehouseBrowserReset();
    copy_bytes(save,a,CHARACTER_BYTES); copy_bytes(state,b,ASSOCIATED_BYTES); result=1;
done: release_pair(a,b); return result;
}

#endif
/* Palette leases require both native enemy and object registries
 * to return the same physical OBJ bank4..6.
 * A ROM palette pointer is a distinct key from native u16 enemy species IDs.
 * Upload remains the frame renderer's responsibility after collision checks.
 */
u32 WarehouseBrowserClass(void)
{
    struct Browser *c=context();
    if(!c || c->magic!=CONTEXT_MAGIC || c->selected>=8u) return 0xFFFFu;
    return c->selected==c->active ? read16(character()+0x10u) : c->owners[c->selected].character_class;
}
u32 WarehouseBrowserAppearance(void)
{
    struct Browser *c=context();
    if(!c || c->magic!=CONTEXT_MAGIC || c->selected>=8u) return 0xFFFFu;
    return c->selected==c->active ? read16(character()+0x12u) : c->owners[c->selected].appearance;
}
u8 *WarehouseBrowserAvatarTiles(void)
{
    struct Browser *c=context();
    return c && c->magic==CONTEXT_MAGIC ? (u8 *)c->avatar.tiles : (u8 *)0;
}
u16 *WarehouseBrowserAvatarPalette(void)
{
    struct Browser *c=context();
    return c && c->magic==CONTEXT_MAGIC ? c->avatar_palette : (u16 *)0;
}
static u32 palette_registry_current(const struct Browser *c,u32 objects)
{
    if(c->palette_lease<4u || c->palette_lease>6u) return 0;
#ifdef WAREHOUSE_BROWSER_HOST_TEST
    return WarehouseBrowserHostPaletteMatches(c->palette_lease,c->palette_key,c->palette_selector,objects);
#else
    {
        u32 index=c->palette_lease-4u;
        volatile u32 *record=(volatile u32 *)((objects ? 0x03005DC0u : 0x030057C0u)+index*12u);
        u32 mask=*(volatile u32 *)(objects ? 0x03005DBCu : 0x030057B8u);
        return (mask & (1u<<index)) &&
               record[0]==c->palette_key && record[1]==c->palette_selector && record[2];
    }
#endif
}
void WarehouseBrowserAvatarRelease(void)
{
    struct Browser *c=context();
    if(!c || c->magic!=CONTEXT_MAGIC) return;
    if(palette_registry_current(c,0u))
        WarehouseBrowserNativePaletteRelease(c->palette_lease);
    if(palette_registry_current(c,1u))
        WarehouseBrowserNativeObjectPaletteRelease(c->palette_lease);
    c->palette_lease=0xFFFFu; c->palette_key=0;
    c->palette_selector=0; c->palette_owner=8u;
}
u32 WarehouseBrowserAvatarAcquire(u32 key,u16 selector)
{
    struct Browser *c=context(); u16 lease,object_lease;
    if(!c || c->magic!=CONTEXT_MAGIC ||
#ifdef WAREHOUSE_BROWSER_LAZY_CONTEXT
       c->open!=1u ||
#else
       !c->open ||
#endif
       (key&3u) || key<0x08000000u || key>0x09FFFFE0u) return 0xFFFFu;
    if(palette_registry_current(c,0u) && palette_registry_current(c,1u) && c->palette_key==key &&
       c->palette_selector==selector && c->palette_owner==c->selected) return c->palette_lease;
    WarehouseBrowserAvatarRelease();
    /* Both independent native registries map their handles to OBJ banks4..6.
     * Lease both so neither domain can allocate our bank behind the other.
     * Different selected banks are a conservative failure, never forced. */
    object_lease=WarehouseBrowserNativeObjectPaletteAcquire(key,selector);
    lease=WarehouseBrowserNativePaletteAcquire(key,selector);
    if(lease<4u || lease>6u || object_lease!=lease) {
        if(lease>=4u && lease<=6u) WarehouseBrowserNativePaletteRelease(lease);
        if(object_lease>=4u && object_lease<=6u) WarehouseBrowserNativeObjectPaletteRelease(object_lease);
        return 0xFFFFu;
    }
    c->palette_key=key; c->palette_selector=selector;
    c->palette_owner=c->selected; c->palette_lease=lease;
    return lease;
}
