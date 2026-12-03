#!/usr/bin/env python3
"""mpd2shp.py: terraferma di un file mappa di GrADS (mpdset) come shapefile di poligoni.

  mpd2shp.py mappa uscita[.shp]

Le coste (livello 0) e i laghi (livello 2) del file mappa sono spezzati in
record di al piu' 255 punti: qui sono ricuciti in anelli chiusi, con gli stessi
vertici, cosi' il bordo del riempimento coincide con la linea di 'draw map'.
Gli anelli contenuti in un numero dispari di altri anelli (laghi, mari chiusi
come il Caspio) sono buchi della terraferma che li contiene; quelli a profondita'
pari (isole nei laghi) sono di nuovo terraferma. Ogni terra emersa e' un poligono
a una sola parte: i buchi sono cuciti all'anello esterno con un ponte percorso
avanti e indietro, che nel riempimento si annulla (draw shp riempie le parti
una per una e non conosce i buchi). I buchi hanno verso opposto all'anello
esterno, cosi' valgono sia la regola even-odd sia quella nonzero.

Uso in GrADS (solo Cairo: X11 non ha la trasparenza):
  set rgb 250 0 0 0 0           (bordo invisibile)
  set rgb 251 128 128 128 60    (velo)
  set line 250
  set shpopts 251
  draw shp terraferma/mres_land
"""
import struct, sys
from bisect import bisect_left, bisect_right

EPS = 1e-6

def read_map(fn, levels):
    f = open(fn, 'rb').read()
    i = 0
    out = {l: [] for l in levels}
    while i < len(f):
        t = f[i]
        if t != 1:
            raise SystemExit('%s: record di tipo %d a %d' % (fn, t, i))
        lvl, n = f[i+1], f[i+2]
        if lvl in out:
            pts = []
            for k in range(n):
                b = f[i+3+6*k:i+9+6*k]
                lon = (b[0]*65536 + b[1]*256 + b[2]) / 1e4
                lat = (b[3]*65536 + b[4]*256 + b[5]) / 1e4 - 90.0
                pts.append((lon, lat))
            if len(pts) > 1:
                out[lvl].append(pts)
        i += 3 + 6*n
    return out

def key(p):
    return (round(p[0] % 360.0, 4) % 360.0, round(p[1], 4))

def same(a, b):
    return abs(a[0]-b[0]) < EPS and abs(a[1]-b[1]) < EPS

def chain(segs):
    """ricuce i segmenti in anelli; torna (anelli, catene non chiuse)"""
    rings, opens = [], []
    for s in segs:
        (rings if same(s[0], s[-1]) else opens).append(s)
    start = {}
    for k, s in enumerate(opens):
        start.setdefault(key(s[0]), []).append(k)
    used = [False]*len(opens)
    left = []
    for k in range(len(opens)):
        if used[k]:
            continue
        used[k] = True
        r = list(opens[k])
        while not same(r[-1], r[0]):
            nx = [j for j in start.get(key(r[-1]), []) if not used[j]]
            if not nx:
                break
            j = nx[0]
            used[j] = True
            s = opens[j]
            d = round((r[-1][0] - s[0][0]) / 360.0) * 360.0  # attraverso 0/360
            r += [(x+d, y) for x, y in s[1:]]
        if same(r[-1], r[0]):
            r[-1] = r[0]
            rings.append(r)
        else:
            left.append(r)
    # catene rimaste: prima si uniscono tra loro (fine di una = inizio di
    # un'altra); poi una catena che finisce su un meridiano di taglio (0, 180)
    # continua con quella che vi comincia piu' vicina in latitudine (entro 1
    # grado), lungo il meridiano; un giro del globo (Antartide) si chiude dal polo
    merged = True
    while merged:
        merged = False
        for r in left:
            for s in left:
                if s is not r and key(s[0]) == key(r[-1]):
                    d = round((r[-1][0] - s[0][0]) / 360.0) * 360.0
                    r += [(x+d, y) for x, y in s[1:]]
                    left.remove(s)
                    merged = True
                    break
            if merged:
                break
    bad = 0
    while left:
        r = left.pop(0)
        while True:
            (x0, y0), (x1, y1) = r[0], r[-1]
            if same(r[0], r[-1]):
                r[-1] = r[0]; rings.append(r); break
            if abs(abs(x1-x0) - 360.0) < 1e-3 and abs(y1-y0) < 1e-3:
                py = -90.0 if y0 < 0 else 90.0
                rings.append(r + [(x1, py), (x0, py), r[0]]); break
            if abs((x1 % 180.0 + 90.0) % 180.0 - 90.0) > 1e-3:
                bad += 1
                sys.stderr.write('catena non chiusa: %d punti da %s a %s\n' % (len(r), r[0], r[-1]))
                break
            # su un meridiano di taglio: la stessa catena o la piu' vicina
            best, dy = None, abs(y1-y0) if abs((x1-x0) % 360.0) < 1e-3 or abs((x1-x0) % 360.0 - 360.0) < 1e-3 else 99.0
            for s in left:
                dd = (x1 - s[0][0]) % 360.0
                if (dd < 1e-3 or dd > 360.0 - 1e-3) and abs(s[0][1]-y1) < dy:
                    best, dy = s, abs(s[0][1]-y1)
            if dy > 1.0:
                bad += 1
                sys.stderr.write('catena non chiusa: %d punti da %s a %s\n' % (len(r), r[0], r[-1]))
                break
            if best is None:                    # si chiude lungo il meridiano
                r = r + [r[0]]
                continue
            left.remove(best)
            d = round((x1 - best[0][0]) / 360.0) * 360.0
            r = r + [(x+d, y) for x, y in best]
    return rings, bad

def area(r):
    a = 0.0
    for (x0, y0), (x1, y1) in zip(r, r[1:]):
        a += x0*y1 - x1*y0
    return a / 2.0

class Ring:
    def __init__(self, pts):
        self.p = pts
        self.a = area(pts)
        xs = [x for x, y in pts]; ys = [y for x, y in pts]
        self.box = (min(xs), max(xs), min(ys), max(ys))
        self.idx = None
        self.parent = None
        self.kids = []

    def index(self):
        # lati ordinati per latitudine minima, con la massima estensione in lat:
        # per un raggio orizzontale si guardano solo i lati che possono tagliarlo
        e = []
        for (x0, y0), (x1, y1) in zip(self.p, self.p[1:]):
            if y0 != y1:
                e.append((min(y0, y1), max(y0, y1), x0, y0, x1, y1))
        e.sort()
        self.idx = ([t[0] for t in e], e, max([t[1]-t[0] for t in e] or [0]))

    def contains(self, x, y):
        x0b, x1b, y0b, y1b = self.box
        for sx in (0.0, 360.0, -360.0):
            xx = x + sx
            if x0b <= xx <= x1b and y0b <= y <= y1b and self._pip(xx, y):
                return True
        return False

    def _pip(self, x, y):
        if self.idx is None:
            self.index()
        ylo, e, h = self.idx
        inside = False
        for k in range(bisect_left(ylo, y - h), bisect_right(ylo, y)):
            _, ymax, xa, ya, xb, yb = e[k]
            if (ya > y) != (yb > y):
                if x < xa + (y - ya) * (xb - xa) / (yb - ya):
                    inside = not inside
        return inside

def probe(r):
    # un punto dell'anello lontano dai vertici (meta' del lato piu' lungo
    # tra i primi) per non cadere su un vertice in comune con altri anelli
    best = max(range(min(len(r.p)-1, 50)),
               key=lambda k: (r.p[k+1][0]-r.p[k][0])**2 + (r.p[k+1][1]-r.p[k][1])**2)
    (x0, y0), (x1, y1) = r.p[best], r.p[best+1]
    return (x0+x1)/2.0, (y0+y1)/2.0

def nest(rings):
    rs = sorted(rings, key=lambda r: abs(r.a))   # piccoli prima
    for i, r in enumerate(rs):
        x, y = probe(r)
        for c in rs[i+1:]:                      # il contenitore piu' piccolo
            if abs(c.a) <= abs(r.a):
                continue
            bx0, bx1, by0, by1 = c.box
            if not (by0 <= y <= by1):
                continue
            if c.contains(x, y):
                r.parent = c
                c.kids.append(r)
                break
    for r in rs:
        d, p = 0, r.parent
        while p is not None:
            d += 1; p = p.parent
        r.depth = d
    return rs

def oriented(pts, ccw):
    return pts if (area(pts) > 0) == ccw else pts[::-1]

def nearest(grid, cell, pts, x, y):
    """indice del vertice di pts piu' vicino a (x,y), con la griglia a celle"""
    cx, cy = int(x // cell), int(y // cell)
    best, bd, r = None, None, 0
    while True:
        for i in range(cx - r, cx + r + 1):
            for j in range(cy - r, cy + r + 1):
                if max(abs(i - cx), abs(j - cy)) != r:
                    continue
                for k in grid.get((i, j), ()):
                    d = (pts[k][0] - x) ** 2 + (pts[k][1] - y) ** 2
                    if bd is None or d < bd:
                        best, bd = k, d
        # oltre l'anello r le celle distano almeno r*cell
        if best is not None and bd <= (r * cell) ** 2:
            return best
        r += 1

def polygons(rs):
    """terre emerse: l'anello esterno con i buchi cuciti da un ponte corto (dal
    vertice del buco al vertice della costa piu' vicino, andata e ritorno): nel
    riempimento il ponte si annulla, ma con l'antialiasing resta un filo, piu'
    corto possibile"""
    out = []
    for r in rs:
        if r.depth % 2:
            continue
        p = oriented(r.p, False)            # esterno orario (convenzione ESRI)
        if not r.kids:
            out.append(p)
            continue
        cell = 1.0
        grid = {}
        for k, (x, y) in enumerate(p[:-1]):
            grid.setdefault((int(x // cell), int(y // cell)), []).append(k)
        ins = {}
        for h in r.kids:
            hp = oriented(h.p, True)[:-1]
            # il buco nel sistema di longitudini dell'anello esterno
            x0b, x1b = r.box[0], r.box[1]
            cx = (h.box[0] + h.box[1]) / 2.0
            d = 0.0
            for sx in (0.0, 360.0, -360.0):
                if x0b <= cx + sx <= x1b:
                    d = sx
                    break
            hp = [(x + d, y) for x, y in hp]
            # il vertice del buco piu' vicino alla costa, e quello della costa
            best = None
            for j in range(0, len(hp), max(1, len(hp) // 50)):
                k = nearest(grid, cell, p, hp[j][0], hp[j][1])
                dd = (p[k][0] - hp[j][0]) ** 2 + (p[k][1] - hp[j][1]) ** 2
                if best is None or dd < best[0]:
                    best = (dd, j, k)
            _, j, k = best
            ring = hp[j:] + hp[:j] + [hp[j]]
            ins.setdefault(k, []).append(ring)
        q = []
        for k, v in enumerate(p[:-1]):
            q.append(v)
            for ring in ins.get(k, ()):
                q += ring + [v]             # ponte: v -> buco -> v
        q.append(q[0])
        out.append(q)
    return out

def write_shp(base, polys):
    recs = []
    for k, p in enumerate(polys):
        xs = [x for x, y in p]; ys = [y for x, y in p]
        box = (min(xs), min(ys), max(xs), max(ys))
        c = struct.pack('<i4d2ii', 5, *box, 1, len(p), 0)
        c += b''.join(struct.pack('<2d', x, y) for x, y in p)
        recs.append((box, c))
    allb = (min(b[0] for b, _ in recs), min(b[1] for b, _ in recs),
            max(b[2] for b, _ in recs), max(b[3] for b, _ in recs))
    def header(nbytes):
        return struct.pack('>7i', 9994, 0, 0, 0, 0, 0, nbytes // 2) + \
               struct.pack('<2i4d4d', 1000, 5, *allb, 0, 0, 0, 0)
    body = b''; shx = b''; off = 100
    for k, (_, c) in enumerate(recs):
        shx += struct.pack('>2i', off // 2, len(c) // 2)
        rec = struct.pack('>2i', k+1, len(c) // 2) + c
        body += rec; off += len(rec)
    open(base + '.shp', 'wb').write(header(100 + len(body)) + body)
    open(base + '.shx', 'wb').write(header(100 + 8*len(recs)) + shx)
    # dbf con il solo campo ID
    n = len(recs)
    dbf = struct.pack('<4BIHH20x', 3, 126, 12, 3, n, 32 + 32 + 1, 1 + 8)
    dbf += struct.pack('<11sc4xBB14x', b'ID', b'N', 8, 0) + b'\r'
    dbf += b''.join(b' ' + ('%8d' % (k+1)).encode() for k in range(n)) + b'\x1a'
    open(base + '.dbf', 'wb').write(dbf)
    open(base + '.prj', 'w').write('GEOGCS["GCS_WGS_1984",DATUM["D_WGS_1984",SPHEROID'
                                   '["WGS_1984",6378137,298.257223563]],PRIMEM["Greenwich",0],'
                                   'UNIT["Degree",0.017453292519943295]]')

def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    segs = read_map(sys.argv[1], (0, 2))
    rings = []
    for lvl in (0, 2):
        rr, bad = chain(segs[lvl])
        sys.stderr.write('livello %d: %d record, %d anelli, %d catene non chiuse\n'
                         % (lvl, len(segs[lvl]), len(rr), bad))
        rings += [Ring(r) for r in rr if len(r) >= 4]
    rs = nest(rings)
    polys = polygons(rs)
    nh = sum(1 for r in rs if r.depth % 2)
    sys.stderr.write('%d terre emerse, %d buchi (laghi, mari chiusi), %d punti\n'
                     % (len(polys), nh, sum(map(len, polys))))
    base = sys.argv[2][:-4] if sys.argv[2].endswith('.shp') else sys.argv[2]
    write_shp(base, polys)

if __name__ == '__main__':
    main()
