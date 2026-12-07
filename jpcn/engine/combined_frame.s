/* Fixed simplified-Chinese AU2J profile only.
 * Replace the first eight bytes of 0x08008B18 with an absolute Thumb jump to
 * CombinedFrameBridge. This replays that complete native queue walker before
 * appending health bars and the bank owner indicator. See docs/implementation-handoff.md for the byte evidence.
 */
.syntax unified
.cpu arm7tdmi
.thumb

.section .text.enemy_hp_bridge, "ax", %progbits
.align 2
.global CombinedFrameBridge
.type CombinedFrameBridge, %function
.thumb_func
CombinedFrameBridge:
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
    bl WarehouseBrowserCollectIdle
    bl HealthbarDraw
    bl WarehouseAvatarDraw
#ifdef TITLE_INFO_ENABLED
    bl TitleInfoDraw
#endif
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
.size CombinedFrameBridge, . - CombinedFrameBridge

/* Keep native imports as real Thumb function symbols. Linker-script absolute
 * NOTYPE symbols can produce an ARM LDR-pc veneer, which does not interwork on
 * ARM7TDMI. These tail calls use BX explicitly and leave LR intact.
 */
.align 2
.global NativeQueueCopy
.type NativeQueueCopy, %function
.thumb_func
NativeQueueCopy:
    ldr r3, .Lqueue_copy
    bx r3
.align 2
.Lqueue_copy:
    .word 0x08001349
.size NativeQueueCopy, . - NativeQueueCopy

.align 2
.global NativeWorldToScene
.type NativeWorldToScene, %function
.thumb_func
NativeWorldToScene:
    /* r3 is the fourth projection argument, so use the scratch ip register. */
    push {r4}
    ldr r4, .Lworld_to_scene
    mov ip, r4
    pop {r4}
    bx ip
.align 2
.Lworld_to_scene:
    .word 0x0800B571
.size NativeWorldToScene, . - NativeWorldToScene
