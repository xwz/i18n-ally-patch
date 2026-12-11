import struct, zipfile, sys, os

def parse(data):
    if data[:4] != b'\xca\xfe\xba\xbe': return None
    pos = 8
    n = struct.unpack_from('>H', data, pos)[0]; pos += 2
    cp = [None]*n
    i = 1
    while i < n:
        t = data[pos]; pos += 1
        if t == 1:
            l = struct.unpack_from('>H', data, pos)[0]; pos += 2
            cp[i] = ('utf8', data[pos:pos+l].decode('utf-8', 'replace')); pos += l
        elif t in (3, 4): cp[i] = ('num',); pos += 4
        elif t in (5, 6): cp[i] = ('num',); pos += 8; i += 1
        elif t == 7: cp[i] = ('class', struct.unpack_from('>H', data, pos)[0]); pos += 2
        elif t == 8: cp[i] = ('str', struct.unpack_from('>H', data, pos)[0]); pos += 2
        elif t in (9, 10, 11):
            cp[i] = ({9: 'field', 10: 'method', 11: 'imethod'}[t],) + struct.unpack_from('>HH', data, pos); pos += 4
        elif t == 12: cp[i] = ('nat',) + struct.unpack_from('>HH', data, pos); pos += 4
        elif t == 15: cp[i] = ('mh',); pos += 3
        elif t == 16: cp[i] = ('mt',); pos += 2
        elif t in (17, 18): cp[i] = ('dyn',); pos += 4
        elif t in (19, 20): cp[i] = ('mod',); pos += 2
        else: raise ValueError('tag %d' % t)
        i += 1
    u = lambda k: cp[k][1]
    cname = lambda k: u(cp[k][1])
    acc, this, sup = struct.unpack_from('>HHH', data, pos); pos += 6
    ni = struct.unpack_from('>H', data, pos)[0]; pos += 2
    ifs = [cname(struct.unpack_from('>H', data, pos + 2*j)[0]) for j in range(ni)]; pos += 2*ni
    members = []
    for kind in ('field', 'method'):
        cnt = struct.unpack_from('>H', data, pos)[0]; pos += 2
        lst = []
        for _ in range(cnt):
            a, nm, ds, ac = struct.unpack_from('>HHHH', data, pos); pos += 8
            for _ in range(ac):
                l = struct.unpack_from('>I', data, pos + 2)[0]; pos += 6 + l
            lst.append((u(nm), u(ds), a))
        members.append(lst)
    refs = []
    for e in cp:
        if e and e[0] in ('field', 'method', 'imethod'):
            nat = cp[e[2]]
            refs.append((e[0], cname(e[1]), u(nat[1]), u(nat[2])))
    classes = [cname_ for cname_ in (u(e[1]) for e in cp if e and e[0] == 'class')]
    return dict(name=cname(this), sup=cname(sup) if sup else None, ifs=ifs, acc=acc,
                fields=members[0], methods=members[1], refs=refs, classes=classes)

def load(paths):
    idx = {}
    for p in paths:
        with zipfile.ZipFile(p) as z:
            for n in z.namelist():
                if n.endswith('.class'):
                    try:
                        c = parse(z.read(n))
                    except Exception as ex:
                        print('ERR', p, n, ex, file=sys.stderr); continue
                    if c: c['jar'] = os.path.basename(p); idx[c['name']] = c
    return idx

def jars(d):
    out = []
    for r, _, fs in os.walk(d):
        out += [os.path.join(r, f) for f in fs if f.endswith('.jar')]
    return sorted(out)
