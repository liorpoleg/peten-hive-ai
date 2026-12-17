export default {
  meta: {
    type: "problem",
    docs: {
      description:
        "Ensure all <Dialog> components, that aren't using ClosableDialog, use slots={{ transition: FramerFade }}",
    },
    fixable: null,
    schema: [],
    messages: {
      missingSlots:
        "If not using <ClosableDialog>, <Dialog> must include slots={{ transition: FramerFade }}",
      invalidTransition:
        "<Dialog> slots.transition must be FramerFade, or use ClosableDialog instead",
    },
  },
  create(context) {
    return {
      JSXOpeningElement(node) {
        if (node.name.type !== "JSXIdentifier" || node.name.name !== "Dialog") {
          return;
        }

        const slotsAttr = node.attributes.find(
          (attr) => attr.type === "JSXAttribute" && attr.name.name === "slots",
        );

        if (!slotsAttr || !slotsAttr.value) {
          context.report({
            node,
            messageId: "missingSlots",
          });
          return;
        }

        if (slotsAttr.value.type !== "JSXExpressionContainer") {
          context.report({
            node,
            messageId: "missingSlots",
          });
          return;
        }

        const expr = slotsAttr.value.expression;

        if (expr.type !== "ObjectExpression") {
          context.report({
            node,
            messageId: "missingSlots",
          });
          return;
        }

        const transitionProp = expr.properties.find(
          (prop) =>
            prop.type === "Property" &&
            prop.key.type === "Identifier" &&
            prop.key.name === "transition",
        );

        if (!transitionProp) {
          context.report({
            node,
            messageId: "missingSlots",
          });
          return;
        }

        if (
          transitionProp.value.type !== "Identifier" ||
          transitionProp.value.name !== "FramerFade"
        ) {
          context.report({
            node: transitionProp.value,
            messageId: "invalidTransition",
          });
        }
      },
    };
  },
};
