/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: "#EFF8F7",
          100: "#D7EEEC",
          200: "#AEDDD8",
          300: "#7BC6BF",
          400: "#43A79F",
          500: "#248A84",
          600: "#176F6B",
          700: "#155A58",
          800: "#164847",
          900: "#153C3B",
        },
      },
      boxShadow: {
        card: "0 1px 2px rgba(15, 23, 42, 0.04), 0 8px 24px rgba(15, 23, 42, 0.04)",
        pop: "0 18px 48px rgba(15, 23, 42, 0.13)",
      },
    },
  },
  plugins: [],
}
