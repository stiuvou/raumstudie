"""Geometrie im Grundriss: x nach rechts, z im Plan nach unten, Masse in Metern."""
import math

EPS = 1e-8


def turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def edges(poly):
    return zip(poly, poly[1:] + poly[:1])


def inside(p, poly):
    x, z = p
    hits = 0
    for a, b in edges(poly):
        if (a[1] > z) != (b[1] > z):
            hits += x < a[0] + (z-a[1])*(b[0]-a[0])/(b[1]-a[1])
    return hits % 2 == 1


def crosses(a, b, c, d):
    return turn(a, b, c)*turn(a, b, d) < -EPS and turn(c, d, a)*turn(c, d, b) < -EPS


def within(poly, room):
    return (all(inside(p, room) for p in poly)
            and not any(crosses(a, b, c, d) for a, b in edges(poly) for c, d in edges(room))
            and not any(inside(p, poly) for p in room))


def overlap(a, b):
    """Separating-axis test for convex footprints and door clearance sectors."""
    for poly in (a, b):
        for p, q in edges(poly):
            nx, nz = p[1]-q[1], q[0]-p[0]
            va = [x*nx+z*nz for x, z in a]
            vb = [x*nx+z*nz for x, z in b]
            if max(va) <= min(vb)+EPS or max(vb) <= min(va)+EPS:
                return False
    return True


def footprint(x, z, yaw, width, depth):
    c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    return [(x+u*c+v*s, z-u*s+v*c) for u, v in (
        (-width/2,-depth/2), (width/2,-depth/2), (width/2,depth/2), (-width/2,depth/2))]


def triangles(poly):
    ids = list(range(len(poly)))
    if sum(a[0]*b[1]-b[0]*a[1] for a, b in edges(poly)) < 0:
        ids.reverse()
    while len(ids) > 3:
        for n, b in enumerate(ids):
            a, c = ids[n-1], ids[(n+1) % len(ids)]
            if abs(turn(poly[a], poly[b], poly[c])) < EPS:
                ids.pop(n)
                break
            if turn(poly[a], poly[b], poly[c]) < 0:
                continue
            if any(min(turn(poly[a],poly[b],poly[p]), turn(poly[b],poly[c],poly[p]),
                       turn(poly[c],poly[a],poly[p])) >= -EPS for p in ids if p not in (a,b,c)):
                continue
            yield (a,b,c)
            ids.pop(n)
            break
        else:
            raise ValueError("Raumpolygon lässt sich nicht zerlegen. Innenkontur prüfen.")
    if len(ids) == 3:
        yield tuple(ids)


def wallframe(wall):
    a, b = wall['a'], wall['b']
    length = math.dist(a,b)
    if length <= 0 or wall['dicke'] <= 0:
        raise ValueError("Wandlänge und Wanddicke müssen positiv sein.")
    dx, dz = (b[0]-a[0])/length, (b[1]-a[1])/length
    def point(u, v=0):
        return (a[0]+dx*u-dz*v, a[1]+dz*u+dx*v)
    return length, point


def door_sectors(wall, opening):
    if opening.get("fluegel", 0) == 0:
        return
    _, point = wallframe(wall)
    start, end = opening['von'], opening['bis']
    count = opening['fluegel']
    if count not in (1, 2) or opening.get('band') not in ('anfang','ende') or opening.get('seite') not in (-1,1):
        raise ValueError("Türanschlag, Öffnungsseite und Anzahl Flügel prüfen.")
    width = (end-start)/count
    for i in range(count):
        forward = i == 0 if count == 2 else opening['band'] == 'anfang'
        hinge = start if forward else end
        # Circumscribed polygon encloses the complete swing between sample angles.
        radius = width / math.cos(math.pi/48)
        arc = [point(hinge+(1 if forward else -1)*radius*math.cos(j*math.pi/24),
                     opening['seite']*radius*math.sin(j*math.pi/24)) for j in range(13)]
        yield [point(hinge), *arc]
