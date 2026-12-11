import java.io.*; import java.net.*; import java.nio.file.*; import java.util.*; import java.util.jar.*; import java.util.stream.*;
public class LinkAll {
  static class L extends URLClassLoader { L(URL[] u) { super(u, ClassLoader.getPlatformClassLoader()); } void link(Class<?> c) { resolveClass(c); } }
  public static void main(String[] a) throws Exception {
    List<URL> urls = new ArrayList<>(); String pluginJar = null;
    for (int i = 1; i < a.length; i++) try (Stream<Path> s = Files.walk(Paths.get(a[i]), FileVisitOption.FOLLOW_LINKS)) {
      for (Path p : s.filter(x -> x.toString().endsWith(".jar")).sorted().collect(Collectors.toList())) urls.add(p.toUri().toURL()); }
    try (Stream<Path> s = Files.walk(Paths.get(a[0]))) { for (Path p : s.filter(x -> x.toString().endsWith(".jar")).collect(Collectors.toList())) { urls.add(p.toUri().toURL()); if (p.toString().contains("instrumented")) pluginJar = p.toString(); } }
    L l = new L(urls.toArray(new URL[0]));
    int ok = 0; Map<String, List<String>> errs = new TreeMap<>();
    try (JarFile jf = new JarFile(pluginJar)) {
      for (JarEntry e : Collections.list(jf.entries())) {
        String n = e.getName(); if (!n.endsWith(".class") || n.startsWith("__MACOSX")) continue;
        String cn = n.substring(0, n.length() - 6).replace('/', '.');
        try { Class<?> c = Class.forName(cn, false, l); l.link(c); ok++;
          if (!java.lang.reflect.Modifier.isAbstract(c.getModifiers()) && !c.isInterface())
            for (java.lang.reflect.Method m : c.getMethods()) if (java.lang.reflect.Modifier.isAbstract(m.getModifiers())) System.out.println("UNIMPLEMENTED " + cn + " <- " + m.getDeclaringClass().getName() + "." + m.getName()); }
        catch (Throwable t) { String m = t.getClass().getSimpleName() + ": " + String.valueOf(t.getMessage()).split("\n")[0]; errs.computeIfAbsent(m, k -> new ArrayList<>()).add(cn.substring(cn.lastIndexOf('.') + 1)); }
      }
    }
    System.out.println("linked and verified OK: " + ok);
    for (Map.Entry<String, List<String>> e : errs.entrySet()) System.out.println(e.getValue().size() + "x " + e.getKey() + "  e.g. " + e.getValue().subList(0, Math.min(3, e.getValue().size())));
  }
}
