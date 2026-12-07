
import assert from "node:assert/strict";
function venueTierOf(h) { if (h == null || h < 1) return null; return h >= 40 ? "High" : h >= 10 ? "Moderate" : "Low"; }
function venueBadgeOf(p) {
  if (p.is_doaj === undefined && p.venue_h_index === undefined) return null;
  if (p.is_doaj) return { kind: "doaj" };
  const tier = venueTierOf(p.venue_h_index);
  if (tier) return { kind: "tier", tier };
  return { kind: "notIndexed" };
}
assert.deepStrictEqual(venueBadgeOf({ is_doaj: true }), { kind: "doaj" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: true, venue_h_index: 90 }), { kind: "doaj" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 55 }), { kind: "tier", tier: "High" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 40 }), { kind: "tier", tier: "High" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 39 }), { kind: "tier", tier: "Moderate" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 10 }), { kind: "tier", tier: "Moderate" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 9 }), { kind: "tier", tier: "Low" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 1 }), { kind: "tier", tier: "Low" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: null }), { kind: "notIndexed" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false, venue_h_index: 0 }), { kind: "notIndexed" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: false }), { kind: "notIndexed" });
assert.deepStrictEqual(venueBadgeOf({ is_doaj: undefined, venue_h_index: null }), { kind: "notIndexed" });
assert.strictEqual(venueBadgeOf({}), null);
assert.strictEqual(venueBadgeOf({ is_doaj: undefined, venue_h_index: undefined }), null);
console.log("ALL VENUE LOGIC TESTS PASS");
