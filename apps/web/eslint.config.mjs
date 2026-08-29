import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

/** @type {import("eslint").Linter.Config[]} */
const eslintConfig = [
  ...nextVitals,
  ...nextTs,
  { ignores: [".next/**", "node_modules/**", "out/**", "next-env.d.ts"] },
  {
    rules: {
      // React 19 compiler rule flags localStorage hydration and fetch-on-mount,
      // which this app uses throughout. Keep exhaustive-deps; skip the new gate.
      "react-hooks/set-state-in-effect": "off",
    },
  },
];

export default eslintConfig;
