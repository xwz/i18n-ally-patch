import org.jetbrains.org.objectweb.asm.*;
import java.nio.file.*;
/** Renames JsReplacementTemplate.makePositions to makePositions$unlocked and adds a makePositions that runs it in a read action. */
public class AsmPatch {
  static final String OWNER = "org/i18nally/jetbrainsideplugin/sources/js/JsReplacementTemplate";
  static final String DESC = "()Lorg/i18nally/jetbrainsideplugin/sources/ReplacementTemplate$Positions;";
  public static void main(String[] a) throws Exception {
    byte[] in = Files.readAllBytes(Paths.get(a[0]));
    ClassReader cr = new ClassReader(in);
    ClassWriter cw = new ClassWriter(0);
    final int[] renamed = {0};
    cr.accept(new ClassVisitor(Opcodes.ASM9, cw) {
      @Override public MethodVisitor visitMethod(int access, String name, String desc, String sig, String[] ex) {
        if (name.equals("makePositions") && desc.equals(DESC)) {
          renamed[0]++;
          return super.visitMethod((access & ~(Opcodes.ACC_PROTECTED | Opcodes.ACC_PRIVATE)) | Opcodes.ACC_PUBLIC | Opcodes.ACC_FINAL, "makePositions$unlocked", desc, sig, ex);
        }
        return super.visitMethod(access, name, desc, sig, ex);
      }
      @Override public void visitEnd() {
        MethodVisitor mv = super.visitMethod(Opcodes.ACC_PROTECTED, "makePositions", DESC, null, null);
        mv.visitCode();
        mv.visitVarInsn(Opcodes.ALOAD, 0);
        mv.visitMethodInsn(Opcodes.INVOKESTATIC, "org/i18nally/jetbrainsideplugin/patch/PatchSupport", "jsPositionsInReadAction", "(L" + OWNER + ";)" + DESC.substring(2), false);
        mv.visitInsn(Opcodes.ARETURN);
        mv.visitMaxs(1, 1);
        mv.visitEnd();
        super.visitEnd();
      }
    }, 0);
    if (renamed[0] != 1) throw new IllegalStateException("expected exactly one makePositions, found " + renamed[0]);
    Files.write(Paths.get(a[1]), cw.toByteArray());
    System.out.println("AsmPatch: wrapped JsReplacementTemplate.makePositions");
  }
}
