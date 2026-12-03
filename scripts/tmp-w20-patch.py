# W20 patch project page: error spesifik (errKey + errorKind) + Retry
import re
p = "src/app/workspace/[id]/project/[pid]/page.tsx"
s = open(p).read()
s = s.replace(
    "  const [error, setError] = useState(false);",
    '  const [error, setError] = useState<string | null>(null);',
)
s = s.replace(
    "      if (!handleAuthErr(e)) setError(true);",
    '      if (!handleAuthErr(e)) setError(errKey(errorKind(e)));',
)
s = s.replace(
    "        if (!handleAuthErr(e)) setError(true);",
    '        if (!handleAuthErr(e)) setError(errKey(errorKind(e)));',
)
s = s.replace(
    "const ACCEPTED_EXTS",
    '''function errKey(kind: "not_found" | "forbidden" | "server" | "offline"): string {
  switch (kind) {
    case "not_found": return "workspace.errNotFound";
    case "forbidden": return "workspace.errForbidden";
    case "offline": return "workspace.errOffline";
    default: return "workspace.errServer";
  }
}

const ACCEPTED_EXTS''',
)
s = s.replace(
    '{error && <ErrorBlock message={t("workspace.errLoad")} />}',
    '{error && <ErrorBlock message={t(error)} onRetry={() => void load()} retryLabel={t("v2.retry")} />}',
)
open(p, "w").write(s)
print("ok")
