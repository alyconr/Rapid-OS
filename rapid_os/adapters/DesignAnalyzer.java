import com.sun.source.tree.*;
import com.sun.source.util.*;
import java.io.*;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.util.*;
import javax.tools.*;

// Only parse in-memory compilation units. No resolution, annotation processing, or execution.
public class DesignAnalyzer {
    private static String encode(String text) {
        return Base64.getEncoder().encodeToString(text.getBytes(StandardCharsets.UTF_8));
    }

    private static void emit(int index, long line, String kind, String name, String owner) {
        System.out.println(index + "\t" + Math.max(1, line) + "\t" + kind + "\t" + encode(name) + "\t" + encode(owner));
    }

    private static void parse(JavaCompiler compiler, StandardJavaFileManager manager, int index, String code)
            throws IOException {
        var input = new SimpleJavaFileObject(URI.create("string:///Input.java"), JavaFileObject.Kind.SOURCE) {
            @Override public CharSequence getCharContent(boolean ignored) { return code; }
        };
        var diagnostics = new DiagnosticCollector<JavaFileObject>();
        JavacTask task = (JavacTask) compiler.getTask(null, manager, diagnostics, List.of("-proc:none"), null, List.of(input));
        var unit = task.parse().iterator().next();
        for (var issue : diagnostics.getDiagnostics()) {
            if (issue.getKind() == Diagnostic.Kind.ERROR) {
                emit(index, issue.getLineNumber(), "error", issue.getMessage(Locale.ROOT), "");
                return;
            }
        }
        var positions = Trees.instance(task).getSourcePositions();
        new TreeScanner<Void, Void>() {
            long line(Tree t) { return unit.getLineMap().getLineNumber(positions.getStartPosition(unit, t)); }
            @Override public Void visitCompilationUnit(CompilationUnitTree t, Void unused) {
                for (var item : t.getImports()) emit(index, line(item), "import", item.getQualifiedIdentifier().toString(), "");
                for (var type : t.getTypeDecls()) {
                    if (!(type instanceof ClassTree cls)) continue;
                    String owner = cls.getSimpleName().toString();
                    boolean contract = cls.getKind() == Tree.Kind.INTERFACE;
                    boolean port = contract || cls.getKind() == Tree.Kind.CLASS
                        && cls.getModifiers().getFlags().contains(javax.lang.model.element.Modifier.ABSTRACT);
                    emit(index, line(cls), "class", owner, "");
                    for (var member : cls.getMembers()) {
                        if (!(member instanceof MethodTree m) || m.getReturnType() == null) continue;
                        var flags = m.getModifiers().getFlags();
                        boolean visible = flags.contains(javax.lang.model.element.Modifier.PUBLIC) || contract;
                        if (visible && !contract && !flags.contains(javax.lang.model.element.Modifier.ABSTRACT)) port = false;
                        emit(index, line(m), visible ? "method" : "hidden", m.getName().toString(), owner);
                    }
                    if (port) emit(index, line(cls), "port", owner, "");
                }
                return super.visitCompilationUnit(t, unused);
            }
            @Override public Void visitMethodInvocation(MethodInvocationTree t, Void unused) {
                emit(index, line(t), "call", t.getMethodSelect().toString(), "");
                return super.visitMethodInvocation(t, unused);
            }
            @Override public Void visitNewClass(NewClassTree t, Void unused) {
                emit(index, line(t), "call", t.getIdentifier().toString(), "");
                return super.visitNewClass(t, unused);
            }
        }.scan(unit, null);
    }

    public static void main(String[] args) throws IOException {
        var compiler = ToolProvider.getSystemJavaCompiler();
        try (var manager = compiler.getStandardFileManager(null, Locale.ROOT, StandardCharsets.UTF_8);
             var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.US_ASCII))) {
            int index = 0;
            for (String row; (row = in.readLine()) != null; index++) {
                byte[] content = Base64.getDecoder().decode(row.substring(row.indexOf(':') + 1));
                parse(compiler, manager, index, new String(content, StandardCharsets.UTF_8));
                emit(index, 1, "done", "", "");
            }
        }
    }
}
