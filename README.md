# i18n Ally for WebStorm 2026.3: local compatibility patch

The JetBrains plugin i18n Ally 1.4.2.1 (`org.i18nally.jetbrainsideplugin`) is no longer maintained and does
not load on WebStorm 2026.3 (build 263). This repository patches the released jar so it runs again. It is a
personal workaround; the plugin's source code is not included.

- `dist/`: the patched plugin as an installable zip, version `1.4.2.1-ws263.1` (built with `build.sh`)
- `original/`: the unpatched 1.4.2.1 jar it is built from, and the `annotations-13.0.jar` it ships with.
  The jar was already repacked by someone in July 2024: no `<idea-version>` in its `plugin.xml`,
  `__MACOSX` entries in the archive.
- `src/`: the few classes the patch adds
- `tools/`: the patch scripts and the tools used to find the incompatibilities

What is changed and why, known issues, and how to handle the next WebStorm release: [PATCHES.md](PATCHES.md).

## Install

1. In WebStorm 2026.3: Settings → Plugins → ⚙ → Install Plugin from Disk…
2. Pick `dist/i18n-ally-1.4.2.1-ws263.1.zip`.
3. Restart WebStorm.

This should replace an installed i18n Ally (same plugin ID), including the four `kotlin-stdlib-1.8.20*.jar` files
the original ships: they make the settings disappear after a restart. To check, Settings → Plugins should
show i18n Ally `1.4.2.1-ws263.1`, and the plugin folder
(`~/Library/Application Support/JetBrains/WebStorm2026.3/plugins/jetbrains-ide-plugin/lib` on macOS) should
hold only the plugin jar and `annotations-13.0.jar`.

Only tested with WebStorm 2026.3 on macOS. The plugin is Lokalise's; check before sharing it outside your team.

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
- Output: the plugin folder in `build/plugin/lib` and the zip in `dist/`. The version is `VERSION` at the
  top of `tools/patch.py`; bump its last part for each build you hand out.
- Run from a terminal, the script then asks whether to copy the jars straight into WebStorm's plugin
  folder (quit WebStorm first). `PLUGIN_DIR=...` changes the target.
