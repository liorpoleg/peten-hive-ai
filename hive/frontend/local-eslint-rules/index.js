import requireSelectInUseRouterState from "./rules/require-select-in-useRouterState.js";
import noRedundantTypesInUseRef from "./rules/no-redundant-types-in-useRef.js";
import requireDialogTransition from "./rules/require-dialog-transition.js";

export default {
  rules: {
    "require-select-in-useRouterState": requireSelectInUseRouterState,
    "no-redundant-types-in-useRef": noRedundantTypesInUseRef,
    "require-dialog-transition": requireDialogTransition,
  },
};
