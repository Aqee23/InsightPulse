import js from '@eslint/js'
import globals from 'globals'
import reactHooks from 'eslint-plugin-react-hooks'
import reactRefresh from 'eslint-plugin-react-refresh'
import tseslint from 'typescript-eslint'
import eslintConfigPrettier from 'eslint-config-prettier'

export default tseslint.config(
  // Never lint build output.
  { ignores: ['dist'] },

  // Rules for all application source (TypeScript + TSX).
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      js.configs.recommended, // core JS correctness rules
      tseslint.configs.recommended, // TypeScript-aware rules
    ],
    // Register plugins explicitly as objects (flat-config requirement).
    plugins: {
      'react-hooks': reactHooks,
      'react-refresh': reactRefresh,
    },
    languageOptions: {
      ecmaVersion: 2020,
      globals: globals.browser, // window, document, etc.
    },
    rules: {
      // Enforce the Rules of Hooks.
      ...reactHooks.configs.recommended.rules,
      // Warn if a file exports things that break Vite fast-refresh.
      'react-refresh/only-export-components': [
        'warn',
        { allowConstantExport: true },
      ],
    },
  },

  // shadcn/ui components intentionally co-export variant helpers (e.g.
  // buttonVariants), which is fine. Silence the fast-refresh warning for
  // these vendored files only — our own code still enforces it.
  {
    files: ['src/components/ui/**/*.{ts,tsx}'],
    rules: {
      'react-refresh/only-export-components': 'off',
    },
  },

  // MUST be last: turns off ESLint rules that would fight Prettier.
  eslintConfigPrettier,
)
