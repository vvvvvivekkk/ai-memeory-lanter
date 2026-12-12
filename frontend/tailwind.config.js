/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        // Light theme: white + orange. (Token names kept from the first dark design.)
        indigo: {
          lantern: '#FFF4E8',   // soft orange-tinted surface
          deep: '#FFFFFF',      // page / card background
        },
        amber: {
          lantern: '#F97316',   // main orange
          soft: '#C2410C',      // deep orange for secondary text
        },
        cream: '#2B1D14',       // main text: warm near-black
        rose: {
          lantern: '#E11D48',
        },
      },
      fontFamily: {
        serif: ['"Noto Serif TC"', '"Songti TC"', 'Cambria', 'Georgia', 'serif'],
        sans: ['"Inter"', 'system-ui', '-apple-system', '"Microsoft JhengHei"', '"PingFang TC"', 'sans-serif'],
      },
      animation: {
        'lantern-glow': 'glow 3s ease-in-out infinite alternate',
      },
      keyframes: {
        glow: {
          '0%': { boxShadow: '0 0 20px rgba(245, 158, 11, 0.5)' },
          '100%': { boxShadow: '0 0 40px rgba(245, 158, 11, 0.9)' },
        },
      },
    },
  },
  plugins: [],
};
