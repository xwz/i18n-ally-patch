package com.intellij.ui.layout;
import javax.swing.JLabel;
import kotlin.jvm.functions.Function1;
public interface RowBuilder {
  Row createRow(JLabel label);
  static Row row$default(RowBuilder builder, JLabel label, boolean separated, Function1 init, int mask, Object marker) {
    Row row = builder.createRow(label);
    if (init != null) init.invoke(row);
    return row;
  }
}
