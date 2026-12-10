"""Draw the two vibe-check listing-icon candidates (stdlib only).

Run: python3 -I gen_icon.py <out_dir>
Writes icon-transparent.png (green check on transparent) and icon-tile.png
(white check on a green rounded square), 1024x1024 RGBA, 4x supersampled.
Rows are built with whole-row operations per scanline span.
"""
import math, struct, sys, zlib, os

GREEN = (0x1F, 0x8A, 0x4C)
WHITE = (0xFF, 0xFF, 0xFF)
SIZE, SS = 1024, 4

def seg_cover(S):
    """Return per-supersample-row a list of (x0, x1) intervals covered by the check."""
    pts = [((0.20, 0.53), (0.42, 0.74)), ((0.42, 0.74), (0.82, 0.28))]
    w = 0.085
    spans = []
    for sy in range(S):
        v = (sy + 0.5) / S
        ivs = []
        for (ax, ay), (bx, by) in pts:
            # capsule: points within w of segment AB; solve on this row by sampling the x-range analytically
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            # endpoints circles and the slab; collect interval by scanning candidates via quadratic per piece
            lo, hi = None, None
            # slab part: |cross|/L <= w and 0<=t<=1
            L = math.sqrt(L2)
            # cross = (u-ax)*dy - (v-ay)*dx ; |cross| <= w*L -> u in [ax + ((v-ay)*dx - w*L)/dy, ...]
            cands = []
            if abs(dy) > 1e-12:
                u1 = ax + ((v - ay) * dx - w * L) / dy
                u2 = ax + ((v - ay) * dx + w * L) / dy
                ua, ub = min(u1, u2), max(u1, u2)
                # t = ((u-ax)dx + (v-ay)dy)/L2 in [0,1] -> u range
                if abs(dx) > 1e-12:
                    t0 = ax + (0 * L2 - (v - ay) * dy) / dx
                    t1 = ax + (1 * L2 - (v - ay) * dy) / dx
                    ta, tb = min(t0, t1), max(t0, t1)
                    a, b = max(ua, ta), min(ub, tb)
                    if a <= b:
                        cands.append((a, b))
            for cx, cy in ((ax, ay), (bx, by)):
                r2 = w * w - (v - cy) ** 2
                if r2 >= 0:
                    r = math.sqrt(r2)
                    cands.append((cx - r, cx + r))
            ivs.extend(cands)
        spans.append([(int(math.ceil(a * S - 0.5)), int(math.floor(b * S - 0.5)) + 1) for a, b in ivs])
    return spans

def rounded_square_spans(S, margin=0.0, radius=0.22):
    spans = []
    r = radius * S
    for sy in range(S):
        y = sy + 0.5
        if y < r:
            dy = r - y
            half = math.sqrt(max(0.0, r * r - dy * dy))
            spans.append([(int(math.ceil(r - half - 0.5)), int(math.floor(S - r + half - 0.5)) + 1)])
        elif y > S - r:
            dy = y - (S - r)
            half = math.sqrt(max(0.0, r * r - dy * dy))
            spans.append([(int(math.ceil(r - half - 0.5)), int(math.floor(S - r + half - 0.5)) + 1)])
        else:
            spans.append([(0, S)])
    return spans

def coverage(spans, S, ss):
    """Downsample supersampled row spans to per-pixel coverage 0..255 (bytearray rows)."""
    size = S // ss
    out = []
    for y in range(size):
        acc = [0] * (S + 1)
        for j in range(ss):
            for a, b in spans[y * ss + j]:
                a, b = max(0, a), min(S, b)
                if a < b:
                    acc[a] += 1
                    acc[b] -= 1
        run, col = 0, [0] * S
        for x in range(S):
            run += acc[x]
            col[x] = 1 if run > 0 else 0
        row = bytearray(size)
        for x in range(size):
            row[x] = sum(col[x * ss:(x + 1) * ss]) * 0 + 0  # placeholder
        # proper: count per subsample row separately to keep union semantics per row
        out.append(row)
    return out

def cov_rows(spans, S, ss):
    size = S // ss
    rows = []
    for y in range(size):
        total = [0] * size
        for j in range(ss):
            mark = bytearray(S)
            for a, b in spans[y * ss + j]:
                a, b = max(0, a), min(S, b)
                if a < b:
                    mark[a:b] = b"\x01" * (b - a)
            for x in range(size):
                total[x] += sum(mark[x * ss:(x + 1) * ss])
        rows.append([t * 255 // (ss * ss) for t in total])
    return rows

def write_png(path, rgba_rows, size):
    raw = b"".join(b"\x00" + bytes(r) for r in rgba_rows)
    c = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    with open(path, "wb") as fh:
        fh.write(b"\x89PNG\r\n\x1a\n" + c(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
                 + c(b"IDAT", zlib.compress(raw, 9)) + c(b"IEND", b""))

def main(out):
    S = SIZE * SS
    check = cov_rows(seg_cover(S), S, SS)
    tile = cov_rows(rounded_square_spans(S), S, SS)
    # transparent: green with alpha = check coverage
    rows = []
    for y in range(SIZE):
        r = bytearray()
        for a in check[y]:
            r += bytes(GREEN) + bytes([a])
        rows.append(r)
    write_png(os.path.join(out, "icon-transparent.png"), rows, SIZE)
    # tile: green tile (alpha = tile cov), white check blended over green
    rows = []
    for y in range(SIZE):
        r = bytearray()
        for ta, ca in zip(tile[y], check[y]):
            f = ca / 255.0
            px = [round(g * (1 - f) + w * f) for g, w in zip(GREEN, WHITE)]
            r += bytes(px) + bytes([ta])
        rows.append(r)
    write_png(os.path.join(out, "icon-tile.png"), rows, SIZE)

if __name__ == "__main__":
    main(sys.argv[1])
