// RUN_ID=s1-20261206-owl
// Wave 3: label mode dipakai bubble clarify/user chip (tanpa dropdown).
import { C, type Pair } from "./copy";

export const MODE_LABEL: Record<"chat" | "literature" | "assistant" | "advisor", Pair> = {
  chat: C.modeChat, literature: C.modeLit, assistant: C.modeAsst, advisor: C.modeAdv,
};
