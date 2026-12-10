import cloudflare from '@cloudflare/oxlint-config';
import { defineConfig } from 'oxlint';

export default defineConfig({
  extends: [cloudflare],
  env: { ...cloudflare.env, browser: true },
  // Loaded from CDN <script> tags in frontend/*.html.
  globals: { L: 'readonly', html2pdf: 'readonly', introJs: 'readonly' },
  ignorePatterns: [
    ...cloudflare.ignorePatterns,
    '.agents/**',
    '.claude/**',
    '.venv/**',
    'docs/**',
    'frontend/vendor/**',
  ],
  // Migration baseline (migrate-oxlint-config step 1): rules that failed on adoption
  // (2026-12-08, 279 findings in frontend/*.js). Each one is temporary: re-enable it in
  // its own commit with fixes, or replace 'off' with a written reason it stays off.
  // Likely real bugs, do first: await-thenable, no-floating-promises, no-misused-promises,
  // no-empty, no-promise-executor-return, eqeqeq, no-unused-vars.
  rules: {
    'typescript/await-thenable': 'off',
    'typescript/no-floating-promises': 'off',
    'typescript/no-misused-promises': 'off',
    'no-empty': 'off',
    'no-promise-executor-return': 'off',
    eqeqeq: 'off',
    'no-unused-vars': 'off',
    'no-console': 'off',
    'prefer-const': 'off',
    curly: 'off',
    'object-shorthand': 'off',
    'unicorn/prefer-optional-catch-binding': 'off',
    'unicorn/catch-error-name': 'off',
    'unicorn/prefer-string-replace-all': 'off',
    'unicorn/numeric-separators-style': 'off',
    'unicorn/consistent-function-scoping': 'off',
    'unicorn/prefer-dom-node-append': 'off',
    'unicorn/prefer-number-properties': 'off',
    'unicorn/prefer-at': 'off',
  },
});
