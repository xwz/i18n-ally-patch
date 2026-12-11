import sys, zipfile, os, shutil
src, dst = sys.argv[1], sys.argv[2]
if os.path.exists(dst): shutil.rmtree(dst)
shutil.copytree(src, dst)
jar = [f for f in os.listdir(dst + '/lib') if f.startswith('instrumented')][0]
with zipfile.ZipFile(os.path.join(src, 'lib', jar)) as zi, zipfile.ZipFile(os.path.join(dst, 'lib', jar), 'w', zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        if it.filename.startswith('__MACOSX'): continue
        d = zi.read(it.filename)
        if it.filename == 'META-INF/plugin.xml':
            s = d.decode('utf-8'); assert '<idea-version' not in s
            i = s.index('<depends>'); d = (s[:i] + '<idea-version since-build="231"/>\n  ' + s[i:]).encode('utf-8')
        zo.writestr(it, d)
