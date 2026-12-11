package com.intellij.ui.layout;
import java.awt.Container;
import java.awt.GridBagConstraints;
import java.awt.GridBagLayout;
import java.awt.Insets;
import java.util.ArrayList;
import java.util.List;
import javax.swing.JLabel;
public class LayoutBuilder implements RowBuilder {
  private final List<Row> rows = new ArrayList<Row>();
  private final LayoutBuilderImpl builder = new LayoutBuilderImpl() {
    @Override public void build(Container container, LCFlags[] flags) {
      container.setLayout(new GridBagLayout());
      for (int i = 0; i < rows.size(); i++) {
        GridBagConstraints c = new GridBagConstraints();
        c.gridx = 0; c.gridy = i; c.weightx = 1.0; c.fill = GridBagConstraints.HORIZONTAL; c.anchor = GridBagConstraints.NORTHWEST;
        c.insets = new Insets(0, 0, i < rows.size() - 1 ? 4 : 0, 0);
        container.add(rows.get(i).panel, c);
      }
    }
  };
  public LayoutBuilderImpl getBuilder() { return builder; }
  @Override public Row createRow(JLabel label) {
    Row row = new Row();
    if (label != null) row.add(label);
    rows.add(row);
    return row;
  }
}
