export default {
  meta: {
    type: "problem",
    docs: {
      description: `Don't use redundant unions of T with null/undefined in typing of useRef with default values of null/undefined.
      For example - \`useRef<T | null>(null)\` shuold become \`useRef<T>(null)\``,
    },
    fixable: "code",
    schema: [], // no options
  },
  create(context) {
    const source = context.getSourceCode();
    return {
      "CallExpression[typeArguments]"(node) {
        const callee = node.callee;

        // Only match useRef(...)
        if (callee.type !== "Identifier" || callee.name !== "useRef") return;

        const typeParams = node.typeArguments?.params;
        const firstParam = typeParams?.[0];
        // Only match useRef<T | ...>
        if (!firstParam || firstParam.type !== "TSUnionType") return;

        // Only match useRef<T | ...>(...) and not useRef<T | ...>()
        const arg = node.arguments[0];
        if (!arg) return;

        const argKind =
          arg.type === "Literal" && arg.value === null
            ? "null"
            : arg.type === "Identifier" && arg.name === "undefined"
              ? "undefined"
              : null;
        // Only match useRef<T | ...>(null) or useRef<T | ...>(undefined)
        if (!argKind) return;

        const matchingTypeKeyword =
          argKind === "null" ? "TSNullKeyword" : "TSUndefinedKeyword";

        // Ensure the generic is a union containing the relevant type keyword
        if (firstParam.types.some((t) => t.type === matchingTypeKeyword)) {
          context.report({
            node: firstParam,
            message: `'Redundant \`| ${argKind}\` in useRef generic; this is inferred.`,
            fix(fixer) {
              const text = source.getText(firstParam);
              const cleaned = text
                .replace(new RegExp(`\\|\\s*${argKind}\\b`), "")
                .trim();
              return fixer.replaceText(firstParam, cleaned);
            },
          });
        }
      },
    };
  },
};
