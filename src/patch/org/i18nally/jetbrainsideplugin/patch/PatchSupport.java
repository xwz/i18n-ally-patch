package org.i18nally.jetbrainsideplugin.patch;

import com.intellij.openapi.application.ReadAction;
import org.i18nally.jetbrainsideplugin.sources.ReplacementTemplate;
import org.i18nally.jetbrainsideplugin.sources.js.JsReplacementTemplate;

/** Local compatibility patch, not part of the original plugin. */
public final class PatchSupport {
  private PatchSupport() {}

  /** The template is parsed from Swing listeners on the UI thread, which no longer has implicit read access. */
  public static ReplacementTemplate.Positions jsPositionsInReadAction(JsReplacementTemplate template) {
    return ReadAction.compute(() -> template.makePositions$unlocked());
  }
}
