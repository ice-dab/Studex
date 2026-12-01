import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        base: "#FAFAF8",
        ink: "#1C2B2A",
        teal: {
          DEFAULT: "#0F766E",
          hover: "#0B5D57",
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
