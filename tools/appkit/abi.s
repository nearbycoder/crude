// Oil arguments occupy 16-byte stack slots, last argument first.
// These labels follow the generated text in the same assembly unit.
// An Oil fault inside any reentrant callback must terminate the process.
LAppExit:
    and w0, w0, #255
    b _exit
LAppClass:
    ldr x0, [sp]
    b _objc_getClass
LAppSelector:
    ldr x0, [sp]
    b _sel_registerName
LAppSubclass:
    ldr x0, [sp, #16]
    ldr x1, [sp]
    mov x2, #0
    b _objc_allocateClassPair
LAppRegister:
    ldr x0, [sp]
    b _objc_registerClassPair
LAppMethod:
    ldr x0, [sp, #32]
    ldr x1, [sp, #16]
    adr x2, LAppCallback
    ldr x3, [sp]
    b _class_addMethod
LAppUTF8:
    ldr x0, [sp]
    ret
LAppRounded:
    adrp x0, _NSFontDescriptorSystemDesignRounded@GOTPAGE
    ldr x0, [x0, _NSFontDescriptorSystemDesignRounded@GOTPAGEOFF]
    ldr x0, [x0]
    ret

// NSEvent's key-down constructor has two more object arguments than
// LAppMessage and a packed BOOL/unsigned-short pair on the Darwin stack.
LAppKey:
    ldr x0, [sp, #80]
    ldr x1, [sp, #64]
    mov x2, #10
    ldr x3, [sp, #48]
    ldr x4, [sp, #32]
    mov x5, #0
    ldr x6, [sp, #16]
    mov x7, x6
    ldr x9, [sp]
    fmov d0, xzr
    fmov d1, xzr
    fmov d2, xzr
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    sub sp, sp, #16
    str xzr, [sp]
    strh w9, [sp, #2]
    bl _objc_msgSend
    add sp, sp, #16
    ldp x29, x30, [sp], #16
    ret

// Objective-C receiver, selector, four words and up to four CGFloats.
// Fixed-point values at the Oil boundary use thousandths. Preserve all
// four floating returns for NSRect, NSSize, NSPoint and scalar getters.
LAppMessage:
    ldr x0, [sp, #144]
    ldr x1, [sp, #128]
    ldr x2, [sp, #112]
    ldr x3, [sp, #96]
    ldr x4, [sp, #80]
    ldr x5, [sp, #64]
    mov x9, #1000
    scvtf d4, x9
    ldr x9, [sp, #48]
    scvtf d0, x9
    fdiv d0, d0, d4
    ldr x9, [sp, #32]
    scvtf d1, x9
    fdiv d1, d1, d4
    ldr x9, [sp, #16]
    scvtf d2, x9
    fdiv d2, d2, d4
    ldr x9, [sp]
    scvtf d3, x9
    fdiv d3, d3, d4
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    bl _objc_msgSend
    ldp x29, x30, [sp], #16
    mov x9, #1000
    scvtf d4, x9
    fmul d0, d0, d4
    fmul d1, d1, d4
    fmul d2, d2, d4
    fmul d3, d3, d4
    fcvtas x9, d0
    fcvtas x10, d1
    fcvtas x11, d2
    fcvtas x12, d3
    stp x9, x10, [x24, #256]
    stp x11, x12, [x24, #272]
    ret

// Each main-thread delegate call can reenter Oil. Keep its runtime frame
// independent of Foundation's saved registers and the suspended caller.
LAppCallback:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    stp x27, x28, [sp, #-16]!
    stp x25, x26, [sp, #-16]!
    stp x23, x24, [sp, #-16]!
    stp x21, x22, [sp, #-16]!
    mov x28, sp
    mov x23, #0
    mov x22, #0
    adrp x24, _crude_workspace@PAGE
    str x0, [sp, #-16]!
    str x1, [sp, #-16]!
    str x2, [sp, #-16]!
    str x3, [sp, #-16]!
    bl LAppEvent
    mov sp, x28
    ldp x21, x22, [sp], #16
    ldp x23, x24, [sp], #16
    ldp x25, x26, [sp], #16
    ldp x27, x28, [sp], #16
    ldp x29, x30, [sp], #16
    ret
