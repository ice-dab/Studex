// RUN_ID=s2uifix-general-20261207-owl — static assert: scope==='workspace' memanggil askWorkspace, bukan askProject.
import { readFileSync } from "node:fs";

const src = readFileSync(new URL("../src/components/project/ChatPane.tsx", import.meta.url), "utf8");

const asserts = [
  [src.includes("askWorkspace, deleteProject"), "import askWorkspace ada di ChatPane.tsx"],
  [src.includes('const r = scope === "workspace"'), "branch scope === 'workspace' di ask()"],
  [/askWorkspace\(wid, question, sessionId \?\? undefined\)/.test(src), "askWorkspace(wid, question, sessionId) dipanggil"],
  [/askProject\(wid, pid, question, sessionId \?\? undefined\)/.test(src), "jalur project tetap askProject(wid, pid, ...)"],
  [!/^ *\s*const r = await askProject\(wid, pid, question, sessionId \?\? undefined\);$/m.test(src), "panggilan unconditional askProject lama sudah hilang"],
];
let fail = 0;
for (const [ok, msg] of asserts) {
  console.log(`${ok ? "PASS" : "FAIL"} ${msg}`);
  if (!ok) fail++;
}
// Trace grep: workspace.ts askWorkspace -> POST /api/workspaces/{wid}/ask
const ws = readFileSync(new URL("../src/lib/workspace.ts", import.meta.url), "utf8");
const okWs = /askWorkspace\(wid: string, question: string, sessionId\?: string\)[\s\S]*?\/api\/workspaces\/\$\{wid\}\/ask[\s\S]*?method: "POST"/.test(ws);
console.log(`${okWs ? "PASS" : "FAIL"} workspace.ts askWorkspace -> POST /api/workspaces/{wid}/ask`);
if (!okWs) fail++;
// AppChrome pid='general' hanya untuk scope workspace
const chrome = readFileSync(new URL("../src/components/v2/AppChrome.tsx", import.meta.url), "utf8");
const okChrome = chrome.includes('pid={proj ? proj.pid : "general"}');
console.log(`${okChrome ? "PASS" : "FAIL"} AppChrome mengirim pid='general' (konteks bug)`);
if (!okChrome) fail++;
if (fail > 0) { console.error(`${fail} assert gagal`); process.exit(1); }
console.log("SEMUA PASS");
