/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        brand: {
          dark: "#0a0f1d",
          darker: "#05070c",
          surface: "rgba(16, 24, 48, 0.7)",
          surfaceHover: "rgba(24, 36, 72, 0.9)",
          primary: "#06b6d4", // Cyan
          secondary: "#10b981", // Emerald
          accent: "#ec4899", // Pink
          warning: "#f59e0b", // Amber
          danger: "#ef4444", // Red
          textMuted: "#94a3b8", // Slate 400
          textLight: "#f8fafc" // Slate 50
        }
      },
      fontFamily: {
        sans: ['Outfit', 'Inter', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        glass: "0 8px 32px 0 rgba(0, 0, 0, 0.37)",
        glow: "0 0 15px rgba(6, 182, 212, 0.35)"
      }
    },
  },
  plugins: [],
}
