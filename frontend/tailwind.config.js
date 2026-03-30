/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cyber: {
          bg:       '#0a0e1a',
          card:     '#0f1629',
          border:   '#1e2d4a',
          accent:   '#00d4ff',
          accent2:  '#7c3aed',
          success:  '#00ff88',
          danger:   '#ff3b3b',
          warning:  '#ffb800',
          text:     '#c8d8f0',
          muted:    '#4a6080',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
        mono: ['JetBrains Mono', 'Fira Code', 'monospace'],
      },
      boxShadow: {
        'cyber':       '0 0 20px rgba(0,212,255,0.15)',
        'cyber-lg':    '0 0 40px rgba(0,212,255,0.25)',
        'danger':      '0 0 20px rgba(255,59,59,0.25)',
        'success':     '0 0 20px rgba(0,255,136,0.15)',
      },
      animation: {
        'pulse-glow':  'pulseGlow 2s ease-in-out infinite',
        'slide-in':    'slideIn 0.3s ease-out',
        'fade-in':     'fadeIn 0.4s ease-out',
        'blink':       'blink 1s step-end infinite',
      },
      keyframes: {
        pulseGlow: {
          '0%, 100%': { opacity: 1 },
          '50%':      { opacity: 0.4 },
        },
        slideIn: {
          from: { transform: 'translateX(-20px)', opacity: 0 },
          to:   { transform: 'translateX(0)',      opacity: 1 },
        },
        fadeIn: {
          from: { opacity: 0, transform: 'translateY(8px)' },
          to:   { opacity: 1, transform: 'translateY(0)' },
        },
        blink: {
          '0%, 100%': { opacity: 1 },
          '50%':      { opacity: 0 },
        },
      },
    },
  },
  plugins: [],
};
