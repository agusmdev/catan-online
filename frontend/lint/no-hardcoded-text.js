/**
 * comarca/no-hardcoded-text: every text a player reads lives in src/i18n/.
 *
 * Two nets, from strict to loose:
 *
 * 1. Places a player reads for sure (JSX, aria-label, title, toasts, Zod
 *    messages): any word is reported, also through the variables, tables and
 *    conditions of the same file.
 * 2. Every other string of the file: reported when it looks like text, that is,
 *    a Spanish letter or sign, two words in a row, or a first word such as
 *    "Hola". Class names, CSS, keys, comparisons, logs and Errors are skipped.
 *
 * It also reports `error.message` on screen (English, for developers) and Zod
 * checks with no message. e2e/i18n.spec.ts has the cases it must catch and allow.
 */

const RULE = 'comarca/no-hardcoded-text'

// ---- What looks like text ---------------------------------------------------

const hasLetters = text => /\p{L}/u.test(text)
const hasSpanish = text => /[áéíóúüñ¿¡]/i.test(text)
// "Hola", "Casilla 3", "Listo."
const startsLikeText = text => /^[\s"'«(]*\p{Lu}\p{Ll}+(?=$|[\s.,:;!?…)])/u.test(text)
// Two words in a row, one of them with three letters or more.
const hasTwoWords = text =>
  [
    ...text.matchAll(
      /(?<![\p{L}\p{N}_#./:-])(\p{L}+)[,.;:!?…)"»]*\s+[¿¡("«]*(?=(\p{L}+)(?![\p{L}\p{N}_/=(-]))/gu
    ),
  ].some(([, first, second]) => first.length > 2 || second.length > 2)

// '#fff', 'var(--x)', 'click_play', 'text-xs', 'md:flex'
const isCode = text =>
  /^(#[\da-f]{3,8}|[a-z-]+\(.*\)|[a-z\d]+([_:-][a-z\d.]+)+)$/i.test(text) && !hasSpanish(text)
const SINGLE_CLASSES = new Set(
  'absolute antialiased block blur border capitalize container contents fixed flex grid group grow hidden inline invisible isolate italic lowercase outline peer relative resize ring rounded shadow shrink static sticky table transform transition truncate underline uppercase visible'.split(
    ' '
  )
)
// 'relative flex gap-2 md:hidden'
const isClassList = text =>
  !hasSpanish(text) &&
  text
    .trim()
    .split(/\s+/)
    .every(
      word => SINGLE_CLASSES.has(word) || /^[!-]?[a-z@*[][^\sA-Z,]*[-:[][^\s,]*[^\s,:]$/.test(word)
    )
// 'dd MMM yyyy'
const isDateFormat = text =>
  text
    .split(/[\s,./:-]+/)
    .every(word => /^(d{1,4}|M{1,4}|y{1,4}|E{1,4}|[Hhms]{1,2}|a|P+|p+)$/.test(word))
// CSS, a shader, a doctype or other code in a string.
const isSource = text =>
  /^<!doctype /i.test(text) || (/[{}]/.test(text) && /[;:]/.test(text) && !hasSpanish(text))
const KEYBOARD =
  /^(Enter|Esc|Escape|Tab|Space|Backspace|Delete|Insert|Home|End|Shift|Control|Ctrl|Alt|Meta|Spacebar)$/

const looksLikeProse = text =>
  hasSpanish(text) ||
  (hasTwoWords(text) && !isClassList(text) && !isDateFormat(text) && !isSource(text))
const looksLikeText = text =>
  looksLikeProse(text) || (startsLikeText(text) && !KEYBOARD.test(text) && !isSource(text))

/** How much a string must look like text to be reported, by where it is. */
const ANY = hasLetters
const WORD = text => hasLetters(text) && !isCode(text)
const TEXT = looksLikeText
const PROSE = looksLikeProse

// ---- Where text is, and where it is not --------------------------------------

// JSX attributes and props whose value a player reads: title, aria-label, confirmLabel.
const TEXT_NAMES =
  /^(aria-(label|description|placeholder|roledescription|valuetext)|alt|(title|label|placeholder|description|message|caption|tooltip|hint|heading|subtitle|text)|\w+(Alt|AriaLabel|Title|Label|Placeholder|Description|Message|Caption|Tooltip|Hint|Heading|Subtitle|Text))$/
// Props that often hold a code in upper case: <Icon name="Crown" />.
const NAME_PROPS = /^(name|icon|as|component)$/
// Props that hold data for the browser, even with spaces.
const DATA_PROPS =
  /^(id|key|href|src|srcSet|sizes|rel|target|role|type|method|d|points|viewBox|preserveAspectRatio|allow|sandbox|autoComplete|htmlFor|headers|accept|media|pattern|aria-(labelledby|describedby|controls|owns|details|flowto|activedescendant)|data-.+)$/
// Keys and variables that hold data: CSS, HTTP headers, ids.
const DATA_KEYS =
  /^(id|key|code|queryKey|mutationKey|displayName|[hH]eaders|Authorization|Accept|css|glsl|\w*(Shader|Selector)|display|filter|transform|cursor|overflow|easing?|willChange|(font|border|background|outline|transition|animation|boxShadow|textShadow|grid|flex|clipPath|mask)([A-Z]\w*)?)$/
const CLASS_NAMES = /class|styles?$|variants?$/i
const CLASS_HELPERS = /^(cn|cva|clsx|twMerge)$/
// Calls whose strings only developers or the browser read.
const DEVELOPER_CALLS =
  /^(console|logger|log|invariant|assert|Sentry|performance|Symbol|createContext)$/
const DATA_METHODS =
  /^(querySelector(All)?|matches|closest|matchMedia|getContext|(add|remove)EventListener|[gs]etItem|[gs]etAttribute|get|has|delete|append|includes|startsWith|endsWith|indexOf|split|replace(All)?|track|supports)$/
// Elements whose content is a key or code, the same in every language.
const CODE_ELEMENTS = /^(kbd|code|samp)$/
const RAW_ELEMENTS = /^(style|script)$/
const UNITS = /^(px|ms|km|fps|[kKMG]B|x)$/

const TOAST_STATES = /^(loading|success|error)$/
// Methods of `toast` that take an id, not a text.
const TOAST_DATA = /^(dismiss|getHistory|getToasts)$/
// setError('…'), setMessage(error.message)
const SETTER = /^set[A-Z]/

// Zod methods whose strings are data. For the second group only the first argument is.
const ZOD_DATA = /^(literal|default|prefault|catch|brand|describe|meta|enum|templateLiteral)$/
const ZOD_DATA_FIRST = /^(startsWith|endsWith|includes|discriminatedUnion)$/
// Zod checks a form can fail, by the position of their message.
const ZOD_CHECKS = [
  /^(email|url|httpUrl|uuid|guid|cuid2?|ulid|nanoid|emoji|base64|jwt|ipv[46]|int|positive|negative|nonnegative|nonpositive|finite|safe|nonempty)$/,
  /^(min|max|length|size|gte?|lte?|multipleOf|step|regex|includes|startsWith|endsWith|refine)$/,
]

// ---- Helpers -----------------------------------------------------------------

const nameOf = node => {
  if (!node) return ''
  if (node.type === 'Identifier' || node.type === 'JSXIdentifier') return node.name
  if (node.type === 'JSXNamespacedName') return `${node.namespace.name}:${node.name.name}`
  if (node.type === 'Literal') return String(node.value)
  return ''
}

/** `x`, `x!`, `x as T`, `x?.y` -> the expression itself. */
const unwrap = node => {
  while (
    node &&
    (/^TS(As|Satisfies|NonNull)Expression$/.test(node.type) || node.type === 'ChainExpression')
  ) {
    node = node.expression
  }
  return node
}

const textOf = node =>
  node.type === 'TemplateLiteral'
    ? // The placeholder keeps the words around a value apart.
      node.quasis.map(quasi => quasi.value.cooked ?? '').join('\u0000')
    : node.value

const childElement = node => nameOf(node.parent.openingElement?.name)

const rule = {
  meta: {
    type: 'problem',
    docs: { description: 'Text a player reads comes from the catalogue in src/i18n/.' },
    messages: {
      hardcoded:
        'Text "{{text}}" is written in the code. Put it in the catalogue (src/i18n/es/<area>.ts) and use it as t.<area>.<name>. If no player reads it, see "Texts" in frontend/AGENTS.md.',
      errorMessage:
        '"{{text}}" is in English, for developers. Show getErrorMessage(error) or toastApiError(error, title) from @/lib/error-handler.',
      zodMessage:
        '"{{text}}" is a check with no text. Add one from the catalogue: .min(3, t.<area>.<name>).',
    },
    schema: [
      {
        type: 'object',
        properties: {
          allow: { type: 'array', items: { type: 'string' } },
          zodMessages: { type: 'boolean' },
        },
        additionalProperties: false,
      },
    ],
  },
  create(context) {
    const { sourceCode } = context
    const { allow = [], zodMessages = true } = context.options[0] ?? {}
    const reported = new Set()

    function report(node, messageId, text) {
      if (reported.has(node)) return
      reported.add(node)
      const short = text.replaceAll('\u0000', ' ').trim().replace(/\s+/g, ' ')
      context.report({
        node,
        messageId,
        data: { text: short.length > 40 ? `${short.slice(0, 40)}…` : short },
      })
    }

    function reportText(node, isText) {
      const text = textOf(node)
      if (!allow.includes(text) && isText(text)) report(node, 'hardcoded', text)
    }

    function variableOf(node) {
      for (let scope = sourceCode.getScope(node); scope; scope = scope.upper) {
        const variable = scope.set.get(node.name)
        if (variable) return variable
      }
      return undefined
    }

    /** The values this file gives to a variable: `let x = 'a'`, `x = 'b'`, `({ x = 'c' })`. */
    function valuesOf(node) {
      const variable = variableOf(node)
      if (!variable) return []
      const values = []
      for (const { type, node: definition } of variable.defs) {
        if (type === 'Variable' && definition.id.type === 'Identifier' && definition.init) {
          values.push(definition.init)
        }
      }
      for (const { identifier } of variable.references) {
        const { parent } = identifier
        const assigned =
          (parent.type === 'AssignmentExpression' || parent.type === 'AssignmentPattern') &&
          parent.left === identifier
        if (assigned) values.push(parent.right)
      }
      return values
    }

    /** Reports every fixed text that `node` can evaluate to. `seen` stops loops between variables. */
    function check(node, isText, seen = new Set()) {
      node = unwrap(node)
      if (!node || seen.has(node)) return
      seen.add(node)
      const next = child => check(child, isText, seen)
      switch (node.type) {
        case 'Literal':
          if (typeof node.value === 'string') reportText(node, isText)
          break
        case 'TemplateLiteral':
          reportText(node, isText)
          node.expressions.forEach(next)
          break
        case 'ConditionalExpression':
          next(node.consequent)
          next(node.alternate)
          break
        case 'LogicalExpression':
          if (node.operator !== '&&') next(node.left)
          next(node.right)
          break
        case 'BinaryExpression':
          if (node.operator === '+') {
            next(node.left)
            next(node.right)
          }
          break
        case 'AssignmentPattern':
          next(node.right)
          break
        case 'ArrayExpression':
          node.elements.forEach(next)
          break
        case 'JSXExpressionContainer':
          next(node.expression)
          break
        case 'Identifier':
          valuesOf(node).forEach(next)
          break
        case 'MemberExpression':
          if (isErrorMessage(node)) report(node, 'errorMessage', sourceCode.getText(node))
          else checkLookup(node, next)
          break
        case 'CallExpression':
          if (nameOf(node.callee) === 'String') node.arguments.forEach(next)
          else checkMapGet(node, next)
          break
      }
    }

    /** LABELS[code] or LABELS.wood, where this file defines LABELS. */
    function checkLookup(node, next) {
      if (node.object.type !== 'Identifier') return
      const key = node.computed ? null : nameOf(node.property)
      for (const value of valuesOf(node.object).map(unwrap)) {
        if (value.type === 'ArrayExpression') next(value)
        if (value.type !== 'ObjectExpression') continue
        for (const property of value.properties) {
          if (property.type !== 'Property') continue
          if (key === null || nameOf(property.key) === key) next(property.value)
        }
      }
    }

    /** LABELS.get(code), where this file defines LABELS = new Map([['wood', '…']]). */
    function checkMapGet({ callee }, next) {
      if (callee.type !== 'MemberExpression' || nameOf(callee.property) !== 'get') return
      if (callee.object.type !== 'Identifier') return
      for (const value of valuesOf(callee.object)) {
        if (value.type !== 'NewExpression' || nameOf(value.callee) !== 'Map') continue
        const entries = value.arguments[0]
        if (entries?.type !== 'ArrayExpression') continue
        entries.elements.forEach(entry => next(entry?.elements?.[1]))
      }
    }

    /**
     * error.message, (e as Error).message, query.error.message. Not the message of
     * a form field, which is the catalogue text of its Zod check.
     */
    function isErrorMessage(node) {
      if (node.computed || !/^(message|detail)$/.test(nameOf(node.property))) return false
      const object = unwrap(node.object)
      if (object.type === 'MemberExpression') {
        return (
          /error$/i.test(nameOf(object.property)) &&
          !/^(fieldState|errors)$/.test(nameOf(object.object))
        )
      }
      if (object.type !== 'Identifier' || !/^(e|err|ex|\w*error)$/i.test(object.name)) return false
      const definition = variableOf(object)?.defs[0]
      return !(
        definition && /\b(fieldState|useFormField|getFieldState)\b/.test(bindingOf(definition))
      )
    }

    /** The code that gives a variable its value: a declaration or the function's parameters. */
    const bindingOf = ({ type, node }) =>
      type === 'Parameter'
        ? node.params.map(param => sourceCode.getText(param)).join()
        : type === 'Variable'
          ? sourceCode.getText(node)
          : ''

    /** True for `z.string().min(1)` and for `base.min(1)` when `base` is built from `z`. */
    function isZod(node, seen = new Set()) {
      if (!node || seen.has(node)) return false
      seen.add(node)
      if (node.type === 'CallExpression') return isZod(node.callee, seen)
      if (node.type === 'MemberExpression') return isZod(node.object, seen)
      if (node.type !== 'Identifier') return false
      return node.name === 'z' || valuesOf(node).some(value => isZod(value, seen))
    }

    /** { loading: 'Guardando…' } in toast.promise, { error: 'No válido' } in a Zod check. */
    function checkKeys(node, keys) {
      if (node?.type !== 'ObjectExpression') return
      for (const property of node.properties) {
        if (property.type === 'Property' && keys.test(nameOf(property.key))) {
          check(property.value, WORD)
        }
      }
    }

    /** Zod's own messages are in English. */
    function checkZodMessage(node, method) {
      const position = ZOD_CHECKS.findIndex(names => names.test(method))
      if (!zodMessages || position === -1) return
      const message = node.arguments[position]
      const given =
        message &&
        (message.type !== 'ObjectExpression' ||
          message.properties.some(
            property =>
              property.type !== 'Property' || /^(message|error)$/.test(nameOf(property.key))
          ))
      if (given) return
      // `.catch(value)` and the search params of a page never show a message.
      for (let parent = node.parent; parent; parent = parent.parent) {
        if (parent.type === 'MemberExpression' && nameOf(parent.property) === 'catch') return
        if (parent.type === 'Property' && nameOf(parent.key) === 'validateSearch') return
      }
      report(node.callee.property, 'zodMessage', `${method}()`)
    }

    /** True for a string that only code, CSS or developers read. */
    function isData(node) {
      let child = node
      for (let { parent } = node; parent; child = parent, parent = parent.parent) {
        switch (parent.type) {
          case 'ImportDeclaration':
          case 'ExportNamedDeclaration':
          case 'ExportAllDeclaration':
          case 'ImportExpression':
          case 'TSLiteralType':
          case 'TaggedTemplateExpression':
            return child === parent.source || parent.type.startsWith('T')
          case 'ExpressionStatement':
            return Boolean(parent.directive)
          case 'BinaryExpression':
            if (parent.operator !== '+') return true
            break
          case 'SwitchCase':
            return child === parent.test
          case 'MemberExpression':
            if (child === parent.property) return true
            break
          case 'JSXAttribute': {
            const name = nameOf(parent.name)
            return DATA_PROPS.test(name) || CLASS_NAMES.test(name)
          }
          case 'Property':
          case 'PropertyDefinition': {
            if (child === parent.key) return true
            const name = nameOf(parent.key)
            if (DATA_KEYS.test(name) || CLASS_NAMES.test(name)) return true
            break
          }
          case 'VariableDeclarator': {
            const name = nameOf(parent.id)
            return DATA_KEYS.test(name) || CLASS_NAMES.test(name)
          }
          case 'AssignmentExpression': {
            const { left } = parent
            const name = nameOf(left.type === 'MemberExpression' ? left.property : left)
            // mesh.name = 'Robber'
            return DATA_KEYS.test(name) || CLASS_NAMES.test(name) || name === 'name'
          }
          case 'NewExpression':
            // Players never see an Error's message, but Spanish there says someone means to show it.
            if (/Error$/.test(nameOf(parent.callee))) return !hasSpanish(textOf(node))
            break
          case 'CallExpression': {
            const { callee } = parent
            if (child === callee) break
            const isMember = callee.type === 'MemberExpression'
            const method = nameOf(isMember ? callee.property : callee)
            const owner = isMember ? nameOf(callee.object) : method
            if (DEVELOPER_CALLS.test(owner) || CLASS_HELPERS.test(method)) return true
            if (owner === 'toast' && TOAST_DATA.test(method)) return true
            if (isMember && DATA_METHODS.test(method) && child === parent.arguments[0]) return true
            if (isMember && ZOD_DATA.test(method) && isZod(callee.object)) return true
            break
          }
          case 'JSXElement':
            return RAW_ELEMENTS.test(nameOf(parent.openingElement.name))
          case 'BlockStatement':
          case 'JSXFragment':
            return false
        }
      }
      return false
    }

    /** The second net: any string of the file. */
    function checkAnywhere(node) {
      const attribute = node.parent.type === 'JSXAttribute' ? nameOf(node.parent.name) : ''
      const isText = NAME_PROPS.test(attribute) ? PROSE : TEXT
      if (isText(textOf(node)) && !isData(node)) reportText(node, isText)
    }

    return {
      JSXText(node) {
        const element = childElement(node)
        // oxlint leaves `&nbsp;` as it is written: its letters are no text.
        const text = node.value.replace(/&#?\w+;/g, ' ').trim()
        if (RAW_ELEMENTS.test(element) || UNITS.test(text) || /^\p{Lu}$/u.test(text)) return
        const isText = CODE_ELEMENTS.test(element) ? PROSE : ANY
        if (isText(text)) reportText(node, isText)
      },
      'JSXElement > JSXExpressionContainer, JSXFragment > JSXExpressionContainer'(node) {
        const element = childElement(node)
        if (!RAW_ELEMENTS.test(element)) check(node, CODE_ELEMENTS.test(element) ? PROSE : ANY)
      },
      JSXAttribute(node) {
        const name = nameOf(node.name)
        if (TEXT_NAMES.test(name)) check(node.value, WORD)
        else if (name === 'children') check(node.value, ANY)
      },
      Property(node) {
        if (!node.computed && TEXT_NAMES.test(nameOf(node.key)) && !isData(node.value)) {
          check(node.value, TEXT)
        }
      },
      Literal(node) {
        if (typeof node.value === 'string') checkAnywhere(node)
      },
      TemplateLiteral: checkAnywhere,
      CallExpression(node) {
        const { callee, arguments: args } = node
        const isMember = callee.type === 'MemberExpression'
        const method = isMember ? nameOf(callee.property) : nameOf(callee)
        const owner = isMember ? nameOf(callee.object) : method

        if (/^toast/.test(owner)) {
          if (TOAST_DATA.test(method)) return
          args.forEach(arg => check(arg, WORD))
          args.forEach(arg => checkKeys(arg, TEXT_NAMES))
          if (method === 'promise') args.forEach(arg => checkKeys(arg, TOAST_STATES))
          if (method === 'toastApiError') checkKeys(args[2], /./)
        } else if (/^(alert|confirm|prompt)$/.test(method) && (!isMember || owner === 'window')) {
          args.forEach(arg => check(arg, WORD))
        } else if (!isMember && SETTER.test(method)) {
          args.forEach(arg => check(arg, TEXT))
        } else if (isMember && (/^(refine|superRefine)$/.test(method) || isZod(callee.object))) {
          if (ZOD_DATA.test(method)) return
          checkZodMessage(node, method)
          const messages = ZOD_DATA_FIRST.test(method) ? args.slice(1) : args
          for (const arg of messages) {
            // An array is a list of values: z.enum(['a', 'b']).
            if (arg.type !== 'ArrayExpression') check(arg, WORD)
            // z.object({ error: … }) describes a field called "error".
            if (!/object$/i.test(method)) checkKeys(arg, /^error$/)
          }
        }
      },
      'AssignmentExpression[left.object.name="document"][left.property.name="title"]'(node) {
        check(node.right, WORD)
      },
    }
  },
}

/**
 * Reports comments that turn the rule off: they name it, or name no rule at all. The report
 * is on the line above the comment, or a comment could hide the report about itself.
 */
const DISABLE = /^\s*(?:eslint|oxlint)(-disable(?:-next-line|-line)?)?(?=\s|$)([^]*)$/
const noDisable = {
  meta: {
    type: 'problem',
    docs: { description: 'No comment turns comarca/no-hardcoded-text off.' },
    messages: {
      disabled: `"eslint-disable" is not allowed for ${RULE}. Put the text in src/i18n/es/<area>.ts. For another rule, name it in the comment. If no player reads the string, see "Texts" in frontend/AGENTS.md.`,
    },
    schema: [],
  },
  create(context) {
    const { sourceCode } = context
    return {
      Program() {
        for (const comment of sourceCode.getAllComments()) {
          const [, disable, rest] = DISABLE.exec(comment.value) ?? []
          if (rest === undefined) continue
          const rules = rest.split(/\s--\s/)[0].trim()
          if (!rules.includes('comarca/') && !(rules === '' && disable)) continue
          context.report({
            loc: { line: Math.max(comment.loc.start.line - 1, 1), column: 0 },
            messageId: 'disabled',
          })
        }
      },
    }
  },
}

export default {
  meta: { name: 'comarca', version: '1.0.0' },
  rules: { 'no-hardcoded-text': rule, 'no-disable': noDisable },
}
