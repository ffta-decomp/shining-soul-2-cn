.syntax unified
.cpu arm7tdmi
.thumb

.section .text.soul_accessory, "ax", %progbits
.align 2
.global SoulAccessoryStatsBridge
.type SoulAccessoryStatsBridge, %function
.thumb_func
SoulAccessoryStatsBridge:
    /* At the native ring stage: r0 original ring definition, r8 base stats,
     * r6 modifiers, sl optional equipment-preview record.
     */
    push {r4, r5, lr}
    movs r5, r0
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    movs r0, r5
    mov r1, r8
    movs r2, r6
    mov r3, sl
    bl SoulAccessoryApplyRingProperties
    mov sp, r4
    pop {r4, r5}
    pop {r0}
    mov lr, r0
    ldr r3, .Lstats_continue
    bx r3
.align 2
.Lstats_continue:
    .ifdef SS2_AU2P_SOUL_ACCESSORY
    .word 0x0801BED3
    .else
    .word 0x0801BB13
    .endif
.size SoulAccessoryStatsBridge, . - SoulAccessoryStatsBridge

.align 2
.global SoulAccessoryActivationBridge
.type SoulAccessoryActivationBridge, %function
.thumb_func
SoulAccessoryActivationBridge:
    push {r4, lr}
    mov r4, sp
    mov r0, sp
    movs r1, #7
    bics r0, r1
    mov sp, r0
    bl SoulAccessoryDisableActivation
    mov sp, r4
    pop {r4}
    pop {r0}
    bx r0
.size SoulAccessoryActivationBridge, . - SoulAccessoryActivationBridge

.align 2
.global SoulAccessoryNativeApplyProperties
.type SoulAccessoryNativeApplyProperties, %function
.thumb_func
SoulAccessoryNativeApplyProperties:
    ldr r3, .Lproperties
    bx r3
.align 2
.Lproperties:
    .ifdef SS2_AU2P_SOUL_ACCESSORY
    .word 0x0801B265
    .else
    .word 0x0801AE65
    .endif
.size SoulAccessoryNativeApplyProperties, . - SoulAccessoryNativeApplyProperties

.align 2
.global SoulAccessoryNativeLocalPlayer
.type SoulAccessoryNativeLocalPlayer, %function
.thumb_func
SoulAccessoryNativeLocalPlayer:
    ldr r3, .Llocal_player
    bx r3
.align 2
.Llocal_player:
    .word 0x080020F5
.size SoulAccessoryNativeLocalPlayer, . - SoulAccessoryNativeLocalPlayer

.section .note.GNU-stack,"",%progbits
