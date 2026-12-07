// RUN_ID=s1b2-20261207-owl
// Config flat sementara HANYA untuk lint scoped file S1b (repo masih
// .eslintrc.json; next CLI Next 16 tanpa subcommand lint). Pakai preset
// flat native eslint-config-next (Next 16 sudah flat-first).
import coreWebVitals from "eslint-config-next/core-web-vitals";

export default [
  { ignores: [".next/**", ".next-s1b/**", "node_modules/**", "**/*.bak", "**/*.s1*-bak", "backend/**", "scripts/**", "shots/**", "public/**", "evidence/**"] },
  ...coreWebVitals,
];
