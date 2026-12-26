"""Parser for the script bytecode in OUT.BIN scr/dat/*.dat (docs/re/text.md).

usage: python -X utf8 tools/scr.py FILE...     # list the commands of each file

A file is "OBJ\\0", u32 size, then commands. An opcode is 1-3 bytes (first match in FORMATS wins); zero bytes
between commands are skipped. Argument letters: 1 m = u8; i w t l = u16; 4 = u32; s = u16 length + bytes.
"""
import struct
import sys

# Opcode -> argument layout, read out of the executable's handler table at 0x1D9BA0. Opcodes without arguments
# are in NOARGS.
_ARGS = """
01:s 03:s 13:l 14:l 2700:s 2701:s 5c01:11 5d:1l 5e:llllllll 5f:1 10:iiiiil 1104:s 1103:wis 1102:l 1101:w1tsl 1100:sl 12:w1tl 1600:w1 1601:w1 1602:w1
1e:s 2000:i 2007:iiii1 2004:ii1 21:iii1i1 2201:i 2200:i11 2302:s1iiiii1 2301:s1www1 2300:s1iii1 2403:s 2402:siii1
2401:si1 2400:si1 2501:s 2500:s1 2603:s1www1 2802:s 2803:si1 2901:s 2900:s1 2c01:i1 2c02:i141 2c03:i141 2c04:i14s1
2c05:i14s1 2d01:i1 2d02:1 2d03:1 2e00:11 2e01:11 2f00:11 2f01:111 2f02:111 2f03:11 2f04:iii 3000:1 3001:1
3002:1 3100:s41 3101:s41 3102:s41 3306:11i1 3307:11i1 330b:11i1 34:iii1 35:1iii1 36:siii1 37:ii 38:1ii
39:sii 3a:ii11 3b:1iii1 901:4 902:i 6a:1s 4400:1111i1 4401:1111i1 4402:11111i1 4403:11111i1 4404:11111i1
4405:11111i1 4406:11111i1 4500:1111i1 4501:1111i1 4504:11111i1 4600:i1 4601:1i1 4602:1i1 4603:ii1
470000:ii1 470001:ii1 470002:ii1 470100:1ii1 470101:1ii1 470102:1ii1 470200:1ii1 470201:1ii1 470202:1ii1
470300:iii1 470301:iii1 470302:iii1 470003:4ii1 470004:4ii1 470005:4ii1 470006:4ii1 470007:4ii1
470103:14ii1 470104:14ii1 470105:14ii1 470106:14ii1 470107:14ii1 470203:14ii1 470204:14ii1 470205:14ii1
470206:14ii1 470207:14ii1 470303:i4ii1 470304:i4ii1 470305:i4ii1 470306:i4ii1 470307:i4ii1 4a00:i1 4a01:i1
4a02:i1 4c:111111 4e00:i 4e01:1i 4e02:1i 50:s1 51:i1 54:w1t 5900:i1 61:i 60:w 65:wi 63:il 64:il 6900:1111i
6901:1s11111 6902:s 6903:1s 6904:w1t1s11111 70:i1 71:1 72:4iiiii1 73:iimt 74:wii 75:s 76:imi 77:i1 6906:1
6907:1 78:1s 7902:ii 80:iimil 81:iimil 82:imi 83:iii 98:wii 84:ii 85:i 7903:i1i 8606:w 8701:ii 88:wi
90:iii 9501:i 9502:w 96:iil 97:il 62:s 18:s 1a:ii 1f00:i1ii111 1f04:i1ii11i1 2303:s1ww 2602:s1ww1 52:ii1
5301:s 5b:i1l 6d:i1 6e:i1 6600:i 6601:i 6602:iiii 6603:i1 6604:i1 6605:ii1 6700:iii 6701:ii 6702:i 6801:si
6802:sii 6f01:i 7901:s 91:s 92:s 93:w 94:i
"""
NOARGS = """
5c00 15 17 19 1b 1c 1d 1f01 1f02 1f03 1f07 1f05 1f06 2001 2002 2003 2005 2006 2202 2502 2601 2600 2702 2800 2902
2a02 2a01 2a00 2b02 2b01 2b00 2d00 3200 3201 3202 3300 3301 3302 3303 3304 3305 3308 3309 330a 3c 3d00 3d01 3e00
3e01 3f00 3f01 900 b00 b01 b02 b03 43 4407 4408 4409 4502 4503 4505 4506 4507 4508 4509 48 49 4b 4d00 4d01 4d02
4f00 4f01 5300 56 57 58 5902 5901 5a 6905 6908 6909 6b 6c 6f00 7900 8600 8601 8602 8603 8604 8605 8700 8702 8703
8704 89 9500
"""
FORMATS = {int(k, 16): v for k, v in (p.split(":") for p in _ARGS.split())}
FORMATS.update({int(k, 16): "" for k in NOARGS.split()})
_SIZE = {"1": 1, "m": 1, "i": 2, "w": 2, "t": 2, "l": 2, "4": 4}


def parse(data):
    """[(offset, opcode, [args])]; raises ValueError at the first byte it cannot account for."""
    magic, size = struct.unpack_from("<4sI", data)
    if magic != b"OBJ\0" or size > len(data):
        raise ValueError("not a script")
    pos, out = 8, []
    while pos < size:
        if not data[pos]:
            pos += 1
            continue
        start, op = pos, 0
        for _ in range(3):
            op = op << 8 | data[pos]
            pos += 1
            if op in FORMATS:
                break
        else:
            raise ValueError(f"unknown opcode {data[start:start + 3].hex()} at {start:#x}")
        args = []
        for kind in FORMATS[op]:
            if kind == "s":
                n = struct.unpack_from("<H", data, pos)[0]
                args.append(data[pos + 2 : pos + 2 + n])
                pos += 2 + n
            else:
                n = _SIZE[kind]
                args.append(int.from_bytes(data[pos : pos + n], "little"))
                pos += n
        if pos > size:
            raise ValueError(f"command at {start:#x} runs past the end")
        out.append((start, op, args))
    return out


if __name__ == "__main__":
    for path in sys.argv[1:]:
        with open(path, "rb") as f:
            for offset, op, args in parse(f.read()):
                print(f"{offset:05x} {op:x}", *(a.decode("cp932", "replace") if isinstance(a, bytes) else a for a in args))
