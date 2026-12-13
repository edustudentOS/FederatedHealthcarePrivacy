import type { Config } from 'tailwindcss';

export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: { 950: '#0b1d35', 900: '#102846', 800: '#17395e' },
        brand: { 50: '#eff6ff', 100: '#dbeafe', 500: '#2877d6', 600: '#1764bd', 700: '#154f91' },
        teal: { 500: '#1ba89b', 600: '#13877d' },
      },
      boxShadow: { card: '0 8px 28px rgba(26, 55, 94, .07)' },
    },
  },
  plugins: [],
} satisfies Config;
