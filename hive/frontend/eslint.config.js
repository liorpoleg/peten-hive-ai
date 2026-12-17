import eslint from "@eslint/js";
import tseslint from "typescript-eslint";
import eslintConfigPrettier from "eslint-config-prettier";
import reactRefresh from "eslint-plugin-react-refresh";
import stylistic from "@stylistic/eslint-plugin";
import unusedImports from "eslint-plugin-unused-imports";
import importPlugin from "eslint-plugin-import";
import reactPlugin from "eslint-plugin-react";
import reactHooksPlugin from "eslint-plugin-react-hooks";
import { fixupPluginRules } from "@eslint/compat";
import localEslintRules from "./local-eslint-rules/index.js";

export default tseslint.config(
  eslint.configs.recommended,
  eslintConfigPrettier,
  ...tseslint.configs.strictTypeChecked,
  ...tseslint.configs.stylisticTypeChecked,
  reactPlugin.configs.flat.all,
  reactPlugin.configs.flat["jsx-runtime"],
  importPlugin.flatConfigs.recommended,
  {
    ignores: [
      "**/dist",
      "**/public",
      ".yarn/*",
      "**/.pnp*",
      ".vite_cache/*",
      ".tanstack/*",
      "*.js",
      "local-eslint-rules/**/*.js",
    ],
  },
  {
    linterOptions: {
      reportUnusedDisableDirectives: true,
    },
    languageOptions: {
      ecmaVersion: "latest",
      sourceType: "module",

      parserOptions: {
        project: ["./tsconfig.json", "./tsconfig.node.json"],
        tsconfigRootDir: import.meta.dirname,
        projectService: true,
      },
    },

    plugins: {
      "react-refresh": reactRefresh,
      "@stylistic": stylistic,
      react: reactPlugin,
      "react-hooks": fixupPluginRules(reactHooksPlugin),
      "local-eslint-rules": localEslintRules,
      "unused-imports": unusedImports,
    },

    settings: {
      react: { version: "detect" },
      "import/resolver": {
        typescript: true,
        node: true,
      },
    },

    rules: {
      ...reactHooksPlugin.configs.recommended.rules,
      "local-eslint-rules/require-select-in-useRouterState": "error",
      "local-eslint-rules/no-redundant-types-in-useRef": "error",
      "local-eslint-rules/require-dialog-transition": "error",

      "no-console": [
        "error",
        {
          allow: ["warn", "error"],
        },
      ],

      "no-alert": "error",

      "arrow-body-style": ["error", "as-needed"],

      "@typescript-eslint/prefer-nullish-coalescing": [
        "error",
        {
          ignoreConditionalTests: true,
        },
      ],

      "@stylistic/quotes": [
        "error",
        "double",
        {
          avoidEscape: true,
        },
      ],

      "@typescript-eslint/no-floating-promises": "off",
      "@typescript-eslint/no-misused-promises": "off",
      "@typescript-eslint/only-throw-error": [
        "error",
        {
          allow: [
            { from: "package", package: "@tanstack/router-core", name: "Redirect" },
          ],
        },
      ],

      "@typescript-eslint/restrict-template-expressions": [
        "error",
        {
          allowNumber: true,
          allowAny: false,
          allowBoolean: false,
          allowNever: false,
          allowNullish: false,
          allowRegExp: false,
        },
      ],

      "react-refresh/only-export-components": [
        "warn",
        {
          allowConstantExport: true,
        },
      ],

      "import/no-named-as-default": "off",
      "import/no-unresolved": "error",
      "import/no-default-export": "error",

      "no-restricted-imports": [
        "error",
        {
          patterns: [
            {
              group: ["../*"],
              message: "Please import from absolute paths only, e.g. /components/",
            },
          ],

          paths: [
            {
              name: "@mui/material",
              message:
                "Please import directly from @mui/material/{ThingYouWanted}. MUI is really fat, and Vite does not tree shake properly.",
            },
          ],
        },
      ],

      "import/order": [
        "error",
        {
          alphabetize: {
            order: "asc",
            caseInsensitive: true,
          },

          "newlines-between": "always",

          pathGroups: [
            {
              pattern: "src/**",
              group: "internal",
              position: "after",
            },
          ],

          groups: [
            "builtin",
            "external",
            "internal",
            "unknown",
            "parent",
            "sibling",
            "index",
            "object",
            "type",
          ],
        },
      ],
      "@typescript-eslint/no-unnecessary-type-parameters": "off",
      // turn off in favor of unused-imports/no-unused-vars
      "@typescript-eslint/no-unused-vars": "off",
      "@typescript-eslint/no-explicit-any": "off",
      "@typescript-eslint/ban-types": "off",
      "@typescript-eslint/switch-exhaustiveness-check": [
        "error",
        {
          considerDefaultExhaustiveForUnions: true,
        },
      ],

      "object-shorthand": ["error", "always"],
      "react/forbid-component-props": "off", // we use style and className so we don't want this
      "react/function-component-definition": "off", // we prefer arrow functions
      "react/jsx-boolean-value": ["error", "never"],
      "react/jsx-closing-tag-location": "off", // will leave this to prettier to fix
      "react/jsx-curly-brace-presence": [
        "error",
        { props: "never", children: "ignore" },
      ],
      "react/jsx-filename-extension": ["error", { extensions: [".tsx"] }], // default is jsx which we don't use
      "react/jsx-indent": "off", // will leave this to prettier to fix
      "react/jsx-indent-props": "off", // will leave this to prettier to fix
      "react/jsx-max-depth": "off", // we sometimes need to nest compnents
      "react/jsx-max-props-per-line": "off", // will leave this to prettier to fix
      "react/jsx-newline": "off", // this leads to many empty newlines
      "react/jsx-curly-newline": "off", // will leave this to prettier to fix
      "react/jsx-no-bind": ["error", { allowArrowFunctions: true }], // we allow arrow functions
      "react/jsx-no-literals": "off", // we're okay with literals
      "react/jsx-no-leaked-render": "off", // we don't want ternary, and only "coerce" leads to issues
      "react/jsx-one-expression-per-line": "off", // will leave this to prettier to fix
      "react/jsx-props-no-spreading": "off", // there are legitimate cases for spreading props
      "react/jsx-sort-props": "off", // we didn't want to use it
      "react/no-multi-comp": "off", // we sometimes like to define helper components in the same file
      "react/no-unstable-nested-components": [
        "error",
        { propNamePattern: "*ender*" }, // we have "render*"" and "*Render" methods
      ],
      "react/prefer-read-only-props": "off", // we didn't want to use it
      "react/require-default-props": "off", // it's okay to have implicit undefined default
      "unused-imports/no-unused-imports": "error",
      "unused-imports/no-unused-vars": [
        "error",
        { args: "all", argsIgnorePattern: "^_$" },
      ],
    },
  },
);
