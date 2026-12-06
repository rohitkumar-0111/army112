import type { Config } from "tailwindcss";

const config: Config = {
  darkMode: "class",
  content: ["./src/**/*.{js,ts,jsx,tsx,mdx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["var(--font-jakarta)", "sans-serif"],
        display: ["var(--font-jakarta)", "sans-serif"],
        mono: ["var(--font-jetbrains-mono)", "monospace"],
      },
      colors: {
        obsidian: "#06090B",
        emeraldTac: "#34D399",
        amberTac: "#F59E0B",
        crimsonTac: "#EF4444",
        sapphireTac: "#38BDF8",
      },
    },
  },
  plugins: [],
};

export default config;
