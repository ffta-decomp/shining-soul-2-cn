/* JP repaired SC title task. Native stack top stays base+0x1FC even though
 * the allocation grows by eight bytes. Context is owned by that allocation. */
.syntax unified
.cpu arm7tdmi
.thumb
.section .text.info_title,"ax",%progbits
.align 2
.global TitleInfoInitBridge
.type TitleInfoInitBridge,%function
.thumb_func
TitleInfoInitBridge:
    /* r2 is the allocated base, set by native 08002812. */
    movs r3,#128
    lsls r3,r3,#2
    adds r3,r2,r3
    ldr r1,.Lsignature
    str r1,[r3]
    movs r1,#0
    str r1,[r3,#4]
    /* Replay 08002814..0800281B, including the stack-top immediate. */
    ldr r0,.Lcontrol
    ldr r1,.Lcallback
    str r1,[r0,#12]
    movs r3,#254
    ldr r1,.Linit_continue
    mov ip,r1
    ldr r1,.Lcallback
    bx ip
.align 2
.Lsignature: .word 0x31464E49
.ifdef SS2_AU2P_TITLE_INFO
.Lcontrol: .word 0x03002810
.Lcallback: .word 0x08002695
.Linit_continue: .word 0x08002A69
.else
.Lcontrol: .word 0x030028B0
.Lcallback: .word 0x080024B5
.Linit_continue: .word 0x0800281D
.endif
.size TitleInfoInitBridge,.-TitleInfoInitBridge

.align 2
.global TitleInfoInputBridge
.type TitleInfoInputBridge,%function
.thumb_func
TitleInfoInputBridge:
    push {r2,r3,r4,lr}
    mov r4,sp
    mov r0,sp
    movs r1,#7
    bics r0,r1
    mov sp,r0
    .ifdef SS2_AU2P_TITLE_INFO
    movs r0,r6
    .else
    mov r0,r8
    .endif
    bl TitleInfoInput
    mov sp,r4
    cmp r0,#0
    beq .Lnative_input
    pop {r2,r3,r4}
    pop {r0}
    mov lr,r0
    .ifdef SS2_AU2P_TITLE_INFO
    ldr r5,.Lselection
    movs r7,#1
    .endif
    ldr r0,.Lskip_input
    bx r0
.Lnative_input:
    pop {r2,r3,r4}
    pop {r0}
    mov lr,r0
    .ifdef SS2_AU2P_TITLE_INFO
    ldr r5,.Lselection
    movs r7,#1
    cmp r6,#0
    .else
    /* Replay 08002628..0800262F, using non-PC-relative literals. */
    mov r1,r8
    cmp r1,#0
    .endif
    beq .Lpress_start
    .ifdef SS2_AU2P_TITLE_INFO
    ldr r0,.Lheld
    ldrh r1,[r0]
    ldr r0,.Lstarted_continue
    bx r0
    .else
    ldr r0,.Lrepeat
    push {r0}
    ldr r0,.Lstarted_continue
    mov ip,r0
    pop {r0}
    bx ip
    .endif
.Lpress_start:
    ldr r0,.Lpress_start_continue
    bx r0
.align 2
.ifdef SS2_AU2P_TITLE_INFO
.Lselection: .word 0x03002838
.Lskip_input: .word 0x080028F9
.Lheld: .word 0x03001308
.Lstarted_continue: .word 0x08002881
.Lpress_start_continue: .word 0x080028E5
.else
.Lskip_input: .word 0x080026AB
.Lrepeat: .word 0x030013A8
.Lstarted_continue: .word 0x08002631
.Lpress_start_continue: .word 0x08002695
.endif
.size TitleInfoInputBridge,.-TitleInfoInputBridge

.section .note.GNU-stack,"",%progbits
