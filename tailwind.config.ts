import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#FAFAF8",
        body: "#57534E",
        muted: "#78716C",
        ink: "#18181B",
        paper: "#FAF9F6",
        "paper-input": "#F6F5F1",
        hairline: "#EAE8E3",
        "hairline-soft": "#F0EEE9",
        "card-border": "#E5E3DD",
        "teal-soft-landing": "#E8F3F0",
        "landing-ink": "#141413",
        // landing v2 (reconstruction) tokens — reference: studex emergentagent
        p2: "#F4F3EF",
        ink2: "#1A1A1A",
        inksoft: "#4A4D4A",
        inkmute: "#686B66",
        line: "#E5E3DC",
        line2: "#D3D0C7",
        accent: { DEFAULT: "#0F766E", hover: "#0B5D57" },
        tier: {
          green: "#127A52",
          greenbg: "#ECF7F2",
          greenline: "#BFE3D2",
          amber: "#B45309",
          amberbg: "#FEF7EC",
          amberline: "#F2D9A8",
          red: "#B91C1C",
          redbg: "#FEF2F2",
          redline: "#F2C7C7",
        },
        "watermark": "#636764", // QA-020: 3.03:1 vs footer ink2 #1A1A1A (teks 281px butuh 3:1; #242826 lama = 1.16)
        "badge-credible": {
          bg: "#EBF7F2",
          border: "#B8E2D0",
          text: "#0F6E5D",
        },
        "badge-check": {
          bg: "#FEF6E7",
          border: "#F2D29B",
          text: "#9A5B13",
        },
        "badge-retracted": {
          bg: "#FDF0F0",
          border: "#F2C2C2",
          text: "#B42318",
        },
        "card-soft": "0 1px 2px rgba(24,24,27,0.04), 0 8px 24px rgba(24,24,27,0.06)",
        teal: {
          DEFAULT: "#0F6E5D",
          hover: "#0C594B",
          soft: "#E6F0EF",
        },
        good: "#15803D",
        warn: "#B45309",
        bad: "#B91C1C",
        goodsoft: "#EAF4EC",
        warnsoft: "#FBEFDD",
        badsoft: "#FBEAEA",
      },
      fontFamily: {
        sans: ["var(--font-inter)", "system-ui", "sans-serif"],
        serif: ["var(--font-source-serif)", "Georgia", "serif"],
        mono: ["var(--font-jetbrains)", "Menlo", "monospace"],
      },
      borderRadius: {
        DEFAULT: "8px",
      },
      boxShadow: {
        card: "0 1px 3px rgba(28, 43, 42, 0.12), 0 4px 12px rgba(28, 43, 42, 0.08)",
      },
      keyframes: {
        "v2-marquee": {
          from: { transform: "translateX(0)" },
          to: { transform: "translateX(-25%)" },
        },
      },
      animation: {
        "v2-marquee": "v2-marquee 24s linear infinite",
      },
    },
  },
  plugins: [],
};

export default config;
