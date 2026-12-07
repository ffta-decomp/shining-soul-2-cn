/* AU2J shared inventory-input wrapper. No European code address is used.
 * The original interaction entry takes no arguments. Its four displaced
 * prologue instructions are replayed before resuming at 0x0807CA08.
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

.align 2
.Lmanager_slot:
    .word 0x03006500
.Lnative_continuation:
    .word 0x0807CA09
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
    .word 0x0807C4DD
.size SoulForgeNativeRemoveLocation, . - SoulForgeNativeRemoveLocation
