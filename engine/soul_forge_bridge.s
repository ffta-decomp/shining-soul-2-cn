/* Shared item-menu input wrapper. Replay the regional native prologue
 * before resuming the game's handler.
 */
.syntax unified
.cpu arm7tdmi
.thumb

.section .text.soul_forge_bridge, "ax", %progbits
.align 2
.global SoulForgeInputBridge
.type SoulForgeInputBridge, %function
.thumb_func
SoulForgeInputBridge:
    push {r4, lr}
    .ifndef SS2_AU2P_SOUL_FORGE
    /* The native task ABI only guarantees word alignment. The new Clang C
     * boundaries need eight-byte alignment, with the exact old SP restored.
     */
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
#ifdef SOUL_ACCESSORY_ENABLED
    bl SoulAccessoryBeforeInput
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
#endif
    bl SoulForgeBeforeInput
    mov sp, r4

    .endif
    bl .Lnative_entry

    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
    bl SoulForgeAfterInput
#ifdef SOUL_ACCESSORY_ENABLED
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
    bl SoulAccessoryAfterInput
#endif
    mov sp, r4
    pop {r4}
    pop {r0}
    bx r0

.Lnative_entry:
    /* Exact semantics of f0 b5 57 46 4e 46 45 46. The native continuation
     * pushes r5-r7, reserves 60 bytes, and restores this complete frame.
     * Its saved LR returns here through the ordinary native epilogue.
     */
    push {r4, r5, r6, r7, lr}
    mov r7, sl
    mov r6, r9
    mov r5, r8
    ldr r0, .Lnative_continuation
    bx r0

    .ifdef SS2_AU2P_SOUL_FORGE
/* At AU2P 0807C324 all native transition and direction masks have run.
 * The live r1 points at the manager slot. Replay the state dispatch after
 * the hooks so it sees the new state in the same input tick. */
.align 2
.global SoulForgeFilteredInput
.thumb_func
SoulForgeFilteredInput:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r2, #7
    bics r0, r2
    mov sp, r0
    ldr r0, [r1]
#ifdef SS2_ITEM_STACKS
    bl StackBeforeInput
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
#endif
#ifdef SOUL_ACCESSORY_ENABLED
    bl SoulAccessoryBeforeInput
    ldr r0, .Lmanager_slot
    ldr r0, [r0]
#endif
    bl SoulForgeBeforeInput
    mov sp, r4
    pop {r4}
    pop {r0}
    mov lr, r0
    ldr r1, .Lmanager_slot
    ldr r0, [r1]
    ldr r0, [r0, #24]
    cmp r0, #21
    bhi 1f
    ldr r3, =0x0807c331
    bx r3
1:  ldr r3, =0x0807c32d
    bx r3
    .endif

.align 2
.Lmanager_slot:
    .ifdef SS2_AU2P_SOUL_FORGE
    .word 0x03006440
    .else
    .word 0x03006500
    .endif
.Lnative_continuation:
    .ifdef SS2_AU2P_SOUL_FORGE
    .word 0x0807C2A5
    .else
    .word 0x0807CA09
    .endif
.size SoulForgeInputBridge, . - SoulForgeInputBridge

.align 2
.global SoulForgeNativeRemoveLocation
.type SoulForgeNativeRemoveLocation, %function
.thumb_func
SoulForgeNativeRemoveLocation:
    /* Typed Thumb export plus explicit BX avoids absolute-NOTYPE veneers,
     * which can enter ARM code and fail to interwork on ARM7TDMI.
     */
    ldr r3, .Lnative_remove
    bx r3
.align 2
.Lnative_remove:
    .ifdef SS2_AU2P_SOUL_FORGE
    .word 0x0807BD79
    .else
    .word 0x0807C4DD
    .endif
.size SoulForgeNativeRemoveLocation, . - SoulForgeNativeRemoveLocation

.section .note.GNU-stack,"",%progbits
