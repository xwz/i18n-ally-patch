package com.intellij.ui.layout;
import javax.swing.JComponent;
public abstract class Cell {
  abstract CellBuilder add(JComponent component);
  public static CellBuilder invoke$default(Cell cell, JComponent component, CCFlags[] flags, GrowPolicy growPolicy, String comment, int mask, Object marker) {
    return cell.add(component);
  }
}
