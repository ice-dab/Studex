import { spawn } from "node:child_process";

const child = spawn("./node_modules/.bin/next", ["dev", "-p", "3101"], {
  env: { ...process.env, NEXT_PUBLIC_API_BASE_URL: "http://localhost:8022" },
  stdio: "inherit",
});
process.on("SIGTERM", () => child.kill("SIGTERM"));
process.on("SIGINT", () => child.kill("SIGINT"));
child.on("exit", (code) => process.exit(code ?? 0));
