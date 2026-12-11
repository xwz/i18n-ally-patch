#!/bin/sh
# Rebuilds the patched i18n Ally plugin from the original plugin and a WebStorm install.
#   ./build.sh [original plugin dir or jar] [WebStorm.app/Contents]
# Defaults: original/instrumented-jetbrains-ide-plugin-1.4.2.1.jar.orig and /Applications/WebStorm.app/Contents.
# Needs a JDK that can read the IDE's class files (JDK 25 for WebStorm 2026.3) and python3.
set -eu
ORIG=${1:-"$(cd "$(dirname "$0")" && pwd)/original/instrumented-jetbrains-ide-plugin-1.4.2.1.jar.orig"}
IDE=${2:-/Applications/WebStorm.app/Contents}
PY=${PYTHON:-python3}
# WebStorm 2026.3 classes are class-file version 69: javac must be JDK 25 or newer. Use $JAVA_HOME if it is
# new enough, otherwise ask macOS for one.
jdk_ok() { [ -x "$1/bin/javac" ] && "$1/bin/javac" -version 2>&1 | grep -Eq 'javac (2[5-9]|[3-9][0-9])'; }
if ! jdk_ok "${JAVA_HOME:-/nonexistent}"; then
  JAVA_HOME=$(/usr/libexec/java_home -v 25+ 2>/dev/null) || JAVA_HOME=
  jdk_ok "$JAVA_HOME" || { echo "need JDK 25 or newer (set JAVA_HOME)" >&2; exit 1; }
fi
JAVAC="$JAVA_HOME/bin/javac"; JAVA="$JAVA_HOME/bin/java"
usage() { echo "$1" >&2; echo "usage: $0 [original plugin dir or jar] [WebStorm.app/Contents]" >&2; exit 1; }
[ -e "$ORIG" ] || usage "original plugin not found: $ORIG"
[ -d "$IDE/lib" ] || usage "no lib/ folder in IDE dir: $IDE"
case $ORIG in /*) ;; *) ORIG="$(pwd)/$ORIG" ;; esac
case $IDE in /*) ;; *) IDE="$(pwd)/$IDE" ;; esac
cd "$(dirname "$0")"
if [ -f "$ORIG" ]; then
  # A bare plugin jar: lay out a plugin folder around it, with the annotations jar the plugin ships.
  rm -rf build/orig-plugin && mkdir -p build/orig-plugin/lib
  cp "$ORIG" "build/orig-plugin/lib/$(basename "$ORIG" .orig)"
  cp original/annotations-13.0.jar build/orig-plugin/lib/
  ORIG="$(pwd)/build/orig-plugin"
fi
JAR=$(ls "$ORIG"/lib/instrumented-*.jar)
ASM="$IDE/lib/intellij.libraries.asm.jar"
CP="$(ls "$IDE"/lib/*.jar | tr '\n' ':')$JAR"
C=org/i18nally/jetbrainsideplugin/sources/js/JsReplacementTemplate.class

rm -rf build/tools build/orig build/classes build/override build/plugin
mkdir -p build/tools build/orig build/classes "build/override/$(dirname "$C")"

# 1. Rewrite JsReplacementTemplate so the template is parsed inside a read action.
"$JAVAC" -nowarn -cp "$ASM" -d build/tools tools/AsmPatch.java
(cd build/orig && unzip -q -o "$JAR" "$C")
"$JAVA" -cp "build/tools:$ASM" AsmPatch "build/orig/$C" "build/override/$C"

# 2. Compile the classes this patch adds.
"$JAVAC" -nowarn -proc:none -cp "build/override:$CP" -d build/classes \
  src/layout-shim/com/intellij/ui/layout/*.java \
  src/patch/org/i18nally/jetbrainsideplugin/patch/*.java

# 3. Patch the constant pools and plugin.xml, add the classes, drop the bundled Kotlin jars.
"$PY" -I tools/patch.py "$ORIG" build/plugin build/classes build/override

echo "Patched plugin: $(pwd)/build/plugin/lib"

# 4. Package it as a plugin zip (for Settings > Plugins > Install Plugin from Disk) in dist/.
VERSION=$(unzip -p build/plugin/lib/instrumented-*.jar META-INF/plugin.xml | sed -n 's|.*<version>\(.*\)</version>.*|\1|p' | head -1)
rm -rf build/pkg dist/*.zip && mkdir -p build/pkg dist
cp -R build/plugin build/pkg/jetbrains-ide-plugin
(cd build/pkg && zip -qrX "../../dist/i18n-ally-$VERSION.zip" jetbrains-ide-plugin -x '*.DS_Store')
echo "Plugin zip: $(pwd)/dist/i18n-ally-$VERSION.zip"

# 5. Optionally install into WebStorm (override the target with PLUGIN_DIR=...).
DEST=${PLUGIN_DIR:-"$HOME/Library/Application Support/JetBrains/WebStorm2026.3/plugins/jetbrains-ide-plugin/lib"}
[ -t 0 ] || exit 0
printf 'Copy the new build to %s? WebStorm must be quit first. [y/N] ' "$DEST"
read -r answer
case $answer in
  [yY]*)
    mkdir -p "$DEST"
    rm -f "$DEST"/kotlin-stdlib*.jar
    cp build/plugin/lib/*.jar "$DEST/"
    echo "Installed. $DEST now holds:"
    ls "$DEST"
    ;;
  *) echo "Not installed." ;;
esac
