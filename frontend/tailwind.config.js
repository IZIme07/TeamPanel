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
        primary: {
          DEFAULT: '#066bf9',
          hover: '#0558d4',
          glow: 'rgba(6, 107, 249, 0.5)',
        },
        background: {
          light: '#f5f7f8',
          dark: '#0f1723',
        },
        surface: {
          DEFAULT: '#121926',
          dark: '#0f1723',
          darker: '#101823',
          highlight: '#21324a',
        },
        border: {
          light: '#e2e8f0',
          dark: '#1f2a3d',
          DEFAULT: '#2f486a',
        },
        accent: {
          green: '#22c55e',
          orange: '#f97316',
          red: '#ef4444',
          purple: '#a855f7',
          cyan: '#00d4ff',
        },
        'accent-cyan': '#00d4ff',
        card: {
          dark: '#162030',
          hover: '#1c283a',
        },
        'primary-glow': 'rgba(6, 107, 249, 0.4)',
        neon: {
          violet: '#8b5cf6',
          pink: '#ec4899',
        },
      },
      fontFamily: {
        display: ['Space Grotesk', 'sans-serif'],
        body: ['Noto Sans', 'sans-serif'],
        mono: ['JetBrains Mono', 'monospace'],
      },
      borderRadius: {
        DEFAULT: '0.25rem',
        lg: '0.5rem',
        xl: '0.75rem',
        '2xl': '1rem',
        full: '9999px',
      },
      boxShadow: {
        'glow': '0 0 20px rgba(6, 107, 249, 0.5)',
        'glow-sm': '0 0 10px rgba(6, 107, 249, 0.3)',
        'glow-hover': '0 0 25px rgba(6, 107, 249, 0.4), 0 0 10px rgba(0, 212, 255, 0.2)',
        'modal': '0 25px 50px -12px rgba(0, 0, 0, 0.75)',
        'neon': '0 0 10px rgba(6, 107, 249, 0.15), inset 0 0 20px rgba(6, 107, 249, 0.05)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'shimmer': 'shimmer 1s infinite',
        'fade-in': 'fade-in 0.5s ease-out forwards',
      },
      keyframes: {
        shimmer: {
          '100%': { transform: 'translateX(100%)' },
        },
        'fade-in': {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
      },
    },
  },
  plugins: [],
}
