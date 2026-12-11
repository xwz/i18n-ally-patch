package com.intellij.ui.layout;
public interface CellBuilder {
  CellBuilder constraints(CCFlags[] flags);
  CellBuilder visibleIf(ComponentPredicate predicate);
}
