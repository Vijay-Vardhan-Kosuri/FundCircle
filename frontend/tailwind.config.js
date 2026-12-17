/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        forest: {
          50: "#F2F7F4",
          100: "#E1EDE6",
          200: "#C2DCCD",
          500: "#1E7A46",
          600: "#166534",
          700: "#14532D",
          800: "#0F3F22",
          900: "#10261A",
        },
        amberfc: {
          50: "#FFF8EB",
          100: "#FDECCB",
          500: "#D97706",
          600: "#B45309",
          700: "#92400E",
        },
        surface: "#F3F5F4",
        borderfc: "#DCE3DF",
        ink: {
          primary: "#1B2420",
          secondary: "#52605A",
          muted: "#71807A",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "Segoe UI", "Roboto", "sans-serif"],
      },
    },
  },
  plugins: [],
};
