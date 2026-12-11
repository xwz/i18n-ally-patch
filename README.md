# i18n Ally for WebStorm 2026.3: local compatibility patch

The JetBrains plugin i18n Ally 1.4.2.1 (`org.i18nally.jetbrainsideplugin`) is no longer maintained and does
not load on WebStorm 2026.3 (build 263). This repository patches the released jar so it runs again. It is a
personal workaround; the plugin's source code is not included.

- `dist/`: the patched plugin, ready to install (built with `build.sh`, tested 2026-12-12)
- `original/`: the unpatched 1.4.2.1 jar it is built from. It was already repacked by someone in July
  2024: no `<idea-version>` in its `plugin.xml`, `__MACOSX` entries in the archive.
- `src/`: the few classes the patch adds
- `tools/`: the patch scripts and the tools used to find the incompatibilities

What is changed and why, known issues, and how to handle the next WebStorm release: [PATCHES.md](PATCHES.md).

## Install

Quit WebStorm, then:

```sh
P=~/Library/Application\ Support/JetBrains/WebStorm2026.3/plugins/jetbrains-ide-plugin/lib
cp dist/*.jar "$P/"
rm -f "$P"/kotlin-stdlib*.jar
```

The plugin's `lib` folder must contain only the plugin jar and `annotations-13.0.jar`. The original plugin
ships four `kotlin-stdlib-1.8.20*.jar` files that break loading the settings; they have to go.

## Rebuild

```sh
PYTHON=/opt/local/bin/python3 ./build.sh [original plugin dir or jar] [WebStorm.app/Contents]
```

- Defaults: `original/instrumented-jetbrains-ide-plugin-1.4.2.1.jar.orig` and
  `/Applications/WebStorm.app/Contents`. The original can also be an unpatched `jetbrains-ide-plugin`
  folder with `lib/instrumented-*.jar`.
- Needs JDK 25 or newer (WebStorm 2026.3 classes are class-file version 69); the script uses `$JAVA_HOME`
  if it is new enough, otherwise finds one with `/usr/libexec/java_home`.
- Needs `python3`; `PYTHON=` picks one (`/usr/bin/python3` is a broken shim on this machine).
- Output goes to `build/plugin/lib`. Run from a terminal, the script then asks whether to install it into
  WebStorm's plugin folder (quit WebStorm first). `PLUGIN_DIR=...` changes the target.
