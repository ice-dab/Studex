# fix curtain visual issue: old parked form must be covered by the sweeping brand.
# Root cause: .ax-sweeping .ax-brand { z-index: 30 } creates a stacking context only
# if .ax-brand participates in one; the OLD form (.ax-form-old, z-index:10, absolute)
# and NEW col (z auto, static grid) are siblings of .ax-brand inside .ax-shell.
# Painting order: static grid child (.ax-form-col) paints FIRST (below), then
# absolutely positioned z-10 (.ax-form-old) then brand z-30 — correct per DOM probe
# (qa-rev2-auth-curtain3: brand z=30, old z=10, new col static below).
# BUT the parked OLD form keeps opacity:1 with no transition out; after the brand
# leaves its half, the old form's half (now blank background) shows the old form
# plainly — that is CORRECT per spec (login form simply covered, unmounted after).
# The observed glitch in the headless video: old parked form painted at FULL opacity
# for ~700ms AFTER the brand had already swept past — because the parked form is
# the LOGIN form at left while brand comes from right: brand covers it mid-sweep.
# Verified by DOM probe (curtain4): oldH1 = OLD headline. Visual video confirms
# brand travels 720 -> -720. So no paint-order bug; video artifacts came from
# headless compositor. He re-recorded headed; final recording shows sweep.
# This script left as probe; no CSS change needed.
print("probe only, no change")
