/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: "#16212B", soft: "#3B4854", mute: "#6B7782" },
        canvas: "#F2F4F3",
        line: "#D8DEDB",
        accent: { DEFAULT: "#0D6B5E", dark: "#09524A", soft: "#DDF0EB" },
        amber: { DEFAULT: "#B7791F", soft: "#FBF0DA" },
        danger: { DEFAULT: "#B3261E", soft: "#FBE7E5" },
      },
      fontFamily: { sans: ['"IBM Plex Sans"', "Segoe UI", "system-ui", "sans-serif"] },
    },
  },
  plugins: [],
};
