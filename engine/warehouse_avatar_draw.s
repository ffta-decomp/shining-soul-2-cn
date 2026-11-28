/* Fixed simplified-Chinese AU2J profile only.
 * Replace the first eight bytes of 0x08008B18 with an absolute Thumb jump to
 * WarehouseAvatarFrameBridge. This replays that complete native queue walker before
 * appending the warehouse owner indicator. See docs/implementation-handoff.md for the byte evidence.
 */
.syntax unified
.cpu arm7tdmi
.thumb

.section .text.warehouse_avatar_draw, "ax", %progbits
.align 2
.global WarehouseAvatarFrameBridge
.type WarehouseAvatarFrameBridge, %function
.thumb_func
WarehouseAvatarFrameBridge:
    push {r4, lr}
    ldr r0, .Ldraw_head
    ldr r4, [r0]
    cmp r4, #0
    beq .Lnative_done
.Lnative_next:
    movs r0, r4
    ldr r3, .Lnative_emit
    bl .Lcall_r3
    ldr r4, [r4, #4]
    cmp r4, #0
    bne .Lnative_next
.Lnative_done:
    /* Legacy frame service can arrive with SP == 4 (mod 8). Only the new C
     * boundary needs AAPCS alignment; restore the exact native stack after it.
     * r4's native value is already saved and Clang preserves this temporary.
     */
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    bl WarehouseAvatarDraw
    mov sp, r4
    pop {r4}
    pop {r0}
    bx r0
.Lcall_r3:
    bx r3
.align 2
.Ldraw_head:
    .word 0x03002960
.Lnative_emit:
    .word 0x080075AD
.size WarehouseAvatarFrameBridge, . - WarehouseAvatarFrameBridge
