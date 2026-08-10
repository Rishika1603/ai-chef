/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: { DEFAULT: '#0b0910', 900: '#0e0c16', 800: '#151221', 700: '#1e1a30' },
        flame: { DEFAULT: '#ff8a3d', soft: '#ffb37d', deep: '#f97316' },
        rose: '#ff5d8f',
        grape: '#a78bfa',
        mint: '#4ade80',
        sky: '#22d3ee',
      },
      fontFamily: {
        display: ['Fraunces', 'Georgia', 'serif'],
        sans: ['Outfit', 'system-ui', 'sans-serif'],
      },
      boxShadow: {
        glow: '0 0 40px -8px rgba(255,138,61,0.45)',
        'glow-violet': '0 0 40px -8px rgba(167,139,250,0.45)',
        'inner-light': 'inset 0 1px 0 0 rgba(255,255,255,0.12)',
      },
      animation: {
        float: 'float 7s ease-in-out infinite',
        'float-slow': 'float 11s ease-in-out infinite',
        drift: 'drift 22s ease-in-out infinite alternate',
        'drift-2': 'drift2 26s ease-in-out infinite alternate',
        shimmer: 'shimmer 3.2s linear infinite',
        marquee: 'marquee 36s linear infinite',
        'spin-slow': 'spin 24s linear infinite',
        dash: 'dash 1.4s linear infinite',
      },
      keyframes: {
        float: {
          '0%,100%': { transform: 'translateY(0)' },
          '50%': { transform: 'translateY(-14px)' },
        },
        drift: {
          '0%': { transform: 'translate(0,0) scale(1)' },
          '100%': { transform: 'translate(70px,-50px) scale(1.18)' },
        },
        drift2: {
          '0%': { transform: 'translate(0,0) scale(1.1)' },
          '100%': { transform: 'translate(-80px,60px) scale(0.92)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '0% 50%' },
          '100%': { backgroundPosition: '200% 50%' },
        },
        marquee: {
          '0%': { transform: 'translateX(0)' },
          '100%': { transform: 'translateX(-50%)' },
        },
        dash: {
          to: { strokeDashoffset: '-120' },
        },
      },
    },
  },
  plugins: [],
}
