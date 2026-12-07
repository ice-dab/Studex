"use client";
// RUN_ID=s2ui7-20261207-owl
// s2ui7: badge indikator indexing venue di kartu paper (2 lokasi: SourcesDialog
// + ProjectResearchPanel). Varian visual NETRAL (v2-badge-idle, tanpa dot warna
// ok/warn/bad) supaya berbeda dari CredibilityBadge + badge tier credibility —
// venue = fakta indeks, bukan penilaian kredibilitas paper.
// is_doaj true -> "DOAJ indexed"; venue_h_index >= 1 -> tier High/Moderate/Low
// (>=40/>=10/1-9, dihitung FE); selainnya "Not in major index".
// Field belum ada di response -> venueBadgeOf null -> tidak render (no crash).
import { useLang, t as ti18n } from "@/i18n";
import { venueBadgeOf, type VenueTier } from "@/lib/sourcesAdapter";

const TIER_KEY: Record<VenueTier, string> = {
  High: "res.tier.High",
  Moderate: "src.venue.tier.Moderate",
  Low: "res.tier.Low",
};

export function VenueBadge({ p }: { p: { is_doaj?: boolean; venue_h_index?: number | null } }) {
  const { lang } = useLang();
  const b = venueBadgeOf(p);
  if (!b) return null;
  const text =
    b.kind === "doaj"
      ? ti18n(lang, "src.venue.doaj")
      : b.kind === "notIndexed"
        ? ti18n(lang, "src.venue.notIndexed")
        : ti18n(lang, TIER_KEY[b.tier]);
  return (
    <span className="v2-badge v2-badge-idle v2-badge-venue" data-testid="venue-badge">
      {/* label eksplisit utk screen reader: teks singkat badge monospace uppercase
          tidak cukup konteks; prefix "Venue" hanya utk AT, tidak tampil visual. */}
      <span className="sr-only">{ti18n(lang, "src.venue.a11y")}: </span>
      {text}
    </span>
  );
}
