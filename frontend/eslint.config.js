import js from "@eslint/js";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import tseslint from "typescript-eslint";

export default tseslint.config(
  { ignores: ["dist"] },
  js.configs.recommended,
  tseslint.configs.recommended,
  reactHooks.configs.flat.recommended,
  reactRefresh.configs.vite,
  // Vite's preset reports as an error; keep the same options but as a warning.
  {
    rules: {
      "react-refresh/only-export-components": [
        "warn",
        { allowConstantExport: true, allowCompoundComponents: true },
      ],
    },
  },
);
