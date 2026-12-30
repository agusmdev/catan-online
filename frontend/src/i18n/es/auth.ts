import { count } from '../format'

/** Sign in, sign up, sign out and sign-in with a provider. */
export const auth = {
  signIn: 'Iniciar sesión',
  signUp: 'Crear cuenta',
  signOut: 'Cerrar sesión',

  fields: {
    email: 'Correo electrónico',
    emailExample: 'nombre@ejemplo.com',
    password: 'Contraseña',
    confirmPassword: 'Confirma tu contraseña',
  },

  validation: {
    email: 'Escribe un correo válido',
    passwordRequired: 'Escribe tu contraseña',
    passwordTooShort: (min: number) =>
      `Usa al menos ${count(min, { one: 'carácter', other: 'caracteres' })}`,
    passwordTooLong: (max: number) =>
      `Usa como máximo ${count(max, { one: 'carácter', other: 'caracteres' })}`,
    passwordMismatch: 'Las contraseñas no coinciden',
  },

  login: {
    title: 'Inicia sesión',
    failed: 'No pudimos iniciar tu sesión',
    noAccount: '¿No tienes una cuenta?',
    /** Somebody who came from a page that needs a player, such as an invitation. */
    continueTitle: 'Dinos quién eres para seguir',
    forgot: '¿Olvidaste tu contraseña?',
    /** A guest who opens the sign-in page. */
    guestWarning: (name: string) =>
      `Ahora juegas sin cuenta, como ${name}. Si inicias sesión, pierdes ese nombre y sus partidas.`,
  },

  guest: {
    title: 'Juega sin cuenta',
    text: 'Sin correo ni contraseña. Entras al momento.',
    name: 'Tu nombre (opcional)',
    nameHint: 'Si lo dejas vacío, te ponemos uno.',
    changeAvatar: 'Elegir otro avatar',
    submit: 'Entrar sin cuenta',
  },

  register: {
    title: 'Crea tu cuenta',
    text: 'Entra con tu cuenta de Google. No necesitas otra contraseña.',
    /** Only on a server without Google. */
    off: 'Por ahora no se pueden crear cuentas. Puedes jugar sin una.',
    guestTitle: 'Conserva tus partidas',
    guestText: 'Tu nombre, tu avatar y tus partidas siguen contigo.',
    haveAccount: '¿Ya tienes una cuenta?',
  },

  /** Asking for a link to choose another password. */
  recover: {
    title: 'Recupera tu cuenta',
    text: 'Escribe el correo de tu cuenta y te enviamos un enlace para elegir otra contraseña.',
    submit: 'Enviar enlace',
    failed: 'No pudimos enviar el enlace',
    sentTitle: 'Revisa tu correo',
    /** The same for an address without an account: the page must not tell. */
    sentText: (email: string) =>
      `Si ${email} tiene una cuenta con contraseña, en unos minutos llega un enlace. Vale por una hora.`,
    sentHint:
      'Si no llega, busca en la carpeta de spam. Si siempre entras con Google, tu cuenta no tiene contraseña: usa ese botón al iniciar sesión.',
    another: 'Usar otro correo',
    offTitle: 'No podemos recuperar tu contraseña',
    offText:
      'Por ahora no enviamos correos, así que no hay forma de mandarte un enlace. Si tu sesión sigue abierta en otro dispositivo, juega desde ahí. Si no, crea otra cuenta con Google y un correo distinto.',
    back: 'Volver a iniciar sesión',
  },

  /** The page of the link to choose another password. */
  newPassword: {
    title: 'Elige otra contraseña',
    text: 'Al guardarla cerramos tu sesión en todos los dispositivos.',
    submit: 'Guardar contraseña',
    success: 'Cambiamos tu contraseña. Ya puedes iniciar sesión.',
    failed: 'No pudimos cambiar tu contraseña',
    askAgain: 'Pedir otro enlace',
  },

  /** The page of the link that confirms an address. */
  confirmEmail: {
    title: 'Confirma tu correo',
    text: (appName: string) =>
      `Confírmalo solo si la cuenta de ${appName} que nombra el mensaje es tuya.`,
    submit: 'Confirmar mi correo',
    failed: 'No pudimos confirmar tu correo',
    doneTitle: 'Tu correo está confirmado',
    doneText: 'Eso es todo. Ya puedes cerrar esta página o seguir jugando.',
    play: 'Ir a jugar',
  },

  /** A link without its last part, such as one that a mail program cut. */
  brokenLink: {
    title: 'Este enlace está incompleto',
    text: 'Ábrelo otra vez desde el correo, o copia la dirección completa que está al final del mensaje.',
  },

  /** A whole link that does not work: used, too old, or replaced by a newer one. */
  deadLink: {
    title: 'Este enlace ya no sirve',
    reset:
      'Ya lo usaste, venció o te enviamos otro después. Tu contraseña no cambió. Abre el correo más reciente o pide otro enlace.',
    confirm:
      'Ya lo usaste, venció o te enviamos otro después. En tu perfil ves si tu correo está confirmado, y desde ahí puedes pedir otro enlace.',
    profile: 'Ir a tu perfil',
  },

  oauth: {
    or: 'o',
    /** One of the texts that Google allows on its button. */
    google: 'Continuar con Google',
    signingIn: 'Iniciando tu sesión…',
    failedTitle: 'No pudimos iniciar tu sesión',
    backToSignIn: 'Volver a iniciar sesión',
    errorCode: 'Código del error:',
    unknownError: 'Algo salió mal al iniciar tu sesión. Intenta de nuevo.',
    /** By the code in /oauth/error?error=<code>, from the backend's OAuth callback. */
    errors: {
      access_denied: 'Cancelaste el inicio de sesión.',
      missing_code: 'Google no nos confirmó quién eres. Intenta de nuevo.',
      unsupported_provider: 'No puedes iniciar sesión con ese servicio.',
      inactive_user: 'Esta cuenta está desactivada. Entra con otra.',
      sign_in_expired:
        'El inicio de sesión tardó demasiado o empezó en otro navegador. Intenta de nuevo.',
      missing_session: 'No recibimos los datos de tu sesión. Intenta de nuevo.',
      provider_error: 'Google no respondió bien. Intenta de nuevo en unos minutos.',
    },
  },
}
