package com.intellij.ui.layout;
import javax.swing.JComponent;
public class InnerCell extends Cell {
  private final Cell cell;
  public InnerCell(Cell cell) { this.cell = cell; }
  public CellBuilder component(JComponent component) { return cell.add(component); }
  public CCFlags getGrow() { return CCFlags.grow; }
  public CCFlags getGrowX() { return CCFlags.growX; }
  @Override CellBuilder add(JComponent component) { return cell.add(component); }
}
