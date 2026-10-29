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
        primary: {
          dark: "#0D4F4F",    // Dark teal green
          DEFAULT: "#0D4F4F",
          light: "#1A6B6B",
        },
        secondary: {
          DEFAULT: "#A8D5BA", // Soft mint green
          light: "#C5E8D1",
        },
        background: {
          DEFAULT: "#F8F9FA", // Off-white
          light: "#FFFFFF",
        },
        text: {
          primary: "#2D3436",  // Charcoal gray
          secondary: "#636E72",
        },
        success: "#2ECC71",   // Green
        warning: "#F39C12",   // Amber
        error: "#E74C3C",     // Soft red
      },
    },
  },
  plugins: [],
};
export default config;
