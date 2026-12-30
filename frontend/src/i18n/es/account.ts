/** The player's own account and profile. */
export const account = {
  loading: 'Cargando tu cuenta…',
  loadFailed: 'No pudimos cargar tu cuenta',
  save: 'Guardar',
  saveFailed: 'No pudimos guardar los cambios',

  /** By avatar key. */
  avatars: {
    lion: 'León',
    eagle: 'Águila',
    tower: 'Torre',
    wolf: 'Lobo',
    stag: 'Ciervo',
    boar: 'Jabalí',
    bear: 'Oso',
    griffin: 'Grifo',
    dragon: 'Dragón',
    horse: 'Caballo',
    ship: 'Barco',
    oak: 'Roble',
    fox: 'Zorro',
    owl: 'Búho',
    hare: 'Liebre',
    cat: 'Gata',
    badger: 'Tejón',
    frog: 'Rana',
    goose: 'Ganso',
    ram: 'Carnero',
  },

  fields: {
    name: 'Tu nombre',
    nameHint: 'De 3 a 20 caracteres. Así te ven los demás.',
    avatar: 'Tu avatar',
  },

  profile: {
    title: 'Tu perfil',
    /** The link in the header. */
    open: (name: string) => `Tu perfil, ${name}`,
    saved: 'Guardamos tu perfil',
  },

  email: {
    title: 'Correo',
    text: 'Con él inicias sesión. Los demás no lo ven.',
    /** For an account without a password. */
    textGoogle: 'Los demás no lo ven. Aunque lo cambies, sigues entrando con Google.',
    change: 'Cambiar correo',
    saved: 'Guardamos tu correo nuevo y cerramos tus otras sesiones',
    taken: 'Ya existe una cuenta con ese correo. Usa otro.',
  },

  /** Quiet: an address that is not confirmed keeps nobody from playing. */
  confirmEmail: {
    title: 'Confirma tu correo',
    text: (email: string) => `Abre el enlace que te enviamos a ${email}.`,
    why: 'Así sabemos que es tuyo.',
    whyGoogle: 'Así también puedes entrar con la cuenta de Google de ese correo.',
    spam: 'Si no lo ves, búscalo en la carpeta de spam.',
    again: 'Enviar otra vez',
    sent: 'Te enviamos otro correo',
    failed: 'No pudimos enviarte el correo',
    done: 'Tu correo está confirmado.',
    off: 'Tu correo está sin confirmar. Por ahora no enviamos correos, así que no hace falta que hagas nada.',
  },

  password: {
    title: 'Contraseña',
    text: 'Al cambiarla cerramos tu sesión en los demás dispositivos.',
    change: 'Cambiar contraseña',
    current: 'Tu contraseña actual',
    next: 'Contraseña nueva',
    repeat: 'Repite la contraseña nueva',
    save: 'Guardar contraseña',
    cancel: 'Cancelar',
    saved: 'Cambiamos tu contraseña y cerramos tus otras sesiones',
    failed: 'No pudimos cambiar tu contraseña',
  },

  /** An account without a password proves with Google who it is. */
  confirm: {
    title: 'Confirma que eres tú',
    text: 'Entra otra vez con la misma cuenta de Google y vuelve a intentarlo. Tienes 10 minutos.',
  },

  /** What a guest reads about having an account. */
  guest: {
    badge: 'Sin cuenta',
    title: 'Juegas sin cuenta',
    text: 'Tu nombre y tus partidas solo existen en este navegador. Crea una cuenta para conservarlos y jugar partidas clasificatorias.',
    upgrade: 'Crear mi cuenta',
  },

  session: {
    title: 'Sesión',
    text: 'Ciérrala en este navegador, o en todos los demás si la dejaste abierta en otro dispositivo.',
    closeOthers: 'Cerrar las otras sesiones',
    othersClosed: 'Cerramos tus otras sesiones',
    closeOthersFailed: 'No pudimos cerrar tus otras sesiones',
    guestText: 'Si sales, pierdes tu nombre y tus partidas.',
    leaveTitle: '¿Salir y perder tus partidas?',
    leaveText:
      'Sin correo ni contraseña no podrás volver a entrar. Para conservar tu nombre y tus partidas, crea antes una cuenta.',
    leave: 'Salir y perderlas',
    stay: 'Quedarme',
  },

  remove: {
    title: 'Eliminar la cuenta',
    text: 'Borramos tus datos y no hay vuelta atrás.',
    action: 'Eliminar mi cuenta',
    confirmTitle: '¿Eliminar tu cuenta para siempre?',
    confirmText:
      'Borramos tu nombre, tu avatar, tu correo, tu contraseña y tu puntaje. Las partidas que jugaste siguen en el historial de los demás, sin tu nombre. No podemos recuperar la cuenta después.',
    confirmTextGuest:
      'Borramos tu nombre y tu avatar. Las partidas que jugaste siguen en el historial de los demás, sin tu nombre. No podemos recuperar la cuenta después.',
    keep: 'Conservarla',
    done: 'Eliminamos tu cuenta',
    failed: 'No pudimos eliminar tu cuenta',
  },
}
