"""Contact sheet: icon at 256 and 32 px on white and #1E1E1E. stdlib PNG decode (all filters)."""
import struct, sys, zlib
def read_png(path):
    d = open(path, "rb").read(); i = 8; idat = b""; w = h = ct = None
    while i < len(d):
        n, = struct.unpack(">I", d[i:i+4]); t = d[i+4:i+8]; body = d[i+8:i+8+n]; i += 12 + n
        if t == b"IHDR": w, h, bd, ct = struct.unpack(">IIBB", body[:10])
        elif t == b"IDAT": idat += body
    bpp = {6: 4, 2: 3, 4: 2, 0: 1}[ct]; raw = zlib.decompress(idat); stride = w * bpp
    rows, prev, p = [], bytearray(stride), 0
    for _ in range(h):
        f = raw[p]; line = bytearray(raw[p+1:p+1+stride]); p += 1 + stride
        for x in range(stride):
            a = line[x-bpp] if x >= bpp else 0; b = prev[x]; c = prev[x-bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2*c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line); prev = line
    px = [[tuple(r[x*bpp:(x+1)*bpp]) + ((255,) if bpp == 3 else ()) for x in range(w)] for r in rows]
    return w, h, px
def write_png(path, rows, w, h):
    raw = b"".join(b"\x00" + bytes(r) for r in rows)
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    open(path, "wb").write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + c(b"IDAT", zlib.compress(raw, 9)) + c(b"IEND", b""))
def main(out, p256, p32):
    tiles = [read_png(p256), read_png(p32)]
    bgs = [(255, 255, 255), (0x1E, 0x1E, 0x1E)]
    pad, cell = 24, 256
    W = pad + (cell + pad) * 4; H = cell + 2 * pad
    canvas = [[(200, 200, 200)] * W for _ in range(H)]
    col = 0
    for bg in bgs:
        for (w, h, px) in tiles:
            x0 = pad + col * (cell + pad)
            for y in range(cell):
                for x in range(cell):
                    canvas[pad + y][x0 + x] = bg
            ox, oy = x0 + (cell - w) // 2, pad + (cell - h) // 2
            for y in range(h):
                for x in range(w):
                    r, g, b, a = px[y][x]; f = a / 255.0
                    canvas[oy + y][ox + x] = tuple(round(cc * f + bb * (1 - f)) for cc, bb in zip((r, g, b), bg))
            col += 1
    write_png(out, [bytearray(v for p in row for v in p) for row in canvas], W, H)
main(*sys.argv[1:4])
