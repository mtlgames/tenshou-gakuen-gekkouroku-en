; Engine patch: proportional Latin text, longer text windows, speaker names of any length, Latin name entry
; (docs/re/font.md). Assembled by tools/exe.py, which adds the new code as a second segment of the executable:
;   armips asm/text.asm -strequ IN .. -strequ OUT .. -strequ SEGMENT .. -strequ WIDTH_FILE ..
; Loops are kept at six instructions or more, or filled with nops: the EE runs shorter ones wrong.
.ps2
.open IN, OUT, 0xFF000

; ---- constants -------------------------------------------------------------------------------------------------
SEG         equ 0x1EE0000   ; new segment; the heap used to start at 0x1EDF1EC
SEG_END     equ 0x1F00000   ; the heap starts here now
WINDOWS     equ 0x1E61950   ; 4 text windows of 0xCA8 bytes
CELL_BYTES  equ 0x1950      ; room for the characters of one window: twice 0xCA8, 231 characters
cells_room  equ (SEG_END - 4 * CELL_BYTES)  ; not in the file
LINE_GAP    equ 6          ; between lines of dialogue (was 24, for ruby): three lines instead of two
STRCPY      equ 0x1B82B8
SPRINTF     equ 0x1B7FD8
DESC_ROOM   equ 160
MEASURE_TO_NEWLINE equ 0x146688
DESC_WIDTH  equ 264         ; item and skill descriptions: two lines (were cut after 22 bytes)
CONDITION_WIDTH equ 400     ; victory and defeat conditions on the squad screen (were cut after 16 bytes)
NAME        equ 0x1CF430    ; name entry: +0x24 field, +0x40 slot, +0x30 touched[3]
FAMILY      equ 0           ; its three names, spaced for 8, 8 and 12 letters (were 0, 7, 0xE)
GIVEN       equ 9
NICKNAME    equ 0x12

; ---- start: the heap behind the new segment; a stack of 832 KB instead of 1 MB leaves it the room it had ------------
.org 0x1002CC
    lui     a2, 0xD
.org 0x1002FC
    lui     a0, SEG_END >> 16
.org 0x100304
    move    a0, a0

; ---- 0x10D520: draws a string. s3 = next character, s6 = x so far, s5 = kind (0 = 24 px, 1 = ruby) -----------------
.org 0x10D60C
    jal     begin_draw          ; was jal 0x105090
.org 0x10D678                   ; space, and any one-byte character
    nop
    j       draw_advance
    nop

; ---- 0x10D960: draws a string with inline commands, 24 px ---------------------------------------------------------
.org 0x10D9D4
    addiu   t7, zero, LINE_GAP
.org 0x10DA38
    jal     begin_draw
.org 0x10DAE8
    nop
    j       inline_advance
    nop

; ---- two-byte characters of 0x10D520, 0x10D960 and 0x10E190: a condensed letter is narrower than its cell ----------
.org 0x10D7A8
    j       draw_wide
    move    v0, s4
    nop
.org 0x10DD30
    j       inline_wide
    move    v0, s4
    nop
.org 0x10E290
    jal     window_wide

; ---- 0x10E190: adds a string to a text window. s0 = text object, s1 = next character ------------------------------
.org 0x10E218
    j       window_char
    nop
.org 0x10E26C
    jal     window_advance
    lbu     a1, 0(s1)
    addiu   s1, s1, 1
    lw      t7, 0x10(s0)
    nop
    nop

; ---- 0x10E4C8 (kind, string): width in pixels ---------------------------------------------------------------------
.org 0x10E4C8
    j       measure
    nop

; ---- 0x10E5B0: empties a window: its characters are in the new segment ---------------------------------------------
.org 0x10E5EC
    addiu   t1, zero, LINE_GAP
    jal     window_cells
.org 0x10E640
    addiu   a2, zero, CELL_BYTES

; ---- text speed: an English line has about twice the characters ------------------------------------------------------
.org 0x10D508
    j       set_speed
    nop

; ---- speaker's name: kept in the new segment instead of the ten bytes at context + 0x2184 ----------------------------
.org 0x136F9C
    j       set_name_a2
.org 0x13706C
    jal     set_name_a2
.org 0x137148
    jal     set_name
.org 0x13720C
    jal     set_name
.org 0x145FB8
    jal     name_width
.org 0x145FFC
    jal     name_draw

; ---- place banner: the string was copied to the 20 bytes at context + 0x211c, the banner's x right behind them --------
.org 0x1379D8
    jal     set_place
.org 0x137A60
    jal     set_place
.org 0x137AF8
    jal     set_place
.org 0x1441F4
    jal     place_draw          ; was jal 0x10F358, with s4 = context + 0x211c

; ---- backlog: 20 entries, the name was the first eight bytes of each ------------------------------------------------
.org 0x13E2CC
    jal     log_name
.org 0x13E43C
    jal     log_name
.org 0x1465E4
    addiu   a0, zero, 0x18
.org 0x1465EC
    jal     log_draw_name
.org 0x146604                   ; no colon after the name
    nop

; ---- centred text: strlen * 12 / 2 ---------------------------------------------------------------------------------
.macro cells, addr
    .org addr
    jal     half_cells
.endmacro
    cells   0x144244
    cells   0x16188C
    cells   0x1618AC
    cells   0x1618E8
    cells   0x180040
    cells   0x180130
    cells   0x1868F4
    cells   0x186C3C
    cells   0x186F1C
    cells   0x187280
    cells   0x18754C
    cells   0x187818
    cells   0x1879F4
    cells   0x187BD4
    cells   0x1898BC
    cells   0x189B88
    cells   0x18A2F4
    cells   0x18A624
    cells   0x18A8B4
    cells   0x18AB64
    cells   0x18B16C
    cells   0x18B1FC
    cells   0x18B294
    cells   0x18B40C
    cells   0x18B584
    cells   0x18B6FC
    cells   0x18B880

; ---- choices: five of 0x30 bytes at context + 0x19C8: text (39 bytes), +0x28 target, +0x2C width in half cells ----------
.org 0x134D84
    jal     choice_copy         ; was jal strcpy
.org 0x134FD4
    jal     choice_copy
.org 0x135090
    jal     half_cells
.org 0x140B5C
    jal     choice_draw

; ---- text menus: size of the window ----------------------------------------------------------------------------------
.org 0x17FDD8                   ; (menu, width *, height *)
    j       menu_size
    nop

; ---- saves: number of the chapter, was in kanji -------------------------------------------------------------------
.org 0x17CBD0                   ; (number, string *)
    j       chapter_number
    nop

; ---- saves: "given family" in the 15 bytes the header has for it ----------------------------------------------------
.org 0x195144
    jal     header_name         ; was jal sprintf; a0 = to, a2 = family, a3 = given
.org 0x17F594
    jal     slot_name
.org 0x17F5B4
    addiu   a0, s6, 0x168     ; the level, was 0x108: clear of two names of the widest letters

; ---- descriptions: lines end at a space ----------------------------------------------------------------------------
.org 0x155AA4                   ; shop and equipment, items: s2 = text
    jal     split_text          ; was jal strlen
.org 0x155AAC
    nop
    beqz    v0, 0x155B50
.org 0x155AB8
    la      t3, desc_line
    b       0x155AF8
    move    s2, v0
.org 0x155B0C
    move    t2, t3
.org 0x155B2C
    move    t2, s2
.org 0x155DEC                   ; skills
    jal     split_text
.org 0x155DF4
    nop
    beqz    v0, 0x155B50
.org 0x155E00
    b       0x155AB8
    nop
.org 0x1562B0                   ; battle: s3 = text
    jal     split_text
.org 0x1562D8
    nop
    beqz    v0, 0x156380
.org 0x1562E4
    la      t2, desc_line
    b       0x156324
    move    s3, v0
.org 0x156334
    move    t2, s3
.org 0x170CF0                   ; victory condition
    jal     wrap
.org 0x170CF8
    addiu   v0, zero, 1
.org 0x170D5C                   ; defeat condition
    jal     wrap
.org 0x170D64
    addiu   v0, zero, 1

; ---- the coin counter of the G*G machine: was " coin  %2d", for spaces twice as wide -------------------------------------
.org 0x1E1D68
    .ascii  "  coin     %2d"
    .byte   0

; ---- the hero's names ----------------------------------------------------------------------------------------------
.org 0x1944E0                   ; 0x1944E0 (0 family, 1 given, 2 nickname) -> string
    j       hero_name
    nop
.org 0x13B13C                   ; full name in a line (embed.bin, name 3: Nasuno): "given family", was family, given with no space
    addiu   a0, zero, 1
.org 0x13B148
    move    a0, zero
.org 0x1E5BD8
    .ascii  "%s %s%s"           ; the third is the form of address
    .byte   0
.org 0x15F9D8                   ; name entry writes them
    jal     hero_field
.org 0x15F9F8
    jal     hero_field
.org 0x15FA14
    jal     hero_field
.org 0x19416C                   ; new game: the default names
    jal     default_names
    nop
    b       0x1941CC
    nop

; ---- name entry: one byte a letter; the left column has only its commands; panels stay open --------------------------
.org 0x15F838
    addiu   a0, s1, GIVEN
.org 0x15F84C
    addiu   a0, s1, NICKNAME
.org 0x15F854                   ; the cursor starts on the last column while the screen fades in, too (zeros: cleared before)
    addiu   v1, zero, 5
.org 0x15F884
    sw      v1, 0x6C(s1)
.org 0x15FA00
    addiu   a2, s0, GIVEN
.org 0x15FA10
    addiu   s0, s0, NICKNAME
.org 0x15FAF8
    addiu   a1, zero, 5         ; cursor on the last column
.org 0x15FFDC                   ; name_letter(character, name, touched flag, letters): family
    addiu   a3, zero, 8
.org 0x160050                   ; given
    lui     a1, 0x1D
    addiu   a1, a1, lo(NAME + GIVEN)
    b       0x15FFE0
    addiu   a3, zero, 8
.org 0x160084
    lui     a1, 0x1D
    addiu   a1, a1, lo(NAME + NICKNAME)
    b       0x15FFE0
    addiu   a3, zero, 12
.org 0x160124                   ; signs: stay in the panel after a letter
    nop
    nop
    nop
    nop
    nop
    nop
.org 0x1601F8                   ; letters and digits: the same
    nop
    nop
    nop
    nop
    nop
    nop
.org 0x160770                   ; x of the three names, as in picture 2969 (gfx/save.json)
    addiu   a0, zero, 84
.org 0x160798
    addiu   a0, zero, 258
.org 0x1607C0
    addiu   a0, zero, 458
.org 0x161B08                   ; and of the cursor's square
    addiu   a0, a0, 84 - 8
.org 0x161DAC
    addiu   a0, a0, 258 - 8
.org 0x161DF8
    addiu   a0, a0, 458 - 8
.org 0x160794
    addiu   t2, s1, GIVEN
.org 0x1607B8
    addiu   t2, s1, NICKNAME
.org 0x1609E0                   ; no kana, no kanji
    jr      ra
    move    v0, zero
.org 0x160F08
    j       name_space
    nop
.org 0x161130
    j       name_delete
    nop
.org 0x161280
    j       name_next
    nop
.org 0x161360
    j       name_back
    nop
.org 0x161470
    j       name_letter
    nop
.org 0x1615D8                   ; empty or blank?
    lb      t7, GIVEN(t5)
.org 0x1615EC
    lb      t7, GIVEN+1(t5)
.org 0x16163C
    lb      t7, NICKNAME(t5)
.org 0x161650
    lb      t7, NICKNAME+1(t5)
.org 0x161698
    lb      t7, GIVEN(s0)
.org 0x1616A4
    lb      t7, NICKNAME(s0)
.org 0x161814
    lb      t6, lo(NAME + GIVEN)(t7)
.org 0x16183C
    lb      t6, lo(NAME + NICKNAME)(t7)
.org 0x1619C0
    lb      t7, GIVEN(t6)
.org 0x1619D4
    lb      t7, GIVEN+1(t6)
.org 0x161A24
    lb      t7, NICKNAME(t6)
.org 0x161A38
    lb      t7, NICKNAME+1(t6)
.macro cursor, addr
    .org addr
    jal     cursor_x
    .org addr + 0x10
    nop
.endmacro
    cursor  0x161AD8
    cursor  0x161D78
    cursor  0x161DC4
.org 0x1CF1F0                   ; the signs offered: ranges, FFFF ends
    .halfword 0x8144, 0x8144, 0x817C, 0x817C, 0x8166, 0x8166, 0x8149, 0x8149, 0x8148, 0x8148, 0xFFFF

.close

; ==== the new segment ===============================================================================================
.create SEGMENT, SEG

widths:                         ; 128 bytes: pixels of each ASCII character (tools/font.py), 128 of its condensed form
    .incbin WIDTH_FILE
narrow      equ (widths + 128)
proportional:                   ; 0 while the string being drawn has no Latin letter: number columns keep the
    .word   0                   ; original half-cell advance, spaces included

; a0 = string -> v1 = 1 when it has a Latin letter. Changes t0-t2.
has_latin:
    move    t0, a0
@@next:
    lbu     t1, 0(t0)
    beqz    t1, @@no
    sltiu   t2, t1, 0x80
    beqz    t2, @@two
    ori     t1, t1, 0x20
    addiu   t1, t1, -0x61
    sltiu   v1, t1, 26
    beqz    v1, @@next
    addiu   t0, t0, 1
    jr      ra
    nop
@@two:
    lbu     t1, 1(t0)
    beqz    t1, @@no
    nop
    nop
    b       @@next
    addiu   t0, t0, 2
@@no:
    jr      ra
    move    v1, zero

; a0 = string -> v0 = its width at 24 px, up to a line break. Changes t0-t2, t9, a0, v1.
line_width:
    move    t9, ra
    jal     has_latin
    move    v0, zero
@@next:
    lbu     t1, 0(a0)
    beqz    t1, @@done
    addiu   t2, zero, 0x0A
    beq     t1, t2, @@done
    sltiu   t2, t1, 0x80
    beqz    t2, @@two
    addiu   t2, zero, 12
    beqz    v1, @@add
    nop
    la      t2, widths
    addu    t2, t2, t1
    lbu     t2, 0(t2)
@@add:
    addiu   a0, a0, 1
    b       @@next
    addu    v0, v0, t2
@@two:
    lbu     t1, 1(a0)
    beqz    t1, @@done
    move    t0, v0
    jal     narrow_advance
    addiu   v0, zero, 24
    addu    v0, v0, t0
    b       @@next
    addiu   a0, a0, 2
@@done:
    jr      t9
    nop

; a0 = two-byte character, v0 = its cell -> v0 = pixels: condensed letters (0x85xx) have a width. Changes t1, t2.
narrow_advance:
    lbu     t1, 0(a0)
    addiu   t2, zero, 0x85
    bne     t1, t2, @@done
    lbu     t1, 1(a0)
    sltiu   t2, t1, 0x80
    xori    t2, t2, 1
    subu    t1, t1, t2          ; 0x7F is no second byte
    la      t2, narrow - 0x20
    addu    t1, t1, t2
    lbu     v0, 0(t1)
@@done:
    jr      ra
    nop

draw_wide:
    jal     narrow_advance
    move    a0, s3
    addu    s6, s6, v0
    j       0x10D650
    addiu   s3, s3, 2

inline_wide:
    jal     narrow_advance
    move    a0, s3
    addu    s6, s6, v0
    j       0x10DA94
    addiu   s3, s3, 2

window_wide:                    ; a0 = kind; s1 is behind the character
    move    t9, ra
    jal     0x10DD40
    nop
    move    ra, t9
    j       narrow_advance
    addiu   a0, s1, -2

half_cells:                     ; a0 = string -> v0 = its width in half cells of 12 pixels, rounded up
    move    t8, ra
    jal     line_width
    nop
    addiu   v0, v0, 11
    addiu   t1, zero, 12
    divu    v0, t1
    mflo    v0
    jr      t8
    nop

measure:                        ; a0 = kind, a1 = string -> v0 = pixels
    beqz    a0, line_width
    move    a0, a1
    move    v0, zero            ; ruby: 6 a byte
@@next:
    lbu     t1, 0(a0)
    beqz    t1, @@done
    addiu   a0, a0, 1
    nop
    nop
    b       @@next
    addiu   v0, v0, 6
@@done:
    jr      ra
    nop

begin_draw:                     ; s3 = string about to be drawn; then on to the routine whose call this replaces
    move    t8, ra
    move    t7, a0
    move    t6, v1
    jal     has_latin
    move    a0, s3
    la      t0, proportional
    sw      v1, 0(t0)
    move    v1, t6
    move    a0, t7
    move    ra, t8
    j       0x105090
    nop

advance:                        ; a1 = one-byte character of a string being drawn -> v0 = pixels
    la      v0, proportional
    lw      v0, 0(v0)
    beqz    v0, @@half
    sltiu   v0, a1, 0x80
    beqz    v0, @@half
    nop
    la      v0, widths
    addu    v0, v0, a1
    jr      ra
    lbu     v0, 0(v0)
@@half:
    jr      ra
    addiu   v0, zero, 12

draw_advance:
    beqz    s5, @@large
    addiu   v0, zero, 6
    b       @@add
    nop
@@large:
    jal     advance
    lbu     a1, 0(s3)
@@add:
    j       0x10D64C
    addu    s6, s6, v0

inline_advance:
    jal     advance
    lbu     a1, 0(s3)
    j       0x10DA90
    addu    s6, s6, v0

; ---- lines that end at a space ---------------------------------------------------------------------------------
wrap:                           ; a0 = string: the space before a word that crosses the edge becomes a line break
    addiu   a1, zero, CONDITION_WIDTH
wrap_to:                        ; the same, a1 = width. Changes t0-t7.
    la      t7, widths
    move    t3, zero            ; last space of the line
    move    t4, zero            ; width of the line up to and with that space
    move    t5, zero            ; width of the line
@@next:
    lbu     t0, 0(a0)
    beqz    t0, @@done
    addiu   t1, zero, 0x0A
    beq     t0, t1, @@break
    sltiu   t1, t0, 0x80
    beqz    t1, @@two
    addu    t1, t7, t0
    lbu     t2, 0(t1)
    addiu   t1, zero, 0x20
    bne     t0, t1, @@add
    addu    t5, t5, t2
    move    t3, a0
    move    t4, t5
    b       @@next              ; a space may stand over the edge
    addiu   a0, a0, 1
@@two:
    lbu     t1, 1(a0)
    beqz    t1, @@done
    move    t6, ra
    jal     narrow_advance
    addiu   v0, zero, 24
    move    ra, t6
    addu    t5, t5, v0
    addiu   a0, a0, 1
@@add:
    slt     t1, a1, t5
    beqz    t1, @@next
    addiu   a0, a0, 1
    beqz    t3, @@next
    addiu   t0, zero, 0x0A
    sb      t0, 0(t3)
    subu    t5, t5, t4
    move    t4, zero
    b       @@next
    move    t3, zero
@@break:
    move    t3, zero
    move    t4, zero
    move    t5, zero
    b       @@next
    addiu   a0, a0, 1
@@done:
    jr      ra
    nop

split_text:                     ; a0 = string -> v0 = its second line, the first is in desc_line; 0 = it is one line
    move    t9, ra
    la      t1, desc_line
    addiu   t2, zero, DESC_ROOM - 1
@@copy:
    lbu     t0, 0(a0)
    addiu   a0, a0, 1
    sb      t0, 0(t1)
    beqz    t0, @@copied
    addiu   t2, t2, -1
    bgtz    t2, @@copy
    addiu   t1, t1, 1
    sb      zero, 0(t1)
@@copied:
    la      a0, desc_line
    jal     wrap_to
    addiu   a1, zero, DESC_WIDTH
    la      v0, desc_line
    addiu   t1, zero, 0x0A
@@find:
    lbu     t0, 0(v0)
    beqz    t0, @@one
    nop
    nop
    bne     t0, t1, @@find
    addiu   v0, v0, 1
    jr      t9
    sb      zero, -1(v0)
@@one:
    jr      t9
    move    v0, zero

; ---- choices ---------------------------------------------------------------------------------------------------
choice_copy:                    ; a0 = to, a1 = text, s1 = context
    move    t6, ra
    move    t7, a0
    jal     half_cells
    move    a0, a1
    sw      v0, 0x180(s1)       ; was its length
    move    a0, t7
    j       STRCPY
    move    ra, t6

choice_draw:                    ; t0 = text: centred to the pixel
    move    t6, ra
    move    t7, t0
    jal     line_width
    move    a0, t0
    srl     v0, v0, 1
    addiu   a0, zero, 320
    subu    a0, a0, v0
    move    t0, t7
    j       0x10D8E0
    move    ra, t6

; ---- text menus: string, 0x100 = room between the lines, 0x104 bit 1 = side by side, 0x110 = added height ------------
menu_size:                      ; a0 = menu, a1 = width *, a2 = height *
    move    a3, ra
    move    t3, a0
    move    t4, a0
    move    t5, zero            ; width
    move    t6, zero            ; lines
    lw      t7, 0x104(a0)
    lbu     t0, 0(a0)
    beqz    t0, @@done
    andi    t7, t7, 2
@@line:
    bnez    t7, @@row
    move    a0, t4
    jal     line_width
    addiu   t6, t6, 1
    slt     t0, t5, v0
    movn    t5, v0, t0
    lbu     t0, 0(a0)
    bnez    t0, @@line
    addiu   t4, a0, 1
    b       @@done
    nop
@@row:                          ; drawn in steps of half a cell (0x180040)
    jal     half_cells
    nop
    sll     t0, v0, 3
    sll     v0, v0, 2
    addu    v0, v0, t0
    addu    t5, t5, v0
    lbu     t0, 0(a0)
    beqz    t0, @@done
    addiu   t4, a0, 1
    lb      t0, 0x100(t3)
    b       @@line
    addu    t5, t5, t0
@@done:
    sw      t5, 0(a1)
    bnez    t7, @@store
    addiu   v0, zero, 24
    lb      t0, 0x100(t3)
    addiu   v0, t0, 24          ; lines * (24 + room) - room + added height
    mult    v0, t6
    mflo    v0
    subu    v0, v0, t0
    lw      t0, 0x110(t3)
    addu    v0, v0, t0
@@store:
    jr      a3
    sw      v0, 0(a2)

chapter_number:
    move    a2, a0
    move    a0, a1
    la      a1, decimal
    j       SPRINTF
    nop

header_name:                    ; a name longer than the 15 bytes is the given name alone
    addiu   sp, sp, -0x20
    sw      ra, 0(sp)
    sw      a0, 4(sp)
    sw      a3, 8(sp)
    move    t0, a2
    move    a2, a3
    move    a3, t0
    la      a1, full_name
    la      a0, name_buffer
    jal     SPRINTF
    nop
    lw      a0, 4(sp)
    slti    t0, v0, 16          ; sprintf returns the length
    la      t1, name_buffer
    lw      t2, 8(sp)
    movz    t1, t2, t0
    addiu   t3, zero, 15
@@copy:
    lbu     t0, 0(t1)
    sb      t0, 0(a0)
    beqz    t0, @@done
    addiu   t3, t3, -1
    addiu   t1, t1, 1
    bnez    t3, @@copy
    addiu   a0, a0, 1
@@done:
    lw      ra, 0(sp)
    jr      ra
    addiu   sp, sp, 0x20

slot_name:
    la      t1, name_format
    j       0x10D858
    nop

; ---- text windows ----------------------------------------------------------------------------------------------
window_advance:                 ; a1 = character -> v0 = pixels. A line is often built from several strings, so
    lbu     v0, 4(s0)           ; every one-byte character is proportional here
    bnez    v0, @@ruby
    sltiu   v0, a1, 0x80
    beqz    v0, @@ruby
    nop
    la      v0, widths
    addu    v0, v0, a1
    jr      ra
    lbu     v0, 0(v0)
@@ruby:
    lbu     v0, 4(s0)
    sltiu   v0, v0, 1
    sll     t6, v0, 2
    sll     v0, v0, 1
    addu    v0, v0, t6
    jr      ra
    addiu   v0, v0, 6           ; 12, ruby 6

window_char:                    ; a1 = character: a space gets no cell (the font has no glyph for it)
    addiu   t7, zero, 0x20
    beq     a1, t7, @@space
    lw      t6, 0x24(s0)
    addiu   t7, zero, CELL_BYTES / 0x1C
    sltu    t7, t6, t7
    beqz    t7, @@full
    addiu   t7, zero, 0x1C
    j       0x10E21C
    lw      a0, 0(s0)
@@space:
    jal     window_advance
    addiu   s1, s1, 1
    lw      t7, 0x10(s0)
    addu    t7, t7, v0
    j       0x10E1F0
    sw      t7, 0x10(s0)
@@full:
    j       0x10E204
    nop

window_cells:                   ; s2 = window -> s4 = its cells
    li      t7, WINDOWS
    subu    s4, s2, t7
    sll     s4, s4, 1
    la      t7, cells_room
    jr      ra
    addu    s4, s4, t7

set_speed:
    addiu   a0, a0, 1
    sra     a0, a0, 1
    jr      ra
    sw      a0, -0x7D1C(gp)

; ---- the speaker's name ----------------------------------------------------------------------------------------
set_name_a2:
    move    a1, a2
set_name:                       ; a1 = string
    la      t0, speaker
    addiu   t1, zero, 31
@@next:
    lbu     t2, 0(a1)
    addiu   a1, a1, 1
    addiu   t1, t1, -1
    sb      t2, 0(t0)
    beqz    t2, @@done
    addiu   t0, t0, 1
    bgtz    t1, @@next
    nop
    sb      zero, 0(t0)
@@done:
    jr      ra
    nop

set_place:                      ; a1 = string
    la      a0, place
    j       STRCPY
    nop

place_draw:
    la      s4, place
    j       0x10F358
    nop

name_width:
    la      a0, speaker
    j       line_width
    nop
name_draw:
    la      t1, speaker
    j       0x10D858
    nop

log_name:                       ; a0 = context, a2 = 8: start a backlog entry, with the speaker's name or none
    lw      t6, 0x1EEC(a0)
    lw      t6, 0xFAC(t6)       ; entry number
    sll     t6, t6, 5
    la      t5, log_names
    addu    t5, t5, t6
    lb      t3, 0x2198(a0)
    la      t2, speaker
    la      t4, blank_name
    movz    t2, t4, t3
    addiu   t4, zero, 32
@@copy:
    lbu     t3, 0(t2)
    addiu   t2, t2, 1
    addiu   t4, t4, -1
    sb      t3, 0(t5)
    bnez    t4, @@copy
    addiu   t5, t5, 1
    la      a1, entry_mark
    j       0x1463E0
    nop

log_draw_name:                  ; t0 = backlog entry, t4 = the backlog
    subu    t0, t0, t4
    addiu   t1, zero, 200
    divu    t0, t1
    mflo    t0
    sll     t0, t0, 5
    la      t1, log_names
    j       0x10D8E0
    addu    t0, t0, t1

; ---- the hero's names: 8, 8 and 16 bytes in the save; a name of 8 letters has no NUL there ---------------------------
hero_field:                     ; a0 = which -> v0 = the field
    lw      v0, -0x6500(gp)
    sll     t7, a0, 3
    addu    v0, v0, t7
    jr      ra
    addiu   v0, v0, 0x234

hero_name:                      ; a0 = which -> v0 = the name, for the first two a copy that ends in NUL
    sltiu   t7, a0, 3
    beqz    t7, @@none
    move    t9, ra
    jal     hero_field
    sltiu   t6, a0, 2
    beqz    t6, @@done
    sll     t6, a0, 4
    la      t7, hero_copies
    addu    t6, t6, t7
    addiu   t5, zero, 8
    move    t4, t6
@@copy:
    lbu     t7, 0(v0)
    addiu   v0, v0, 1
    addiu   t5, t5, -1
    sb      t7, 0(t4)
    bnez    t5, @@copy
    addiu   t4, t4, 1
    sb      zero, 0(t4)
    move    v0, t6
@@done:
    jr      t9
    nop
@@none:
    jr      ra
    move    v0, zero

default_names:
    lw      v0, -0x6500(gp)
    addiu   v0, v0, 0x234
    la      t6, defaults
    addiu   t5, zero, 32
@@copy:
    lbu     t7, 0(t6)
    addiu   t6, t6, 1
    addiu   t5, t5, -1
    sb      t7, 0(v0)
    bnez    t5, @@copy
    addiu   v0, v0, 1
    jr      ra
    nop

; ---- name entry ------------------------------------------------------------------------------------------------
name_field:                     ; -> t0 = state, t1 = slot, a1 = the name being typed, a2 = touched flag, a3 = letters
    li      t0, NAME
    lw      t1, 0x40(t0)
    lw      t2, 0x24(t0)
    addiu   a2, t0, 0x30
    addu    a2, a2, t2
    addiu   a3, zero, 8
    beqz    t2, @@done
    move    a1, t0
    addiu   t2, t2, -1
    beqz    t2, @@done
    addiu   a1, t0, GIVEN
    addiu   a1, t0, NICKNAME
    addiu   a3, zero, 12
@@done:
    jr      ra
    nop

name_length:                    ; a1 = name -> v0 = letters. Changes t7.
    move    v0, a1
@@next:
    lbu     t7, 0(v0)
    beqz    t7, @@done
    nop
    nop
    b       @@next
    addiu   v0, v0, 1
@@done:
    jr      ra
    subu    v0, v0, a1

name_space:
    move    t9, ra
    jal     name_field
    nop
    move    ra, t9
    la      a0, full_space
name_letter:                    ; a0 = full-width character, a1 = name, a2 = touched flag, a3 = letters it holds
    li      t0, NAME
    lw      t1, 0x40(t0)
    addu    t2, a1, t1          ; where it goes
    lb      t3, 0(a2)
    bnez    t3, @@convert       ; the first letter typed into a name drops the rest of the old one
    addiu   t3, zero, 1
    sb      t3, 0(a2)
    addu    t4, a1, a3
@@clear:
    sltu    t5, t4, t2
    bnez    t5, @@convert
    nop
    sb      zero, 0(t4)
    b       @@clear
    addiu   t4, t4, -1
@@convert:
    lbu     t3, 0(a0)
    lbu     t4, 1(a0)
    addiu   t3, t3, -0x82
    bnez    t3, @@sign
    sltiu   t5, t4, 0x80
    addiu   t4, t4, -0x20       ; small letters are 0x20 apart, capitals and digits 0x1F
    b       @@store
    addu    t4, t4, t5
@@sign:
    la      t5, signs
@@find:
    lbu     t6, 0(t5)
    beqz    t6, @@found         ; none of them: the last pair is a space
    nop
    beq     t6, t4, @@found
    nop
    b       @@find
    addiu   t5, t5, 2
@@found:
    lbu     t4, 1(t5)
    addiu   t5, zero, 0x20
    bne     t4, t5, @@store
    nop
    beqz    t1, @@return        ; no space at the start of a name
    nop
@@store:
    sb      t4, 0(t2)
    addiu   t1, t1, 1
    slt     t5, t1, a3
    bnez    t5, @@slot
    nop
    lw      t5, 0x24(t0)        ; full: on to the next name, but stay in the last one
    addiu   t6, zero, 2
    beq     t5, t6, @@return
    addiu   t5, t5, 1
    sw      t5, 0x24(t0)
    move    t1, zero
@@slot:
    sw      t1, 0x40(t0)
@@return:
    jr      ra
    nop

name_delete:                    ; the letter under the cursor, or before it at the end of the name
    addiu   sp, sp, -0x10
    sd      ra, 0(sp)
    addiu   a0, zero, 1
    jal     0x182AB0            ; sound
    addiu   a1, zero, 2
    jal     name_field
    nop
    addiu   t3, zero, 1
    sb      t3, 0(a2)
    addu    t2, a1, t1
    lbu     t3, 0(t2)
    bnez    t3, @@shift
    nop
    beqz    t1, @@return
    addiu   t1, t1, -1
    sw      t1, 0x40(t0)
    addiu   t2, t2, -1
@@shift:
    lbu     t3, 1(t2)
    sb      t3, 0(t2)
    addiu   t2, t2, 1
    nop
    bnez    t3, @@shift
    nop
@@return:
    ld      ra, 0(sp)
    jr      ra
    addiu   sp, sp, 0x10

name_next:
    addiu   sp, sp, -0x10
    sd      ra, 0(sp)
    addiu   a0, zero, 1
    jal     0x182AB0
    move    a1, zero
    jal     name_field
    nop
    jal     name_length
    addiu   t1, t1, 1
    slt     t3, v0, t1
    slt     t4, t1, a3
    bnez    t3, @@field
    nop
    bnez    t4, @@slot
    nop
@@field:
    move    t1, zero
    lw      t2, 0x24(t0)
    addiu   t2, t2, 1
    addiu   t3, zero, 3
    bne     t2, t3, @@store
    nop
    move    t2, zero
@@store:
    sw      t2, 0x24(t0)
@@slot:
    sw      t1, 0x40(t0)
    ld      ra, 0(sp)
    jr      ra
    addiu   sp, sp, 0x10

name_back:
    addiu   sp, sp, -0x10
    sd      ra, 0(sp)
    addiu   a0, zero, 1
    jal     0x182AB0
    move    a1, zero
    jal     name_field
    nop
    bnez    t1, @@slot
    addiu   t1, t1, -1
    lw      t2, 0x24(t0)        ; to the end of the name before
    bnez    t2, @@field
    addiu   t2, t2, -1
    addiu   t2, zero, 2
@@field:
    sw      t2, 0x24(t0)
    jal     name_field
    nop
    jal     name_length
    nop
    addiu   t1, a3, -1
    slt     t3, v0, t1
    movn    t1, v0, t3
@@slot:
    sw      t1, 0x40(t0)
    ld      ra, 0(sp)
    jr      ra
    addiu   sp, sp, 0x10

cursor_x:                       ; -> a0 = pixels of the letters before the cursor. Keeps v0 and t5.
    move    t9, ra
    jal     name_field
    move    t6, t5
    move    a0, zero
    addu    t1, t1, a1          ; end
@@next:
    slt     t2, a1, t1
    beqz    t2, @@done
    nop
    la      t2, widths
    lbu     t3, 0(a1)
    addiu   a1, a1, 1
    addu    t2, t2, t3
    lbu     t2, 0(t2)
    b       @@next
    addu    a0, a0, t2
@@done:
    jr      t9
    move    t5, t6

; ---- data ------------------------------------------------------------------------------------------------------
signs:                          ; second byte of the full-width sign, ASCII
    .byte   0x44, 0x2E, 0x7C, 0x2D, 0x66, 0x27, 0x49, 0x21, 0x48, 0x3F, 0, 0x20
full_space:
    .byte   0x81, 0x40, 0
decimal:
    .ascii  "%d"
    .byte   0
full_name:
    .ascii  "%s %s"
    .byte   0
name_format:
    .ascii  "%.15s"
    .byte   0
entry_mark:
    .byte   0x2D, 0x2D, 0x2D, 0x2D, 0x2D, 0x2D, 0x2D, 0
    .align  8
blank_name:
    .fill   32, 0
defaults:                       ; family 8 bytes, given 8, nickname 16 (docs/decisions.md D11)
    .ascii  "Kusanagi"
    .ascii  "Yakumo"
    .byte   0, 0
    .ascii  "Yakumon"
    .fill   9, 0
speaker:
    .fill   32, 0
name_buffer:
    .fill   32, 0
desc_line:
    .fill   DESC_ROOM, 0
hero_copies:
    .fill   32, 0
log_names:
    .fill   20 * 32, 0
place:                          ; the longest place name is condensed: two bytes a letter
    .fill   96, 0
    .align  16                  ; the rest, up to cells_room, is free
.close
