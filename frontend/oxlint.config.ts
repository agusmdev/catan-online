import { defineConfig, type OxlintConfig } from 'oxlint'

// React rules apply to app code only: Playwright fixtures call `use()`, which
// react-hooks would report as a hook call.
const reactFiles = ['src/**/*.{ts,tsx}']

// This project is tested only end to end, against the real stack (e2e/).
// These rules make a mock, a fake backend or a unit-test runner a lint error.
const NO_MOCKS =
  'Tests here run end to end against the real backend and database (see e2e/fixtures.ts): no mocks, fakes or unit-test runners.'

const mockAndUnitTestLibraries = [
  'msw',
  'msw/*',
  '@mswjs/*',
  'playwright-msw',
  'nock',
  'sinon',
  'fetch-mock',
  '*-fetch-mock',
  'axios-mock-adapter',
  'miragejs',
  'pretender',
  'json-server',
  'vitest',
  'vitest/*',
  '@vitest/*',
  'jest',
  '@jest/*',
  '@testing-library/*',
  'jsdom',
  'happy-dom',
]

const noMockImports = { group: mockAndUnitTestLibraries, message: NO_MOCKS }

// Playwright APIs that fake or rewrite network traffic, or replace page code.
const networkFakes = ['route', 'routeFromHAR', 'unroute', 'unrouteAll', 'routeWebSocket']
// Browser network APIs a test could replace or patch in the page.
const networkApiNames = 'fetch|XMLHttpRequest|WebSocket|EventSource|Response|Request|Headers'
const networkApis = `/^(${networkApiNames})$/`
// Chrome DevTools Protocol sessions: Fetch.fulfillRequest fakes any response.
const cdpSessions = ['newCDPSession', 'newBrowserCDPSession']
const networkNames = `/^(${networkApiNames}|${[...networkFakes, ...cdpSessions].join('|')}|fulfill)$/`
// Network classes whose prototype a test could patch: Response.prototype.json = …
const networkClasses = '/^(XMLHttpRequest|WebSocket|EventSource|Response|Request|Headers)$/'

// Files ESLint checks with the e2e rules: everything Playwright or Node could load.
const e2eFiles = 'e2e/**/*.{ts,tsx,mts,cts,js,jsx,mjs,cjs}'

const USE_FIXTURES =
  "Import from './fixtures' (types too): every spec runs on the shared real-stack fixtures."
// Every package that exposes Playwright's test runner or browser API.
const playwrightEntryPoints = [
  '@playwright/test',
  'playwright',
  'playwright/test',
  'playwright-core',
]
const playwrightSubpaths = ['@playwright/*', 'playwright/*', 'playwright-core/*']
const PLAYWRIGHT_IN_E2E_ONLY =
  'Playwright belongs in e2e/ only, where lint checks it for network fakes. Do not put test helpers in app code.'
const noPlaywrightImports = {
  patterns: [
    noMockImports,
    { group: [...playwrightEntryPoints, ...playwrightSubpaths], message: PLAYWRIGHT_IN_E2E_ONLY },
  ],
}

// App code that specs may import. Anything else under src/ could hide a
// network fake from the e2e rules, so specs cannot import it.
const SRC_IMPORTS =
  'Specs may import only the text catalogue, API endpoints, auth constants and types from src/. Put test helpers in e2e/.'
const restrictedSrcImports = {
  regex: '^(@/|(\\.\\./)+src/)(?!(i18n/(es|terms)|lib/api-endpoints|lib/auth|types/[\\w-]+)$)',
  message: SRC_IMPORTS,
}

// Playwright methods that fake the backend, inject page code or render fake HTML.
const fakingProperties = [
  ...[...networkFakes, 'fulfill'].map(property => ({
    property,
    message: `${NO_MOCKS} ${property}() fakes the backend; seed data through the real API instead.`,
  })),
  {
    property: 'addInitScript',
    message: `${NO_MOCKS} Init scripts can stub fetch in the page. To sign in, use the authedPage or loginAs fixture.`,
  },
  {
    property: 'addScriptTag',
    message: `${NO_MOCKS} Injected scripts can stub fetch in the page.`,
  },
  ...cdpSessions.map(property => ({
    property,
    message: `${NO_MOCKS} A CDP session can intercept and fake network traffic (Fetch.fulfillRequest).`,
  })),
  {
    property: 'setContent',
    message: `${NO_MOCKS} setContent() renders fake HTML in place of the app; open a real page with goto().`,
  },
]

/** Rules that fail the run, one in each line. */
const errors = (rules: string) =>
  Object.fromEntries(
    rules
      .trim()
      .split(/\s+/)
      .map(rule => [rule, 'error' as const])
  )

// The recommended rules of ESLint and typescript-eslint.
const recommended = errors(`
    constructor-super
    for-direction
    getter-return
    no-async-promise-executor
    no-case-declarations
    no-class-assign
    no-compare-neg-zero
    no-cond-assign
    no-const-assign
    no-constant-binary-expression
    no-constant-condition
    no-control-regex
    no-debugger
    no-delete-var
    no-dupe-class-members
    no-dupe-else-if
    no-dupe-keys
    no-duplicate-case
    no-empty
    no-empty-character-class
    no-empty-pattern
    no-empty-static-block
    no-ex-assign
    no-extra-boolean-cast
    no-fallthrough
    no-func-assign
    no-global-assign
    no-import-assign
    no-invalid-regexp
    no-irregular-whitespace
    no-loss-of-precision
    no-misleading-character-class
    no-new-native-nonconstructor
    no-nonoctal-decimal-escape
    no-obj-calls
    no-prototype-builtins
    no-redeclare
    no-regex-spaces
    no-self-assign
    no-setter-return
    no-shadow-restricted-names
    no-sparse-arrays
    no-this-before-super
    no-unexpected-multiline
    no-unreachable
    no-unsafe-finally
    no-unsafe-negation
    no-unsafe-optional-chaining
    no-unused-labels
    no-unused-private-class-members
    no-useless-backreference
    no-useless-catch
    no-useless-escape
    no-with
    require-yield
    use-isnan
    valid-typeof
    no-array-constructor
    no-unused-expressions
    typescript/ban-ts-comment
    typescript/no-duplicate-enum-values
    typescript/no-empty-object-type
    typescript/no-extra-non-null-assertion
    typescript/no-misused-new
    typescript/no-namespace
    typescript/no-non-null-asserted-optional-chain
    typescript/no-require-imports
    typescript/no-this-alias
    typescript/no-unnecessary-type-constraint
    typescript/no-unsafe-declaration-merging
    typescript/no-unsafe-function-type
    typescript/no-wrapper-object-types
    typescript/prefer-as-const
    typescript/prefer-namespace-keyword
    typescript/triple-slash-reference
  `)

// The recommended rules of react, react-hooks and jsx-a11y.
const reactAndAccessibility: OxlintConfig['rules'] = {
  ...errors(`
    react/display-name
    react/jsx-key
    react/jsx-no-comment-textnodes
    react/jsx-no-duplicate-props
    react/jsx-no-target-blank
    react/jsx-no-undef
    react/no-children-prop
    react/no-danger-with-children
    react/no-direct-mutation-state
    react/no-find-dom-node
    react/no-is-mounted
    react/no-render-return-value
    react/no-string-refs
    react/no-unescaped-entities
    react/no-unknown-property
    react/rules-of-hooks
    react/static-components
    react/use-memo
    react/preserve-manual-memoization
    react/immutability
    react/globals
    react/refs
    react/set-state-in-effect
    react/error-boundaries
    react/purity
    react/set-state-in-render
    jsx-a11y/alt-text
    jsx-a11y/anchor-has-content
    jsx-a11y/anchor-is-valid
    jsx-a11y/aria-activedescendant-has-tabindex
    jsx-a11y/aria-props
    jsx-a11y/aria-proptypes
    jsx-a11y/aria-role
    jsx-a11y/aria-unsupported-elements
    jsx-a11y/autocomplete-valid
    jsx-a11y/click-events-have-key-events
    jsx-a11y/heading-has-content
    jsx-a11y/html-has-lang
    jsx-a11y/iframe-has-title
    jsx-a11y/img-redundant-alt
    jsx-a11y/label-has-associated-control
    jsx-a11y/media-has-caption
    jsx-a11y/mouse-events-have-key-events
    jsx-a11y/no-access-key
    jsx-a11y/no-autofocus
    jsx-a11y/no-distracting-elements
    jsx-a11y/no-redundant-roles
    jsx-a11y/role-has-required-aria-props
    jsx-a11y/role-supports-aria-props
    jsx-a11y/scope
    jsx-a11y/tabindex-no-positive
  `),
  'react/exhaustive-deps': 'warn',
  'react/incompatible-library': 'warn',
  'react/unsupported-syntax': 'warn',
  'jsx-a11y/interactive-supports-focus': [
    'error',
    { tabbable: ['button', 'checkbox', 'link', 'searchbox', 'spinbutton', 'switch', 'textbox'] },
  ],
  'jsx-a11y/no-interactive-element-to-noninteractive-role': [
    'error',
    { tr: ['none', 'presentation'], canvas: ['img'] },
  ],
  'jsx-a11y/no-noninteractive-element-interactions': [
    'error',
    {
      handlers: [
        'onClick',
        'onError',
        'onLoad',
        'onMouseDown',
        'onMouseUp',
        'onKeyPress',
        'onKeyDown',
        'onKeyUp',
      ],
      alert: ['onKeyUp', 'onKeyDown', 'onKeyPress'],
      body: ['onError', 'onLoad'],
      dialog: ['onKeyUp', 'onKeyDown', 'onKeyPress'],
      iframe: ['onError', 'onLoad'],
      img: ['onError', 'onLoad'],
    },
  ],
  'jsx-a11y/no-noninteractive-element-to-interactive-role': [
    'error',
    {
      ul: ['listbox', 'menu', 'menubar', 'radiogroup', 'tablist', 'tree', 'treegrid'],
      ol: ['listbox', 'menu', 'menubar', 'radiogroup', 'tablist', 'tree', 'treegrid'],
      li: ['menuitem', 'menuitemradio', 'menuitemcheckbox', 'option', 'row', 'tab', 'treeitem'],
      table: ['grid'],
      td: ['gridcell'],
      fieldset: ['radiogroup', 'presentation'],
    },
  ],
  'jsx-a11y/no-noninteractive-tabindex': [
    'error',
    { tags: [], roles: ['tabpanel'], allowExpressionValues: true },
  ],
  'jsx-a11y/no-static-element-interactions': [
    'error',
    {
      allowExpressionValues: true,
      handlers: ['onClick', 'onMouseDown', 'onMouseUp', 'onKeyPress', 'onKeyDown', 'onKeyUp'],
    },
  ],
}

export default defineConfig({
  plugins: ['typescript', 'react', 'jsx-a11y'],
  // `eslint-js` has ESLint's own rules. oxlint has no `no-restricted-syntax`, and its
  // `no-restricted-imports` cannot read the look-ahead of restrictedSrcImports.
  jsPlugins: [
    './lint/no-hardcoded-text.js',
    { name: 'eslint-js', specifier: 'oxlint-plugin-eslint' },
  ],
  // Only the rules named here run.
  categories: { correctness: 'off' },
  env: { builtin: true },
  ignorePatterns: [
    'node_modules/**',
    '.output/**',
    '.tanstack/**',
    'dist/**',
    'build/**',
    'playwright-report/**',
    'test-results/**',
    'blob-report/**',
    '/*.config.ts',
    '/*.config.js',
  ],
  rules: {
    ...recommended,
    'no-unused-vars': ['error', { argsIgnorePattern: '^_' }],
    'typescript/no-explicit-any': 'warn',
    'eslint-js/no-restricted-imports': ['error', noPlaywrightImports],
    'no-restricted-properties': ['error', ...fakingProperties],
  },
  overrides: [
    {
      files: ['**/*.{ts,tsx,mts,cts}'],
      rules: {
        'constructor-super': 'off',
        'getter-return': 'off',
        'no-class-assign': 'off',
        'no-const-assign': 'off',
        'no-dupe-class-members': 'off',
        'no-dupe-keys': 'off',
        'no-func-assign': 'off',
        'no-import-assign': 'off',
        'no-new-native-nonconstructor': 'off',
        'no-obj-calls': 'off',
        'no-redeclare': 'off',
        'no-setter-return': 'off',
        'no-this-before-super': 'off',
        'no-unreachable': 'off',
        'no-unsafe-negation': 'off',
        'no-var': 'error',
        'no-with': 'off',
        'prefer-const': 'error',
        'prefer-rest-params': 'error',
        'prefer-spread': 'error',
      },
    },
    { files: reactFiles, rules: reactAndAccessibility },
    {
      // No exemption for components/ui: a shadcn file with text in it uses the catalogue too.
      files: reactFiles,
      excludeFiles: ['src/i18n/**', 'src/routeTree.gen.ts'],
      rules: {
        // `allow`: exact strings that look like text but that no player reads.
        // The one here is part of the content security policy (src/security-headers.ts).
        'comarca/no-hardcoded-text': ['error', { allow: ["'self' data: blob:"] }],
        'comarca/no-disable': 'error',
      },
    },
    {
      // The elements of the 3D scene belong to three.js: `position` is no DOM attribute. tsc knows
      // their properties (@react-three/fiber types them).
      files: ['src/features/board3d/**/*.tsx'],
      rules: { 'react/no-unknown-property': 'off' },
    },
    {
      // Settings and helpers that no form shows: their Zod checks need no text.
      files: ['src/lib/**/*.{ts,tsx}'],
      rules: { 'comarca/no-hardcoded-text': ['error', { allow: [], zodMessages: false }] },
    },
    {
      // Every file type Playwright or Node could load from e2e/, not only .ts.
      files: [e2eFiles],
      rules: {
        'eslint-js/no-restricted-imports': [
          'error',
          {
            paths: playwrightEntryPoints.map(name => ({ name, message: USE_FIXTURES })),
            patterns: [
              noMockImports,
              restrictedSrcImports,
              { group: playwrightSubpaths, message: USE_FIXTURES },
            ],
          },
        ],
        'no-restricted-properties': [
          'error',
          ...fakingProperties,
          {
            property: 'waitForTimeout',
            message: 'Do not sleep. Wait for the visible result with expect(...), which retries.',
          },
        ],
        'eslint-js/no-restricted-syntax': [
          'error',
          // Replacing the browser's network APIs: window.fetch = …, window['fetch'] = …,
          // Object.assign(window, { fetch }), Reflect.set(window, 'fetch', …), defineProperty(…).
          {
            selector: `AssignmentExpression > MemberExpression.left[property.name=${networkApis}]`,
            message: `${NO_MOCKS} Do not replace the browser's network APIs.`,
          },
          {
            selector: `Property[key.name=${networkApis}]`,
            message: `${NO_MOCKS} Do not replace the browser's network APIs.`,
          },
          // Patching a network class: Response.prototype.json = …, XMLHttpRequest.prototype.open = …,
          // window.Response.prototype, Object.defineProperty(Response.prototype, …).
          {
            selector: `MemberExpression[property.name='prototype']:matches([object.name=${networkClasses}], [object.property.name=${networkClasses}])`,
            message: `${NO_MOCKS} Do not patch the browser's network classes.`,
          },
          // A string naming a network API or a Playwright interception method, used
          // to reach it: window['fetch'], Reflect.set(…, 'fetch'),
          // `const r = 'route'; (page as any)[r](…)`. Plain strings such as
          // resourceType() === 'fetch' or { name: 'Request' } are fine.
          ...[
            `MemberExpression[computed=true] > Literal.property[value=${networkNames}]`,
            `MemberExpression[computed=true] > TemplateLiteral.property > TemplateElement[value.cooked=${networkNames}]`,
            `CallExpression[callee.object.name=/^(Reflect|Object)$/] > Literal[value=${networkNames}]`,
            `VariableDeclarator > Literal.init[value=${networkNames}]`,
            `VariableDeclarator > TemplateLiteral.init > TemplateElement[value.cooked=${networkNames}]`,
          ].map(selector => ({
            selector,
            message: `${NO_MOCKS} Do not reach network APIs or route() by name.`,
          })),
          // CDP network commands ('Fetch.enable', 'Fetch.fulfillRequest', 'Network.…'),
          // in case a CDP session is reached another way.
          {
            selector: String.raw`:matches(Literal[value=/^(Fetch|Network)\./], TemplateElement[value.cooked=/^(Fetch|Network)\./])`,
            message: `${NO_MOCKS} Do not send CDP network commands.`,
          },
          // page.evaluate('window.fetch = …') hides code from these rules: pass a function.
          {
            selector:
              'CallExpression[callee.property.name=/^(evaluate|evaluateHandle|evaluateAll|\\$eval|\\$\\$eval)$/] > :matches(Literal, TemplateLiteral).arguments:first-child',
            message: 'Pass a function to evaluate(), not a string of code, so lint can check it.',
          },
          {
            selector: 'ImportExpression',
            message: `${USE_FIXTURES} Use static imports.`,
          },
          {
            selector: "CallExpression[callee.name='require']",
            message: `${USE_FIXTURES} Use static imports.`,
          },
          // retries: 0 in playwright.config.ts. A flaky test is a bug to fix, not to
          // retry: test.describe.configure({ retries }) would hide it.
          {
            selector: "Property:matches([key.name='retries'], [key.value='retries'])",
            message: 'Do not set retries. A flaky test is a bug to fix, not to retry.',
          },
          // Every test runs, every time. A test that cannot pass is a bug to fix or delete.
          {
            selector: 'MemberExpression[property.name=/^(skip|fixme|only|fail)$/]',
            message:
              'Do not skip, fixme, fail or focus tests. If you truly must, add an oxlint-disable-next-line comment that says why.',
          },
        ],
      },
    },
    {
      // fixtures.ts is the one file that wraps @playwright/test for the specs.
      files: ['e2e/fixtures.ts'],
      rules: {
        'eslint-js/no-restricted-imports': [
          'error',
          {
            paths: playwrightEntryPoints
              .filter(name => name !== '@playwright/test')
              .map(name => ({ name, message: USE_FIXTURES })),
            patterns: [
              noMockImports,
              restrictedSrcImports,
              { group: [...playwrightSubpaths, '!@playwright/test'], message: USE_FIXTURES },
            ],
          },
        ],
      },
    },
    {
      // Generic <label> wrapper: callers associate it with a control via htmlFor.
      files: ['src/components/ui/label.tsx'],
      rules: {
        'jsx-a11y/label-has-associated-control': 'off',
      },
    },
  ],
})
