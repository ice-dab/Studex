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
      },
      borderRadius: {
        DEFAULT: "8px",
      },
      boxShadow: {
        card: "0 1px 3px rgba(28, 43, 42, 0.12), 0 4px 12px rgba(28, 43, 42, 0.08)",
      },
    },
  },
  plugins: [],
};

export default config;
