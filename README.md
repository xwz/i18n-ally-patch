# i18n Ally for WebStorm 2026.3: local compatibility patch

The JetBrains plugin i18n Ally 1.4.2.1 (`org.i18nally.jetbrainsideplugin`) is no longer maintained and does
not load on WebStorm 2026.3 (build 263). This repository holds a binary patch that makes it run again, the
sources of the few classes the patch adds, and the tools used to find the incompatibilities.

It is a personal workaround. The plugin itself is not included in source form; `dist/` holds the patched
jar built on 2026-12-12 from the 1.4.2.1 release.

## Install

Quit WebStorm, then:

```sh
P=~/Library/Application\ Support/JetBrains/WebStorm2026.3/plugins/jetbrains-ide-plugin/lib
cp dist/instrumented-jetbrains-ide-plugin-1.4.2.1.jar "$P/"
rm -f "$P"/kotlin-stdlib*.jar
```

The plugin's `lib` folder must contain only the plugin jar and `annotations-13.0.jar`. The original ships
four `kotlin-stdlib-1.8.20*.jar` files; they have to go (see below).

## What the patch changes

| Symptom on 2026.3 | Cause | Fix |
|---|---|---|
| `NoSuchFieldError: FlowJSFileType ... INSTANCE` at startup | JS file type fields were retyped, `JSXHarmonyFileType` became `com.intellij.lang.javascript.JSXFileType` | field references rewritten in the three JSX indexers |
| `NoSuchMethodError: Row.actionsButton$default` when adding a source | method moved to `com.intellij.ui.dsl.builder.ExtensionsKt` | call repointed |
| `getInspectionScope` not found | parameter changed from `Boolean` to `boolean` | call repointed, boxing removed |
| key-name popup and "profile unavailable" panel | Kotlin UI DSL v1 (`com.intellij.ui.layout` rows and cells) was removed | small stand-in in `src/layout-shim` |
| `NoSuchFieldError: XmlElementType.XML_START_TAG_START` in JSX inspections | XML token constants now live in `XmlTokenType` | 26 field references repointed |
| `NoClassDefFoundError` on JSON classes | JSON support became a separate plugin | `<depends>com.intellij.modules.json</depends>` in `plugin.xml` |
| settings vanish after restart ("no Creators" from Jackson) | the bundled Kotlin stdlib gives the plugin its own `kotlin.Metadata`, so the IDE's jackson-module-kotlin does not see Kotlin classes | bundled `kotlin-stdlib*.jar` removed |
| "Read access is allowed from inside read-action only" in the source settings | UI thread no longer has implicit read access | `JsReplacementTemplate.makePositions` wrapped in a read action (`tools/AsmPatch.java`, `PatchSupport`) |

`LoadConfigOnStartupActivity` is a fallback that loads `.idea/i18nally.json` if the plugin has not done so
by the time startup activities run, and logs one line starting with `i18n Ally patch:`.

Known and left alone: the plugin's own error-report submitter references a removed class, and a startup
warning asks to migrate `AllyNotDumbPostStartupActivity` to `ProjectActivity`. PHP, Twig, Blade, Vue and
`.po` support were not checked.

## Rebuild

```sh
./build.sh <dir of the original plugin> /Applications/WebStorm.app/Contents
```

The original plugin dir is the unpatched `jetbrains-ide-plugin` folder (with `lib/instrumented-*.jar`).
Needs JDK 25 (WebStorm 2026.3 classes are class-file version 69) and `python3` (`PYTHON=/path/to/python3`
to choose one). Output goes to `build/plugin/lib`.

## When the next WebStorm breaks it

1. Static check with the JetBrains Plugin Verifier (`verifier-cli`):
   `java -jar verifier-all.jar check-plugin <plugin dir> <IDE dir> -verification-reports-dir reports -offline`.
   The installed `plugin.xml` has no `<idea-version>` tag, which the verifier requires; `tools/forpv.py`
   makes a copy with one added, for the verifier only.
2. `tools/scan.py <dir with platform-lib and js> <plugin dir>` lists field and method references that no
   longer resolve, with the current candidates.
3. `tools/LinkAll.java` links every class of the plugin with `-Xverify:all` against the IDE jars and reports
   platform interface methods the plugin does not implement.
4. Static checks do not find behavioural changes (threading rules, class loading). For those, read
   `~/Library/Logs/JetBrains/WebStorm<version>/idea.log`. Vineflower decompiles both the plugin and the
   platform well enough to follow a stack trace.

`tools/patch.py` applies the constant-pool edits; each rule is a few lines near the top of `patch()`.
