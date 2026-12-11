#!/bin/sh
# Rebuilds the patched i18n Ally plugin from the original plugin and a WebStorm install.
#   ./build.sh <original plugin dir> <WebStorm.app/Contents>
# Needs a JDK that can read the IDE's class files (JDK 25 for WebStorm 2026.3) and python3.
set -eu
ORIG=$1
IDE=$2
PY=${PYTHON:-python3}
cd "$(dirname "$0")"
JAR=$(ls "$ORIG"/lib/instrumented-*.jar)
ASM="$IDE/lib/intellij.libraries.asm.jar"
CP="$(ls "$IDE"/lib/*.jar | tr '\n' ':')$JAR"
C=org/i18nally/jetbrainsideplugin/sources/js/JsReplacementTemplate.class

rm -rf build
mkdir -p build/tools build/orig build/classes "build/override/$(dirname "$C")"

# 1. Rewrite JsReplacementTemplate so the template is parsed inside a read action.
javac -nowarn -cp "$ASM" -d build/tools tools/AsmPatch.java
(cd build/orig && unzip -q -o "$JAR" "$C")
java -cp "build/tools:$ASM" AsmPatch "build/orig/$C" "build/override/$C"

# 2. Compile the classes this patch adds.
javac -nowarn -proc:none -cp "build/override:$CP" -d build/classes \
  src/layout-shim/com/intellij/ui/layout/*.java \
  src/patch/org/i18nally/jetbrainsideplugin/patch/*.java

# 3. Patch the constant pools and plugin.xml, add the classes, drop the bundled Kotlin jars.
"$PY" -I tools/patch.py "$ORIG" build/plugin build/classes build/override

echo "Patched plugin: $(pwd)/build/plugin/lib"
