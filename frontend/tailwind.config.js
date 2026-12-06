/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F3F4F0",
        surface: "#FFFFFF",
        ink: { DEFAULT: "#16201B", soft: "#4A5750", faint: "#76827B" },
        line: "#DADDD5",
        pine: { DEFAULT: "#1E4D40", dark: "#143A30", tint: "#E3EEE9" },
        marigold: { DEFAULT: "#E3A02F", tint: "#FBF0D9" },
        danger: "#B3402F",
      },
      fontFamily: {
        display: ['"Bricolage Grotesque Variable"', "system-ui", "sans-serif"],
        sans: ['"Instrument Sans Variable"', "system-ui", "sans-serif"],
      },
      borderRadius: { DEFAULT: "6px", lg: "12px" },
      boxShadow: {
        card: "0 1px 2px rgba(22,32,27,.04), 0 4px 14px rgba(22,32,27,.05)",
        lift: "0 2px 4px rgba(22,32,27,.06), 0 12px 30px rgba(22,32,27,.11)",
      },
      keyframes: { "fade-up": { "0%": { opacity: "0", transform: "translateY(6px)" }, "100%": { opacity: "1", transform: "none" } } },
      animation: { "fade-up": "fade-up .35s ease-out both" },
    },
  },
  plugins: [],
};
