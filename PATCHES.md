# What the patch changes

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
| "Show translations" (key folding) works in `.tsx` but not `.ts` | `jsx.xml` registers a folding builder for `TypeScript` that rejects plain TS, so `LanguageFolding` never falls back to the JavaScript builders and the plain JS one is never asked (bug in the original plugin) | plain JS folding builder also registered for `TypeScript` in `sources/plainjs.xml` |

All of it is applied by `build.sh`: `tools/AsmPatch.java` rewrites one method, `tools/patch.py` does the
constant-pool edits (each rule is a few lines near the top of `patch()`), the XML changes, and adds the
compiled classes from `src/`.

`src/patch/.../LoadConfigOnStartupActivity` logs one line per start beginning with `i18n Ally patch:` and
loads `.idea/i18nally.json` if the plugin has not done so yet. With the Kotlin jars removed the plugin loads
it itself, so this is now only a diagnostic. It exists because the plugin catches `Throwable` around its
config load and shows a notification, which leaves the log empty.

## Known and left alone

- The plugin's error-report submitter references the removed `com.intellij.diagnostic.IdeaReportingEvent`;
  it fails only if someone submits a plugin error report.
- The Plugin Verifier reports a missing bundle key `xml.parsing.tag.start.is.not.closed`
  (`messages.XmlPsiBundle`) in the HTML/JSX hardcoded-string inspection. Not seen failing.
- A startup warning asks to migrate `AllyNotDumbPostStartupActivity` to `ProjectActivity`; it still runs.
- The plugin uses 71 APIs marked for removal, so later WebStorm releases will break it again.
- PHP, Twig, Blade, Vue and `.po` support were not checked (those plugins are not in WebStorm).
- Other read-access assertions may exist on paths nobody exercised.

## When the next WebStorm breaks it

1. Static check with the JetBrains Plugin Verifier (`verifier-cli`):
   `java -jar verifier-all.jar check-plugin <plugin dir> <IDE dir> -verification-reports-dir reports -offline`.
   The IDE dir needs `lib/`, `plugins/` and a one-line `build.txt` (e.g. `WS-263.8311.213`). The plugin's
   `plugin.xml` has no `<idea-version>` tag, which the verifier requires; `tools/forpv.py` makes a copy with
   one added, for the verifier only.
2. `tools/scan.py <dir with platform-lib and js> <plugin dir>` lists field and method references that no
   longer resolve, with the current candidates.
3. `tools/LinkAll.java` links every class of the plugin with `-Xverify:all` against the IDE jars and reports
   platform interface methods the plugin does not implement.
4. Static checks do not find behavioural changes (threading rules, class loading, extension lookup). For
   those, read `~/Library/Logs/JetBrains/WebStorm<version>/idea.log`. "Soft" threading assertions are
   logged as SEVERE with a stack trace but do not throw. From a sandbox that cannot read `~/Library`, a hard
   link `ln <log> ./idea.log` works where a symlink does not; redo it after the log rotates.
5. Vineflower decompiles both the plugin and the platform well enough to follow a stack trace.
