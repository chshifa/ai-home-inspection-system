/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        navy: { DEFAULT: '#14324A', dark: '#0E2638', light: '#1E4460' },
        brand: { DEFAULT: '#0E7C7B', dark: '#0A5E5D', light: '#E6F2F2' },
        ink: '#24313D',
        muted: '#5B6B7A',
        line: '#D9E1E8',
        canvas: '#F4F6F8',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'Segoe UI', 'Roboto', 'Helvetica Neue', 'Arial', 'sans-serif'],
      },
      boxShadow: { card: '0 1px 2px rgba(16,42,67,.06), 0 4px 16px rgba(16,42,67,.05)' },
    },
  },
  plugins: [],
}
