/**
 * Guards for the text catalogue (src/i18n/) and for the lint rule that sends
 * every text there. They read files and run oxlint, not the app. The screens
 * are tested in the other specs.
 */
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { createCatalogue, t } from '../src/i18n/es'
import { termWords, type TermWord } from '../src/i18n/terms'
import { test, expect, authHeaders } from './fixtures'
import { lint } from './support/lint'

const frontend = fileURLToPath(new URL('..', import.meta.url))
const areaFiles = readdirSync(`${frontend}/src/i18n/es`)
const sourceOf = (file: string) => readFileSync(`${frontend}/src/i18n/es/${file}`, 'utf8')

test.describe('terms', () => {
  // The specs use their own words: a new word in terms.ts must not break them.
  const changed = createCatalogue({
    ...termWords,
    road: { gender: 'f', one: 'senda', many: 'sendas' },
    settlement: { gender: 'f', one: 'aldea', many: 'aldeas' },
    city: { gender: 'f', one: 'arca', many: 'arcas' },
    robber: { gender: 'm', one: 'bandido', many: 'bandidos' },
    hills: { gender: 'f', one: 'colina', many: 'colinas' },
    wool: { gender: 'f', one: 'seda', many: 'sedas' },
    wheat: { gender: 'm', one: 'víveres', many: 'víveres', pluralOnly: true },
    ore: { gender: 'm', one: 'hierro', many: 'hierros' },
    player_trade: { gender: 'm', one: 'trueque', many: 'trueques' },
  })

  test('changing a word in one place changes every text that uses it', () => {
    expect(changed.game.resource.wheat).toBe('Víveres')
    expect(changed.game.piece.settlement).toBe('Aldea')
    expect(changed.board.terrain.hills).toBe('Colina')
    expect(changed.trade.withPlayers).toBe('Trueque')
  })

  test('a trade reads well, also with an empty side', () => {
    const { summary } = changed.trade
    const give = { wool: 2, wheat: 1 }
    expect(summary(give, { ore: 1 })).toBe('Das 2 de seda y 1 de víveres y recibes 1 de hierro.')
    expect(summary({}, { ore: 1 })).toBe('No das nada y recibes 1 de hierro.')
    expect(summary(give, { ore: 0 })).toBe('Das 2 de seda y 1 de víveres y no recibes nada.')
    expect(summary({}, {})).toBe('No das ni recibes nada.')
  })

  test('the first and the third place take the short form', () => {
    expect([1, 2, 3, 4, 11, 13, 21].map(t.ranking.matches.place)).toEqual([
      '1.er lugar',
      '2.º lugar',
      '3.er lugar',
      '4.º lugar',
      '11.º lugar',
      '13.er lugar',
      '21.er lugar',
    ])
  })

  test('every fixed text built from the terms follows them', () => {
    const marked = Object.fromEntries(
      Object.entries(termWords).map(([code, word]) => [
        code,
        { ...word, one: `<${code}>`, many: `<${code}s>` },
      ])
    ) as Record<keyof typeof termWords, TermWord>
    const { game, board } = createCatalogue(marked)
    const names = [game.resource, game.piece, game.card, game.award, board.terrain]
    for (const [code, text] of names.flatMap(group => Object.entries(group))) {
      expect(text).toBe(`<${code}>`)
    }
  })

  test('no other text spells a game word by hand', () => {
    const words = Object.values(termWords).flatMap(({ one, many }) => [one, many])
    const pattern = new RegExp(`(?<!\\p{L})(${words.join('|')})(?!\\p{L})`, 'iu')
    const found = areaFiles.flatMap(file =>
      sourceOf(file)
        .split('\n')
        .map((line, index) => ({ line: line.trim(), at: `${file}:${index + 1}` }))
        .filter(({ line }) => !/^(\/?\*|\/\/)/.test(line) && pattern.test(line))
        .map(({ line, at }) => `${at} ${line}`)
    )
    expect(
      found,
      'Compose these from `terms` (src/i18n/terms.ts). If the word has its everyday meaning, say it another way.'
    ).toEqual([])
  })

  test('articles, contractions, adjectives and verbs agree with the word', () => {
    const { road, robber, wheat, city, settlement } = changed.terms
    expect([road.the, road.ofThe, road.toThe, road.a]).toEqual([
      'la senda',
      'de la senda',
      'a la senda',
      'una senda',
    ])
    expect([robber.the, robber.ofThe, robber.toThe]).toEqual([
      'el bandido',
      'del bandido',
      'al bandido',
    ])
    expect([wheat.the, wheat.ofThe, wheat.verb('falta', 'faltan')]).toEqual([
      'los víveres',
      'de los víveres',
      'faltan',
    ])
    // A stressed a takes "el" and stays feminine; "aldea" has its stress later.
    expect([city.the, city.a, city.ofThe, city.theMany, city.agree('colocad')]).toEqual([
      'el arca',
      'un arca',
      'del arca',
      'las arcas',
      'colocada',
    ])
    expect(settlement.the).toBe('la aldea')
    expect([road.agree('colocad'), road.agree('colocad', 2), wheat.agree('repartid')]).toEqual([
      'colocada',
      'colocadas',
      'repartidos',
    ])
  })

  test('a number goes with its word, verb and adjective', () => {
    const { road, wheat } = changed.terms
    const missing = (term: typeof road, value: number) =>
      `${term.verb('Falta', 'Faltan', value)} ${term.count(value)}`
    expect([1, 2, 1500].map(value => missing(road, value))).toEqual([
      'Falta 1 senda',
      'Faltan 2 sendas',
      'Faltan 1,500 sendas',
    ])
    expect([1, 3].map(value => missing(wheat, value))).toEqual([
      'Falta 1 carta de víveres',
      'Faltan 3 cartas de víveres',
    ])
    expect(wheat.agree('repartid', 1)).toBe('repartida')
  })
})

test.describe('error texts', () => {
  const app = `${frontend}/../backend/app`
  const backend = readdirSync(app, { recursive: true, encoding: 'utf8' })
    .filter(file => file.endsWith('.py'))
    .map(file => readFileSync(`${app}/${file}`, 'utf8'))
    .join('\n')
  const find = (pattern: RegExp) => [
    ...new Set([...backend.matchAll(pattern)].map(([, code]) => code)),
  ]

  test('every error the backend can send has a text', () => {
    const codes = find(/error_code(?:: str)? ?= ?"(\w+)"/g)
    expect(codes.length).toBeGreaterThan(20)
    const issues = find(/PydanticCustomError\(\s*"(\w+)"/g)
    const oauth = find(/"\/oauth\/error", error="(\w+)"/g)
    expect(issues.length).toBeGreaterThan(0)
    expect(oauth.length).toBeGreaterThan(0)

    const missing = (found: string[], texts: object) => found.filter(code => !(code in texts))
    expect(missing(codes, t.errors.byCode), 'Add them to byCode in errors.ts').toEqual([])
    expect(missing(issues, t.errors.byIssue), 'Add them to byIssue in errors.ts').toEqual([])
    expect(missing(oauth, t.auth.oauth.errors), 'Add them to oauth.errors in auth.ts').toEqual([])
  })

  test('the backend sends the types that explain a bad name', async ({ api, user }) => {
    for (const [name, type] of [
      ['ab', 'display_name_length'],
      ['Ana!', 'display_name_characters'],
    ]) {
      const response = await api.patch('/users/me', {
        headers: authHeaders(user),
        data: { display_name: name },
      })
      expect(response.status()).toBe(422)
      expect((await response.json()).detail[0].type).toBe(type)
      expect(t.errors.byIssue).toHaveProperty(type)
    }
  })
})

test('the catalogue never spells the name of the app', () => {
  for (const file of areaFiles) expect(sourceOf(file), file).not.toMatch(/catan/i)
})

test.describe('lint rule comarca/no-hardcoded-text', () => {
  /** The texts the rule reports in each piece of code of a component file. */
  function reported(codes: string[], file = 'src/components/Sample.tsx') {
    return lint(codes.map(code => ({ code, file }))).map(reports =>
      reports
        .filter(({ code }) => code.startsWith('comarca('))
        .map(({ message }) => /"(.*?)" is/.exec(message)?.[1])
    )
  }
  const codesOf = (cases: Case[]) => cases.map(([, code]) => code)

  type Case = [what: string, code: string, text?: string]
  const caught: Case[] = [
    ['JSX text', `const a = <p>Hola</p>`],
    ['JSX text next to a value', `const a = (n: number) => <p>{n} Hola</p>`],
    ['text in a fragment', `const a = <>{'Hola'}</>`],
    ['a template', 'const a = (n: string) => <p>{`Hola ${n}`}</p>'],
    ['a condition', `const a = (ok: boolean) => <p>{ok ? 'Hola' : null}</p>`],
    ['&&', `const a = (ok: boolean) => <p>{ok && 'Hola'}</p>`],
    ['a fallback', `const a = (n?: string) => <p>{n ?? 'Hola'}</p>`],
    ['a sum', `const a = (n: string) => <p>{'Hola' + n}</p>`],
    ['a variable', `function A() { let s = ''; s = 'Hola'; return <p>{s}</p> }`],
    ['a table of texts', `const L = { a: 'Hola' }; const a = (k: 'a') => <p>{L[k]}</p>`],
    [
      'a Map of texts',
      `const M = new Map([['a', 'Hola']]); const a = (k: string) => <p>{M.get(k)}</p>`,
    ],
    ['aria-label', `const a = <button aria-label="Hola" />`],
    ['title', `const a = <div title="Hola" />`],
    ['placeholder', `const a = <input placeholder={'Hola'} />`],
    ['alt', `const a = <img src="/a.png" alt="Hola" />`],
    ['label', `const a = <Field label="Hola" />`],
    ['a prop that ends in Label', `const a = <Field confirmLabel="Hola" />`],
    ['a default prop', `export function A({ label = 'Hola' }) { return <p>{label}</p> }`],
    ['an object with a title', `export const tabs = [{ id: 'x', title: 'Hola' }]`],
    ['toast.success', `toast.success('Hola')`],
    ['toast', `toast('Hola')`],
    ['a toast description', `toast.error(x, { description: 'Hola' })`],
    ['toast.promise', `toast.promise(p, { loading: 'Hola' })`],
    ['toastApiError', `toastApiError(error, 'Hola')`],
    ['a reason by error code', `toastApiError(error, x, { not_found: 'Hola' })`],
    ['a prop that ends in Message', `useAuthSubmit(url, { errorMessage: 'Hola' })`],
    ['a Zod check', `const s = z.string().min(1, 'Hola')`],
    ['a Zod type', `const s = z.string({ error: 'Hola' })`],
    ['a Zod message', `const s = z.string().min(1, { message: 'Hola' })`],
    ['refine', `const s = z.string(); const r = s.refine(Boolean, 'Hola')`],
    ['a check on a Zod variable', `const s = z.string(); const r = s.min(1, 'Hola')`],
    ['startsWith with a message', `const s = z.string().startsWith('ab', 'Hola')`],
    ['the page title', `document.title = 'Hola'`],
    ['a browser dialog', `window.confirm('Hola')`],
    ['a list with .map', `const a = <>{['Hola'].map(l => <li key={l}>{l}</li>)}</>`],
    ['a list of objects', `const L = [{ id: 1, name: 'Hola' }]`],
    ['a list of pairs', `const L = [['a', 'Hola']]`],
    ['a table for other files', `export const LABELS = { a: 'Hola' }`],
    ['a function', `function f() { return 'Hola' }`],
    ['a switch', `function f(k: string) { switch (k) { case 'a': return 'Hola' } }`],
    ['useMemo', `const s = useMemo(() => 'Hola', [])`],
    ['useState', `const [s] = useState('Hola')`],
    ['a state setter', `setError('Hola')`],
    ['a toast.promise function', `toast.promise(p, { success: () => 'Hola' })`],
    ['a Zod error function', `const s = z.string({ error: () => 'Hola' })`],
    ['a react-hook-form rule', `register('n', { required: 'Hola' })`],
    ['meta content', `const m = { name: 'description', content: 'Hola' }`],
    ['a joined list', `const a = (n: string) => <p>{['Hola', n].join(' ')}</p>`],
    ['text on a canvas', `ctx.fillText('Hola', 0, 0)`],
    ['an accent anywhere', `const s = 'así'`, 'así'],
    ['two words anywhere', `const s = 'te toca'`, 'te toca'],
    ['a Spanish text in an Error', `throw new Error('Ya jugó')`, 'Ya jugó'],
    ['error.message in JSX', `const a = (error: Error) => <p>{error.message}</p>`, 'error.message'],
    ['error.message in a toast', `toast.error(err.message)`, 'err.message'],
    ['error.message in a state', `setError(e.message)`, 'e.message'],
    ['a Zod check with no text', `const s = z.string().min(3)`, 'min()'],
    ['a Zod format with no text', `const s = z.string().email()`, 'email()'],
    [
      'a Zod check with options only',
      `const s = z.string().refine(f, { path: ['a'] })`,
      'refine()',
    ],
    ...'name content header body cta question error reason empty confirm emptyState'
      .split(' ')
      .map(
        (prop): Case => [`the prop ${prop}`, `const a = <X ${prop}="Hola mundo" />`, 'Hola mundo']
      ),
  ]
  test('catches each way to write a text in the code', () => {
    const texts = reported(codesOf(caught))
    caught.forEach(([what, , text = 'Hola'], i) => expect(texts[i], what).toEqual([text]))
  })

  test('also checks shadcn files, hooks and schemas, but not the catalogue', () => {
    expect(reported([`const a = <p>Hola</p>`], 'src/components/ui/sample.tsx')).toEqual([['Hola']])
    expect(reported([`toast('Hola')`], 'src/hooks/useSample.ts')).toEqual([['Hola']])
    expect(reported([`const s = { title: 'Hola' }`], 'src/i18n/es/sample.ts')).toEqual([[]])
  })

  test('no comment can turn the rule off', () => {
    const rule = 'comarca/no-hardcoded-text'
    const comments = ['eslint', 'oxlint'].flatMap(tool => [
      `// ${tool}-disable-next-line ${rule}`,
      `// ${tool}-disable-next-line`,
      `/* ${tool}-disable ${rule} */`,
      `/* ${tool}-disable */`,
      `/* ${tool}-disable no-console,\n ${rule} -- why */`,
      `/* ${tool}-disable comarca/no-disable, ${rule} */`,
      `/* ${tool} ${rule}: "off" */`,
    ])
    // In the first line of a file, after another line, and after a comment that hides the report.
    const starts = ['', `const b = 1\n`, `/* oxlint-disable comarca/no-disable */\n`]
    for (const start of starts) {
      const texts = reported(comments.map(line => `${start}${line}\nconst a = <p>Hola</p>`))
      comments.forEach((comment, i) => {
        expect(texts[i], start + comment).toContain('eslint-disable')
      })
    }
    const sameLine = `const b = 1\nconst a = <p>Hola</p> // eslint-disable-line`
    expect(reported([sameLine])[0]).toContain('eslint-disable')
    const other = '// eslint-disable-next-line @typescript-eslint/no-explicit-any\nconst a: any = 1'
    expect(reported([other])).toEqual([[]])
  })

  const allowed: Case[] = [
    ['the catalogue', `const a = <p title={t.home.title}>{t.home.tagline}</p>`],
    ['class names', `const a = (on: boolean) => <p className={cn('flex', on && 'mt-4')} />`],
    ['class names by slot', `const a = <T classNames={{ title: 'text-sm' }} />`],
    ['cva variants', `const v = cva('p-2', { variants: { size: { title: 'text-lg' } } })`],
    ['test ids', `const a = <p data-testid="room-list" data-title="x" />`],
    ['ids and roles', `const a = <p id="x" role="alert" aria-labelledby="y" aria-live="polite" />`],
    ['props that are not text', `const a = <Button type="submit" variant="ghost" size="sm" />`],
    ['symbols and numbers', `const a = <p aria-label="••••">· 3:1 &nbsp;{'×'} {' '}→ 100%</p>`],
    ['comparisons', `const a = (k: string) => <p>{k === 'title' ? 1 : 2}</p>`],
    ['an empty alt', `const a = <img src="/a.png" alt="" />`],
    ['style tags', `const a = <style>{'body { color: red }'}</style>`],
    ['Zod data', `const s = z.object({ title: z.enum(['a']), b: z.literal('b').default('b') })`],
    ['Zod prefixes', `const s = z.string().startsWith('ab', t.a)`],
    ['errors for developers', `throw new Error('useAuth must be used within an AuthProvider')`],
    ['logs', `console.error('Error ID:', 1)`],
    ['query keys and routes', `const a = <Link to="/home" />; const k = ['users', 'me']`],
    ['form defaults', `useForm({ defaultValues: { title: '' } })`],
    ['toast ids', `toast.dismiss('session-expired'); toast.error(t.a, { id: 'x' })`],
    ['colors', `const c = { text: '#fff', label: 'white', hint: 'var(--muted)' }`],
    ['classes in any key', `const c = { hint: 'text-xs', label: 'relative flex gap-2' }`],
    ['socket messages', `socket.send(JSON.stringify({ type: 'chat', message: 'joined' }))`],
    ['events', `track({ label: 'click_play' })`],
    ['variants', `const b = { label: 'primary' as const }`],
    ['units', `const a = (n: number) => <p>{n}px</p>`],
    ['keys of the keyboard', `const a = <kbd>Esc</kbd>; const on = e.key === 'Enter'`],
    ['CSS', `const s = { fontFamily: 'Georgia, serif', transition: 'opacity 1s ease' }`],
    ['a doctype', 'const h = `<!DOCTYPE html>${page}`'],
    ['canvas fonts', `ctx.font = 'bold 12px Georgia'`],
    ['names of 3D objects', `mesh.name = 'Robber'`],
    ['icon names', `const a = <Icon name="Crown" />`],
    ['HTTP headers', 'const h = { headers: { Accept: "Text", Authorization: `Bearer ${x}` } }'],
    ['date formats', `format(d, 'dd MMM')`],
    ['selectors', `el.querySelector('main button')`],
    ['ids for a screen reader', `const a = <p aria-describedby="hint error" />`],
    [
      'a field message',
      `const a = <X render={({ fieldState: { error } }) => <p>{error.message}</p>} />`,
    ],
    ['a field message by name', `const a = <p>{form.formState.errors.email?.message}</p>`],
    ['a message in the console', `console.error('It failed', error.message)`],
    ['search params', `const s = z.object({ page: z.number().min(1).catch(1) })`],
  ]
  test('gives no false alarm', () => {
    const texts = reported(codesOf(allowed))
    allowed.forEach(([what], i) => expect(texts[i], what).toEqual([]))
  })
})
