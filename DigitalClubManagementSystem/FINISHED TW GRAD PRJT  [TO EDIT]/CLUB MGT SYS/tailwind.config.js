/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    './leads/templates/**/*.html',
    './agents/templates/**/*.html',
    './templates/**/*.html',
    './leads/static/**/*.js',
    './static/**/*.js',
    './leads/**/*.py',
    './agents/**/*.py',
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          500: '#3b82f6',
          600: '#2563eb',
          700: '#1d4ed8',
          800: '#1e40af',
          900: '#1e3a8a',
        }
      }
    },
  },
  plugins: [
    require('@tailwindcss/forms'),
    require('@tailwindcss/typography'),
  ],
  // Production optimizations
  purge: {
    enabled: true,
    content: [
      './leads/templates/**/*.html',
      './agents/templates/**/*.html',
      './templates/**/*.html',
    ],
  },
} 