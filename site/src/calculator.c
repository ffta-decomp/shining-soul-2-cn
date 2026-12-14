#include <stdint.h>
typedef uint8_t u8; typedef int8_t s8; typedef uint16_t u16; typedef int16_t s16; typedef uint32_t u32; typedef int32_t s32;
static int input[80], output[32], rng_index;
static u8 combat_data[256]; static u8 *combat5B0=combat_data;
static u8 sub_0801DE60(void){return input[0];}
static s32 sub_0801E0AC(s32 unused,s32 index){u16 v=input[40+index];return v==7?8:v;}
static u32 sub_080008C8(void){return input[20] ? input[19] : (rng_index++==0 ? input[18] : input[19]);}
static void sub_0805865C(int x){} static void sub_0802247C(int x,int y){}
static u32 notify5B0(u16 x,u16 y){return 0;}
#ifndef SS2_EU_STRICT_BACKSTAB_H
#define SS2_EU_STRICT_BACKSTAB_H
#include <stdint.h>

enum { BACKSTAB_NONE = 0, BACKSTAB_INNER = 1, BACKSTAB_OUTER = 2 };

/* Native directions: down, down-left, left, up-left, up, up-right,
 * right, down-right. Positions retain their native 24.8 precision.
 * Include both side boundaries of the rear half-plane, excluding overlap. */
static inline unsigned StrictBackstabPoint(int32_t ax, int32_t ay,
                                           int32_t tx, int32_t ty,
                                           unsigned facing)
{
    int64_t dx = (int64_t)ax - tx, dy = (int64_t)ay - ty;
    int64_t depth, side;
    switch (facing) {
    case 0: depth = -dy;      side = dx;       break;
    case 1: depth = dx - dy;  side = dx + dy;  break;
    case 2: depth = dx;       side = dy;       break;
    case 3: depth = dx + dy;  side = dy - dx;  break;
    case 4: depth = dy;       side = -dx;      break;
    case 5: depth = dy - dx;  side = -dx - dy; break;
    case 6: depth = -dx;      side = -dy;      break;
    case 7: depth = -dx - dy; side = dx - dy;  break;
    default: return BACKSTAB_NONE;
    }
    if (depth < 0 || (!dx && !dy)) return BACKSTAB_NONE;
    if (side < 0) side = -side;
    /* Both nonzero bands currently receive the same native multiplier. */
    return side <= depth ? BACKSTAB_INNER : BACKSTAB_OUTER;
}
unsigned StrictBackstabEligible(const void *attacker, const void *target);
#endif
struct Atk5B0 { u8 pad0[0x10]; u16 kind; u8 pad12[0xA]; u16 dir; u8 pad1E[2]; u16 type; u8 pad22[4]; u16 skill; u16 magic; u8 pad2A[6]; u32 flags; u8 pad34[8]; u16 bonus; u8 pad3E[0x1A]; s16 base; u8 pad5A[2]; s16 evade; u8 pad5E[0x54]; u16 level; u8 padB4[0x6E]; u16 mind; u8 pad124[0x1C]; u8 *ctx; };
struct Tgt5B0 { u8 pad0[2]; u16 id; u8 pad4[4]; u16 dir; u8 padA[2]; u16 kind; u8 padE[6]; s32 x, y; u8 pad1C[0x1B2]; u16 defense; u8 pad1D0[0x48]; u16 resist[6]; };
static inline s32 inl_08021C74(u16 arg0, u16 arg1, u16 arg2) {
    u16 temp_r5;
    u16 var_r0;

    temp_r5 = arg0;
    var_r0 = (u16) ((s32) (((u32) ((((u16) sub_080008C8() % 50U) << 0x10) + 0x640000) >> 0x10) * ((s32) (temp_r5 * temp_r5 * 0xA) / (s32) (temp_r5 + arg1))) / (s32) arg2);
    var_r0 /= 10;
    if (var_r0 == 0) {
        var_r0 = 1;
    }
    return (s32) var_r0;
}
static inline u16 inl_08021CE4(u16 arg0, u16 arg1) {
    return ((arg1 + 0x64) * arg0) / 0x64;
}
static inline s32 inl_08021D00(u16 arg0, s32 arg1, u8 *base, s32 off) {
    u16 *arg2;
    s16 temp_r1;
    u16 var_r3;
    u32 temp_r0;

    var_r3 = arg1;
    arg2 = (u16 *)(base + off);
    temp_r0 = arg0 - 1;
    if (temp_r0 <= 6) {
        switch (temp_r0) {
        case 0:
            temp_r1 = arg2[0];
            break;
        case 1:
            temp_r1 = arg2[1];
            break;
        case 2:
            temp_r1 = arg2[2];
            break;
        case 3:
            temp_r1 = arg2[3];
            break;
        case 4:
            temp_r1 = arg2[4];
            break;
        case 5:
        case 6:
            temp_r1 = arg2[5];
            break;
        }
        var_r3 = (u16)((s32)(var_r3 * 0x1388) / (s32)((temp_r1 * temp_r1) + 0x9C4));
        if (var_r3 & 0x8000) {
            var_r3 = 1;
        }
    }
    return var_r3;
}
s32 sub_0801B58C(u8 *item, s32 stats, u16 value, u16 kind)
{
    s32 factor;
    switch (kind) {
    case 0:
        switch (item[0x9B]) {
        case 2:
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor + 10)) / 10;
            break;
        case 3:
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 2);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 2) + ((s16)value * ((u16)factor + 10)) / 10;
            break;
        case 1:
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
            break;
        }
        break;
    case 3:
        if (item[0x9B] == 2) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
        } else if (item[0x9B] == 4) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    case 2:
        if (item[0x9B] != 3) {
            if (item[0x9B] == 7) {
                factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
                value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
            }
        } else {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    case 5:
        if (item[0x9B] == 6) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
        } else if (item[0x9B] == 8) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    case 4:
        if (item[0x9B] == 4) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor * 8 + 100)) / 100;
        } else if (item[0x9B] == 5) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    case 7:
        if (item[0x9B] == 1) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
        } else if (item[0x9B] == 8) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 1) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    case 1: case 6: case 8:
        if (item[0x9B] == 5) {
            factor = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0);
            value = ((s32 (*)(s32, s32))sub_0801E0AC)(stats, 0) + ((s16)value * ((u16)factor + 10)) / 10;
        }
        break;
    }
    return value;
}
static __inline__ u16 BA74_def(s16 value, s32 stats, s32 i0, s32 i3)
{
    switch (sub_0801DE60()) {
    case 0:
        value = (value + sub_0801E0AC(stats, i0) * 2) * (sub_0801E0AC(stats, i0) + 10) / 10;
        break;
    case 3:
        value = (value + sub_0801E0AC(stats, i3) * 2) * (sub_0801E0AC(stats, i3) + 10) / 10;
        break;
    }
    return value;
}
s32 sub_0801E5B0(struct Atk5B0 *atk, struct Tgt5B0 *tgt, u8 *record, s32 noCrit)
{
    u8 *ctx;
    s32 defense;
    u16 divisor;
    s32 power;
    u16 attack;
    u16 mode;
    s32 extra;
    register u32 varianceWord;
    u16 variance;
    u16 firstDamage;
    u16 result;
    u32 damage;
    u16 resistance;
    u16 element;
    u16 *resists;
    u16 a, b;
    s32 d;

    ctx = atk->ctx;
    defense = tgt->defense;
    if (!noCrit) {
        if ((s32)(sub_080008C8() & 0x7F) <= atk->evade + 1) {
            sub_0805865C(0x27);
            sub_0802247C(tgt->x, tgt->y);
            divisor = 100;
        } else {
            sub_0805865C(0x1A);
            divisor = 200;
        }
    } else {
        divisor = 1000;
    }
    if (atk->type == 5) {
        mode = 0;
        switch (sub_0801DE60()) {
        case 0:
            if (atk->kind == 3)
                mode = 1;
            break;
        case 1:
            if (atk->kind != 5)
                break;
            goto mode3;
        case 2:
            if (atk->kind == 7)
                mode = 1;
            break;
        case 3:
            switch (atk->kind) {
            case 2:
                break;
            case 4:
                if (atk->level <= 4)
                    mode = 3;
                break;
            }
            break;
        case 4:
            if (atk->kind == 4) {
                mode = 2;
                extra = 2;
            }
        case 5:
            if (atk->kind == 6) {
            mode3:
                mode = 2;
                extra = 3;
            }
            break;
        case 6:
            break;
        case 7:
            if (atk->kind == 1)
                mode = 1;
            else if (atk->kind == 8) {
                mode = 2;
                extra = 5;
            }
            break;
        case 8:
        case 9:
            break;
        }
        switch (mode) {
        case 0:
            if (input[56] && sub_0801DE60() == 5 && atk->kind == 8) {
                int decay = input[58] > 1 && input[58] <= atk->skill + 1 ? input[58] - 1 : 0;
                power = (u16)((atk->base + ((s16)atk->bonus >> 2)) * (atk->skill + 8 - decay) / 8);
            } else {
                power = (u16)((atk->base + ((s16)atk->bonus >> 2)) * (atk->skill + 5) / 4);
            }
            break;
        case 1:
            power = (u16)((atk->base + ((s16)atk->bonus >> 2)) * (atk->skill + 18) / 20);
            break;
        case 2:
            power = (u16)((atk->base + ((s16)atk->bonus >> 2)) * (atk->skill + 8) / (extra + 5));
            break;
        case 3:
            power = (u16)(atk->base >> 2);
            break;
        }
    } else if (atk->flags & 0x200000) {
        power = (u16)((atk->base + ((s16)atk->bonus >> 2)) * (atk->magic + 10) * 8 / (atk->mind + 0x48));
    } else {
        power = (u16)atk->base;
    }
    output[4]=power; output[5]=divisor; if (!power && !defense) {output[31]=1; return 0;}
    result = inl_08021C74(power, defense, divisor); output[6]=result;
    if (ctx[*(u16 *)(ctx + 0x68) * 16 + 0x79] == 1) {
        {
            u32 fw = inl_08021D00(*(u16 *)(record + 0xBC), result, (u8 *)tgt, 0x218);

            fw <<= 16;
            result = fw >> 16;
            if ((s32)fw <= 0)
                result = 1;
        }
    }
    output[7]=result;
    if (!sub_0801DE60() && *(u16 *)(combat5B0 + 0x4C) && tgt->kind == 2) {
        u32 cur = result;
        result = inl_08021CE4(cur, sub_0801E0AC((s32)(combat5B0 + 0x30), 6) * 2 + 10);
        sub_0805865C(0x27);
    }
    if (sub_0801DE60() == 3 && *(u16 *)(combat5B0 + 0x44))
        notify5B0((tgt->id << 8) | 4, sub_0801E0AC((s32)(combat5B0 + 0x30), 4));
    if (sub_0801DE60() == 7 && *(u16 *)(combat5B0 + 0x50)) {
        if ((s16)atk->dir > 4)
            a = atk->dir - 8;
        else
            a = atk->dir;
        if ((s16)tgt->dir > 4)
            b = tgt->dir - 8;
        else
            b = tgt->dir;
        d = (s16)a - (s16)b;
        if (d < 0)
            d = -d;
        if (input[24] ? StrictBackstabPoint(input[25],input[26],0,0,tgt->dir) : d <= 1)
            result = (u16)((s16)result * (sub_0801E0AC((s32)(combat5B0 + 0x30), 7) * 3 + 10) / 10);
    }
    return result;
}
/* Browser ABI only. Arithmetic is extracted by build_calculator.py. Inputs
 * represent effective equipment/modifier sums, not a live GBA runtime. */
struct CalcStats {s16 f0,f2,f4,f6;};
struct CalcMod {s16 f0,f2,f4;u16 f8,fA;s16 f24[6];};
static void sub_0801B6F4(s16 *p,s32 delta){for(int i=0;i<6;i++)p[i]=(u16)(p[i]+delta);}
void set_input(int i,int value){if((unsigned)i<80)input[i]=value;}
int get_output(int i){return (unsigned)i<32?output[i]:0;}
int calculate(void){
    struct Atk5B0 actor={0}; struct Tgt5B0 target={0};
    u8 ctx[256]={0}, record[256]={0}, item[256]={0};
    struct CalcStats st={(s16)input[28],(s16)input[29],(s16)input[30],(s16)input[31]},*arg2=&st;
    struct CalcMod md={0},*arg3=&md; s32 arg4=0,x;
    for(int i=0;i<32;i++)output[i]=0;
    item[0x9B]=input[1];
    arg3->f0=input[34];arg3->f2=input[35];arg3->f4=input[36];
    arg3->f0+=sub_0801B58C(item,0,input[32],input[0]);
    arg3->f2+=BA74_def(input[50],0,4,3)+input[51];
    arg3->f2+=BA74_def(input[54],0,4,3)+input[55];
    arg3->f2+=BA74_def(input[52],0,3,2)+input[53];
    arg3->f0+=input[33];arg3->f0+=arg2->f0;
        if (arg2->f6 <= 0)
        arg2->f6 = 1;
    if (arg2->f4 <= 0)
        arg2->f4 = 0;
    arg3->fA += arg2->f6 * 3;
    {
        s32 t = arg2->f4;
        s32 u = t << 1;
        arg3->f8 += ((t << 3) + u) << 1;
    }
    switch (sub_0801DE60()) {
    case 0:
        x = ((s32 (*)(s32, s32))sub_0801E0AC)(arg4, 7);
        arg3->f0 += ((u16)x << 1) * (sub_0801E0AC(arg4, 7) + 20) / 20;
        break;
    case 2:
        arg3->f4 += sub_0801E0AC(arg4, 6) * 2;
        break;
    case 3:
        sub_0801B6F4(arg3->f24, sub_0801E0AC(arg4, 7) * 8);
        break;
    case 5:
        arg3->f4 += sub_0801E0AC(arg4, 3) * 2;
        break;
    case 7:
        arg3->f4 += sub_0801E0AC(arg4, 2) * 2;
        break;
    }

    if(arg3->f0<0)arg3->f0=0;
    if(arg3->f2<0)arg3->f2=0;
    if(arg3->f4<0)arg3->f4=0;
    output[0]=arg3->f0;output[1]=arg3->f2;output[2]=arg3->f4;
    output[3]=arg3->f8;output[11]=arg3->fA;
    actor.kind=input[1];actor.type=input[2];actor.base=input[27]?arg3->f0:input[3];
    actor.bonus=input[27]?arg2->f4:input[4];actor.skill=input[5];
    actor.magic=input[6];actor.mind=input[7];actor.level=input[8];actor.flags=input[9];
    actor.evade=input[27]?arg3->f4:input[10];actor.dir=input[11];actor.ctx=ctx;
    target.defense=input[12];target.kind=input[13];target.dir=input[14];
    for(int i=0;i<6;i++)target.resist[i]=input[16];
    ctx[0x79]=input[15]!=0;*(u16 *)(record+0xBC)=input[15];
    *(u16 *)(combat_data+0x4C)=input[21];*(u16 *)(combat_data+0x50)=input[22];
    *(u16 *)(combat_data+0x44)=0;
    rng_index=0;
    // Native denominator may be zero for synthetic zero-power / zero-defense inputs.
    // Expose an invalid state rather than invoking undefined division.
    if(!target.defense && !actor.base && !(actor.flags&0x200000)){output[31]=1;return 0;}
    u16 damage=sub_0801E5B0(&actor,&target,record,input[20]);
    output[8]=damage;
    // Packet amount is a 16-bit bitfield. This reviewed expression is extracted
    // separately and locked; source pointer packing is replaced by explicit ABI.
    if(!input[20] && actor.type==5 && actor.kind==8)damage=(s32)(damage*(input[23]+5))/10;
    output[9]=damage;
    // Race modifiers from ApplyPlayerAttackToEnemy: inputs are native /10 factors.
    if(!input[20]){
            if(input[38]==1 && input[37]!=0)
            damage=(s32)(damage*input[37])/10;
        if(input[38]==2 && input[39]!=0)
            damage=(s32)(damage*input[39])/10;
        if(input[0]==2) {
            if(input[38]==1)
                damage=(s32)(damage*((u16)sub_0801E0AC(0,4)*4+10))/10;
        }

    }
    output[10]=damage;
    return damage;
}
