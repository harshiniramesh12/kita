import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./components/**/*.{js,ts,jsx,tsx,mdx}",
    "./app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Blue shades
        brand: {
          navy: "#142B5F",
          royal: "#2457C5",
          blue: "#3478F6",
          sky: "#60A5FA",
          light: "#DBEAFE",
          ice: "#EFF6FF",
        },
        // Purple shades
        grape: {
          deep: "#452080",
          royal: "#6438B8",
          vivid: "#8052D6",
          soft: "#A78BFA",
          lavender: "#DDD6FE",
          mist: "#F3F0FF",
        },
        canvas: "#F7F8FF",
        card: "#FFFFFF",
        ink: {
          DEFAULT: "#18213B", // main text
          soft: "#526078", // secondary text
          muted: "#5F6E84", // muted text (spec #64748B, darkened slightly for AA 4.5:1 on tinted backgrounds)
        },
        line: "#E2E8F0",
        // Status colours: DEFAULT for icons/borders, `ink` for text (WCAG AA on white and on `soft`).
        success: { DEFAULT: "#16A36A", ink: "#0F7A4F", soft: "#E7F7EF" },
        error: { DEFAULT: "#D94A55", ink: "#B4232F", soft: "#FDECEE" },
        warning: { DEFAULT: "#D99524", ink: "#8A5A0B", soft: "#FDF5E6" },
      },
      fontFamily: {
        sans: ["var(--font-inter)", "ui-sans-serif", "system-ui", "sans-serif"],
        // IPA needs fonts with full IPA Extensions coverage.
        ipa: ['"Segoe UI"', '"Noto Sans"', '"DejaVu Sans"', '"Lucida Sans Unicode"', "var(--font-inter)", "sans-serif"],
      },
      backgroundImage: {
        "brand-gradient": "linear-gradient(135deg, #2457C5 0%, #6438B8 100%)",
        "brand-gradient-deep": "linear-gradient(135deg, #142B5F 0%, #452080 100%)",
        "brand-gradient-soft": "linear-gradient(135deg, #EFF6FF 0%, #F3F0FF 100%)",
      },
      boxShadow: {
        card: "0 1px 2px rgba(20, 43, 95, 0.04), 0 8px 24px rgba(20, 43, 95, 0.06)",
        glow: "0 10px 30px -8px rgba(100, 56, 184, 0.45)",
      },
      keyframes: {
        "wave-bar": {
          "0%, 100%": { transform: "scaleY(0.35)" },
          "50%": { transform: "scaleY(1)" },
        },
        "pulse-ring": {
          "0%": { transform: "scale(1)", opacity: "0.55" },
          "100%": { transform: "scale(1.6)", opacity: "0" },
        },
      },
      animation: {
        "wave-bar": "wave-bar 1.4s ease-in-out infinite",
        "pulse-ring": "pulse-ring 1.6s ease-out infinite",
      },
    },
  },
  plugins: [],
};
export default config;
