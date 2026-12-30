const CODE_LENGTH = 12

/** Without what people put between the letters. The server does the same. */
const plain = (typed: string) => typed.replace(/[^\p{L}\p{N}]/gu, '').toUpperCase()

export const isWholeCode = (typed: string) => plain(typed).length === CODE_LENGTH

/** Three groups of four: easier to read aloud and to compare. */
export const showCode = (code: string) => (plain(code).match(/.{1,4}/g) ?? []).join(' ')
