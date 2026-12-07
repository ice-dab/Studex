// RUN_ID=s2ui2-20261207-owl
// Jalankan: node --experimental-strip-types --test src/components/project/copyErr.test.mjs
// S2-UI 7a: mapping 400 no-readable-input -> errNoInput (failMsg ChatPane/AskPanel).
// Pure logic replica: failMsg order-of-checks disalin verbatim dari ChatPane.tsx
// (komponen React tidak bisa diimpor di node:test tanpa transpile penuh).
import test from "node:test";
import assert from "node:assert/strict";
import { ApiError } from "../../lib/api.ts";
import { C, tr } from "./copy.ts";

const NO_INPUT = "no readable input for this project";

// Replica failMsg ChatPane (src/components/project/ChatPane.tsx failMsg).
function failMsg(e, lang) {
  if (e instanceof ApiError && (e.status === 403 || e.status === 404)) return tr(lang, C.errDoc);
  if (e instanceof ApiError && e.status === 400 && e.detailMessage() === NO_INPUT) return tr(lang, C.errNoInput);
  if (e instanceof ApiError && e.status === 400) return tr(lang, C.errInput);
  return tr(lang, C.errServer);
}

test("ApiError.detailMessage: detail objek dengan message", () => {
  const e = new ApiError(400, "API error 400", { message: NO_INPUT, reason: "This project has no documents..." });
  assert.equal(e.detailMessage(), NO_INPUT);
});

test("ApiError.detailMessage: tanpa detail -> null (backward compatible)", () => {
  assert.equal(new ApiError(400, "API error 400").detailMessage(), null);
  assert.equal(new ApiError(400, "API error 400", "string detail").detailMessage(), null);
});

test("failMsg: 400 no-readable-input -> errNoInput en+id", () => {
  const e = new ApiError(400, "API error 400", { message: NO_INPUT });
  assert.equal(failMsg(e, "en"), C.errNoInput[0]);
  assert.equal(failMsg(e, "ms"), C.errNoInput[1]);
});

test("failMsg: 400 lain tetap errInput, 403/404 tetap errDoc, 500 errServer", () => {
  assert.equal(failMsg(new ApiError(400, "API error 400", { message: "other" }), "en"), C.errInput[0]);
  assert.equal(failMsg(new ApiError(403, "forbidden"), "en"), C.errDoc[0]);
  assert.equal(failMsg(new ApiError(404, "not found"), "en"), C.errDoc[0]);
  assert.equal(failMsg(new ApiError(500, "server"), "en"), C.errServer[0]);
});
