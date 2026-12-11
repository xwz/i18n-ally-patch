package com.intellij.ui.layout;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import javax.swing.JComponent;
import javax.swing.JPanel;
import kotlin.Unit;
import kotlin.jvm.functions.Function1;
public class Row extends Cell {
  final JPanel panel = new JPanel(new GridBagLayout());
  Row() { panel.setOpaque(false); }
  public void setCellMode(boolean value, boolean isVerticalFlow, boolean fullWidth) {}
  @Override CellBuilder add(final JComponent component) {
    GridBagConstraints c = new GridBagConstraints();
    c.gridy = 0; c.weightx = 1.0; c.fill = GridBagConstraints.HORIZONTAL; c.anchor = GridBagConstraints.WEST;
    panel.add(component, c);
    return new CellBuilder() {
      @Override public CellBuilder constraints(CCFlags[] flags) { return this; }
      @Override public CellBuilder visibleIf(ComponentPredicate predicate) {
        component.setVisible(Boolean.TRUE.equals(predicate.invoke()));
        predicate.addListener(new Function1<Boolean, Unit>() {
          @Override public Unit invoke(Boolean visible) {
            component.setVisible(Boolean.TRUE.equals(visible));
            panel.revalidate(); panel.repaint();
            return Unit.INSTANCE;
          }
        });
        return this;
      }
    };
  }
}
