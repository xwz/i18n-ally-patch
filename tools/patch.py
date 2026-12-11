import sys, struct, zipfile, os, shutil
import os as _os; sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__)))
import cf
src_dir, out_dir, shim_dir = sys.argv[1], sys.argv[2], sys.argv[3]
JS = 'com/intellij/lang/javascript/'
OLD_LFT = 'Lcom/intellij/openapi/fileTypes/LanguageFileType;'
RETYPE = {JS + 'FlowJSFileType', JS + 'TypeScriptJSXFileType'}
RENAME = {'com/intellij/lang/ecmascript6/JSXHarmonyFileType': JS + 'JSXFileType',
          'Lcom/intellij/lang/ecmascript6/JSXHarmonyFileType;': 'L' + JS + 'JSXFileType;'}
XML_TOKENS = {'XML_ATTRIBUTE_VALUE_END_DELIMITER','XML_ATTRIBUTE_VALUE_START_DELIMITER','XML_ATTRIBUTE_VALUE_TOKEN','XML_DATA_CHARACTERS','XML_ENTITY_REF_TOKEN','XML_EQ','XML_NAME','XML_START_TAG_START','XML_TAG_END'}
SCOPE_OLD = '(Lcom/intellij/openapi/actionSystem/DataContext;Lcom/intellij/openapi/project/Project;Ljava/lang/Boolean;)Lcom/intellij/analysis/AnalysisScope;'
SCOPE_NEW = SCOPE_OLD.replace('Ljava/lang/Boolean;', 'Z')

VERSION = '1.4.2.1-ws263.1'  # bump the last part for each new patched build

def utf8(s):
    b = s.encode('utf-8'); return b'\x01' + struct.pack('>H', len(b)) + b

def patch(data):
    pos = 8
    n = struct.unpack_from('>H', data, pos)[0]; pos += 2
    ent = [None]*n; i = 1
    while i < n:
        st = pos; t = data[pos]; pos += 1; wide = False
        if t == 1: pos += 2 + struct.unpack_from('>H', data, pos)[0]
        elif t in (3, 4, 9, 10, 11, 12, 17, 18): pos += 4
        elif t in (5, 6): pos += 8; wide = True
        elif t in (7, 8, 16, 19, 20): pos += 2
        elif t == 15: pos += 3
        else: raise ValueError(t)
        ent[i] = bytearray(data[st:pos]); i += 2 if wide else 1
    rest = data[pos:]
    s = lambda k: ent[k][3:].decode('utf-8', 'replace')
    extra, changes = [], []
    def add(raw):
        extra.append(raw); return n + len(extra) - 1
    def ref(k):
        ci, ni = struct.unpack_from('>HH', ent[k], 1)
        nmi, dsi = struct.unpack_from('>HH', ent[ni], 1)
        return ci, nmi, dsi, s(struct.unpack_from('>H', ent[ci], 1)[0]), s(nmi), s(dsi)
    for k in range(1, n):
        e = ent[k]
        if e is not None and e[0] == 1 and s(k) in RENAME:
            changes.append('rename %s -> %s' % (s(k), RENAME[s(k)])); ent[k] = bytearray(utf8(RENAME[s(k)]))
    bool_valueof = scope_ref = None; cache = {}
    for k in range(1, n):
        e = ent[k]
        if e is None or e[0] not in (9, 10, 11): continue
        ci, nmi, dsi, owner, name, desc = ref(k)
        if e[0] == 9 and owner in RETYPE and name == 'INSTANCE' and desc == OLD_LFT:
            nat = add(b'\x0c' + struct.pack('>HH', nmi, add(utf8('L' + owner + ';'))))
            ent[k] = bytearray(b'\x09' + struct.pack('>HH', ci, nat)); changes.append('retype %s.INSTANCE' % owner)
        elif e[0] == 11 and owner == 'com/intellij/ui/dsl/builder/Row' and name == 'actionsButton$default':
            cls = add(b'\x07' + struct.pack('>H', add(utf8('com/intellij/ui/dsl/builder/ExtensionsKt'))))
            ent[k] = bytearray(b'\x0a' + struct.pack('>H', cls) + e[3:5]); changes.append('Row.actionsButton$default -> ExtensionsKt')
        elif e[0] == 9 and owner == 'com/intellij/psi/xml/XmlElementType' and name in XML_TOKENS:
            if 'xmltok' not in cache: cache['xmltok'] = add(b'\x07' + struct.pack('>H', add(utf8('com/intellij/psi/xml/XmlTokenType'))))
            ent[k] = bytearray(b'\x09' + struct.pack('>H', cache['xmltok']) + e[3:5]); changes.append('XmlElementType.%s -> XmlTokenType' % name)
        elif e[0] == 10 and owner == 'java/lang/Boolean' and name == 'valueOf' and desc == '(Z)Ljava/lang/Boolean;':
            bool_valueof = k
        elif e[0] == 10 and owner == 'com/intellij/analysis/AnalysisActionUtils' and name == 'getInspectionScope' and desc == SCOPE_OLD:
            scope_ref = k
    if scope_ref:
        seq = b'\xb8' + struct.pack('>H', bool_valueof) + b'\xb8' + struct.pack('>H', scope_ref)
        assert rest.count(seq) == 1, rest.count(seq)
        rest = rest.replace(seq, b'\x00\x00\x00' + seq[3:])
        ci, nmi = ref(scope_ref)[:2]
        nat = add(b'\x0c' + struct.pack('>HH', nmi, add(utf8(SCOPE_NEW))))
        ent[scope_ref] = bytearray(b'\x0a' + struct.pack('>HH', ci, nat)); changes.append('getInspectionScope(Boolean) -> (boolean), boxing call removed')
    out = data[:8] + struct.pack('>H', n + len(extra)) + b''.join(bytes(e) for e in ent if e is not None) + b''.join(extra) + rest
    return out, changes

if os.path.exists(out_dir): shutil.rmtree(out_dir)
shutil.copytree(src_dir, out_dir, ignore=shutil.ignore_patterns('.DS_Store'))
for f in os.listdir(out_dir + '/lib'):
    if f.startswith('kotlin-stdlib'): os.remove(os.path.join(out_dir, 'lib', f)); print('removed bundled', f)
jar = [f for f in os.listdir(out_dir + '/lib') if f.startswith('instrumented')][0]
src = os.path.join(src_dir, 'lib', jar); dst = os.path.join(out_dir, 'lib', jar)
total = 0; overridden = 0
override_dir = sys.argv[4] if len(sys.argv) > 4 else None
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zo:
    names = set(zi.namelist())
    for it in zi.infolist():
        data = zi.read(it.filename)
        ov = os.path.join(override_dir, it.filename) if override_dir else None
        if ov and os.path.isfile(ov):
            data = open(ov, 'rb').read(); print('replaced with rewritten class:', it.filename.split('/')[-1]); overridden += 1
        if it.filename.endswith('.class') and not it.filename.startswith('__MACOSX'):
            new, ch = patch(data)
            if ch:
                cf.parse(new); print(it.filename.split('/')[-1]); [print('   ', c) for c in ch]; total += 1; data = new
            else:
                assert new == data, it.filename
        if it.filename == 'META-INF/plugin.xml':
            x = data.decode('utf-8'); anchor = '<depends>com.intellij.modules.platform</depends>'
            assert x.count(anchor) == 1 and 'com.intellij.modules.json' not in x
            x = x.replace(anchor, anchor + '\n  <depends>com.intellij.modules.json</depends>')
            a2 = '<extensions defaultExtensionNs="com.intellij">'
            i = x.index(a2 + '\n    <applicationConfigurable id="allyConfigurable"')
            x = x[:i] + a2 + '\n    <postStartupActivity implementation="org.i18nally.jetbrainsideplugin.patch.LoadConfigOnStartupActivity"/>' + x[i + len(a2):]
            # Own version, so a patched install can be told apart from the original 1.4.2.1.
            assert x.count('<version>1.4.2.1</version>') == 1
            x = x.replace('<version>1.4.2.1</version>', '<version>' + VERSION + '</version>')
            data = x.encode('utf-8'); print('plugin.xml: added dependency on com.intellij.modules.json, version', VERSION)
        if it.filename == 'META-INF/sources/plainjs.xml':
            # LanguageFolding only falls back to the base language (JavaScript) when nothing is registered for the
            # file's own language. jsx.xml registers a builder for "TypeScript" that rejects plain TS, so .ts files
            # never reached the plain JS builder. Register it for TypeScript directly.
            x = data.decode('utf-8')
            fb = ('        <lang.foldingBuilder\n            language="JavaScript"\n'
                  '            implementationClass="org.i18nally.jetbrainsideplugin.folding.js.PlainJsFoldingBuilder"/>')
            assert x.count(fb) == 1, 'plainjs.xml folding builder not found'
            x = x.replace(fb, fb + '\n\n' + fb.replace('"JavaScript"', '"TypeScript"'))
            data = x.encode('utf-8'); print('plainjs.xml: plain JS folding registered for TypeScript')
        zo.writestr(it, data, compress_type=it.compress_type)
    added = 0
    for r, _, fs in os.walk(shim_dir):
        for f in sorted(fs):
            p = os.path.join(r, f); arc = os.path.relpath(p, shim_dir)
            assert arc not in names, arc
            zo.write(p, arc); added += 1
print('patched classes:', total, ' stand-in classes added:', added)
