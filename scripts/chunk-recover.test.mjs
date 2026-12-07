// Jalankan: node --experimental-strip-types scripts/chunk-recover.test.mjs
import assert from "node:assert/strict";
import { isChunkError, recover } from "../src/lib/chunk-recover.ts";
assert(isChunkError({ name: "ChunkLoadError", message: "Loading chunk 249 failed." }));
assert(isChunkError("Loading chunk 249 failed"));
assert(isChunkError(new TypeError("Failed to fetch dynamically imported module: x.js")));
assert(!isChunkError(new Error("boom")) && !isChunkError(null) && !isChunkError(undefined));
const m = new Map();
const st = { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v) };
let n = 0;
const rl = () => n++;
assert.equal(recover(st, rl, 1000), true); assert.equal(n, 1);
assert.equal(recover(st, rl, 20000), false); assert.equal(n, 1); // <30s: tak reload
assert.equal(recover(st, rl, 31001), true); assert.equal(n, 2); // >30s: boleh lagi
assert.equal(recover({ getItem: () => null, setItem() { throw 1; } }, rl, 1), false); assert.equal(n, 2);
console.log("ok");
