export default {
  meta: {
    type: "problem",
    docs: {
      description: "Require the `select` option in useRouterState calls",
    },
    fixable: null,
    schema: [], // no options
  },
  create(context) {
    return {
      CallExpression(node) {
        const callee = node.callee;

        // Only match useRouterState(...)
        if (callee.type !== "Identifier" || callee.name !== "useRouterState") {
          return;
        }

        const args = node.arguments;
        const firstArg = args[0];

        // Check if the first argument exists and is an object with a `select` property
        if (
          !firstArg ||
          firstArg.type !== "ObjectExpression" ||
          !firstArg.properties.some(
            (prop) =>
              prop.type === "Property" &&
              prop.key.type === "Identifier" &&
              prop.key.name === "select",
          )
        ) {
          context.report({
            node,
            message:
              "`useRouterState` must be called with a `select` option, e.g. `useRouterState({ select: state => state.location })`.",
          });
        }
      },
    };
  },
};
