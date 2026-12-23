// Parse isolated text buffers. Never load tsconfig, project plugins or project modules.
const ts = require(process.argv[2]);
const fs = require("node:fs");
const encode = value => Buffer.from(value, "utf8").toString("base64");
const input = fs.readFileSync(0, "ascii").trimEnd();
for (const [index, record] of input.split("\n").entries()) {
  const [extension, body] = record.split(":");
  const source = ts.createSourceFile("input" + extension, Buffer.from(body, "base64").toString("utf8"),
                                     ts.ScriptTarget.Latest, true);
  function emit(kind, node, name = "", owner = "") {
    const line = node ? source.getLineAndCharacterOfPosition(node.getStart(source)).line + 1 : 1;
    process.stdout.write([index, line, kind, encode(name), encode(owner)].join("\t") + "\n");
  }
  if (source.parseDiagnostics.length) {
    const error = source.parseDiagnostics[0];
    emit("error", {getStart: () => error.start || 0}, ts.flattenDiagnosticMessageText(error.messageText, " "));
  } else {
    const aliases = new Map();
    for (const node of source.statements) {
      if (ts.isImportDeclaration(node) && ts.isStringLiteral(node.moduleSpecifier)) {
        const from = node.moduleSpecifier.text;
        const bindings = node.importClause?.namedBindings;
        if (bindings && ts.isNamespaceImport(bindings)) aliases.set(bindings.name.text, from);
        if (bindings && ts.isNamedImports(bindings)) {
          for (const item of bindings.elements) {
            aliases.set(item.name.text, from + "." + (item.propertyName || item.name).text);
          }
        }
      }
      if (ts.isFunctionDeclaration(node) && node.name) emit("function", node, node.name.text);
      if (!ts.isClassDeclaration(node) || !node.name) continue;
      const owner = node.name.text;
      const abstract = item => item.modifiers?.some(m => m.kind === ts.SyntaxKind.AbstractKeyword);
      let port = abstract(node);
      emit("class", node, owner);
      for (const member of node.members) {
        if (!member.name || member.name.text === undefined) continue;
        if (!ts.isMethodDeclaration(member) && !(ts.isPropertyDeclaration(member) && member.initializer &&
              (ts.isArrowFunction(member.initializer) || ts.isFunctionExpression(member.initializer)))) continue;
        const hidden = ts.isPrivateIdentifier(member.name) || member.modifiers?.some(m =>
          m.kind === ts.SyntaxKind.PrivateKeyword || m.kind === ts.SyntaxKind.ProtectedKeyword);
        if (!hidden && !abstract(member)) port = false;
        emit(hidden ? "hidden" : "method", member, member.name.text, owner);
      }
      if (port) emit("port", node, owner);
    }
    function visit(node) {
      if ((ts.isImportDeclaration(node) || ts.isExportDeclaration(node)) && node.moduleSpecifier &&
            ts.isStringLiteralLike(node.moduleSpecifier)) emit("import", node, node.moduleSpecifier.text);
      if (ts.isImportEqualsDeclaration(node) && ts.isExternalModuleReference(node.moduleReference) &&
            ts.isStringLiteralLike(node.moduleReference.expression)) emit("import", node, node.moduleReference.expression.text);
      if (ts.isCallExpression(node) || ts.isNewExpression(node)) {
        const name = node.expression.getText(source).replace(/\s/g, "").replace(/\?\./g, ".");
        if ((name === "require" || name === "import") && node.arguments?.length &&
            ts.isStringLiteralLike(node.arguments[0])) emit("import", node, node.arguments[0].text);
        emit("call", node, name);
        const [first, ...rest] = name.split(".");
        if (aliases.has(first)) emit("call", node, [aliases.get(first), ...rest].join("."));
      }
      ts.forEachChild(node, visit);
    }
    visit(source);
  }
  emit("done");
}
