import sys, zipfile, os
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import cf
base, plugdir = sys.argv[1], sys.argv[2]
where = {}; zips = {}
libjars = cf.jars(base + '/platform-lib') + cf.jars(base + '/js') + [j for j in cf.jars(plugdir) if 'instrumented' not in j]
for p in libjars:
    try: z = zipfile.ZipFile(p)
    except Exception as e: print('skip', p, e); continue
    zips[p] = z
    for n in z.namelist():
        if n.endswith('.class'): where.setdefault(n[:-6], p)
print(len(libjars), 'jars,', len(where), 'classes available')
pl = cf.load([j for j in cf.jars(plugdir) if 'instrumented' in j])
cache = {}
def get(n):
    if n in pl: return pl[n]
    if n not in cache:
        p = where.get(n)
        cache[n] = cf.parse(zips[p].read(n + '.class')) if p else None
        if cache[n]: cache[n]['jar'] = os.path.basename(p)
    return cache[n]
OBJ = {'getClass','hashCode','equals','toString','clone','notify','notifyAll','wait','finalize','<init>'}
JDK = ('java/', 'javax/', 'jdk/', 'sun/', 'org/w3c/', 'org/xml/')
def find(owner, kind, name, desc, seen):
    if owner in seen: return False
    seen.add(owner)
    if owner == 'java/lang/Object': return True if name in OBJ else False
    if owner.startswith(JDK): return None
    c = get(owner)
    if not c: return None
    lst = c['fields'] if kind == 'field' else c['methods']
    if any(n == name and d == desc for n, d, _ in lst): return True
    res = False
    for p in [c['sup']] + c['ifs']:
        if not p: continue
        r = find(p, kind, name, desc, seen)
        if r: return True
        if r is None: res = None
    return res
bad = {}; ok = 0; missing = {}; unk = {}
for c in pl.values():
    for n in c['classes']:
        n = n.lstrip('[')
        if n.startswith('L') and n.endswith(';'): n = n[1:-1]
        if len(n) < 2 or n.startswith(JDK) or get(n): continue
        missing.setdefault(n, set()).add(c['name'])
    for kind, owner, name, desc in c['refs']:
        if owner.startswith('[') or owner.startswith(JDK) or not get(owner) or owner in pl: continue
        r = find(owner, 'field' if kind == 'field' else 'method', name, desc, set())
        key = (owner, name, desc)
        if r: ok += 1
        elif r is None: unk.setdefault(key, set()).add(c['name'])
        else: bad.setdefault(key, set()).add(c['name'])
print('resolved refs:', ok, ' unknown (inherits from JDK/unavailable):', len(unk))
print('\nBROKEN MEMBERS (%d):' % len(bad))
for k, v in sorted(bad.items()):
    print(' %s.%s %s' % k); print('     used by:', ', '.join(sorted(x.split('/')[-1] for x in v))[:300])
    c = get(k[0]); cand = [m for m in c['methods'] + c['fields'] if m[0] == k[1]]
    for m in cand[:6]: print('     now:', m[0], m[1])
print('\nUNKNOWN:')
for k, v in sorted(unk.items()): print('  %s.%s %s' % k)
print('\nMISSING CLASSES by package prefix:')
grp = {}
for n, v in missing.items(): grp.setdefault('/'.join(n.split('/')[:3]), []).append((n, v))
for g, items in sorted(grp.items()):
    print(' ', g, len(items))
    if g.startswith(('com/intellij', 'org/jetbrains', 'kotlin')) and not g.startswith(('com/jetbrains/php', 'com/jetbrains/twig')):
        for n, v in sorted(items)[:0]: print('      ', n, '<-', sorted(x.split('/')[-1] for x in v)[:3])
