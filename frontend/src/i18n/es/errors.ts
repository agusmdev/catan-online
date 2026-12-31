import { listAnd } from '../format'

/** What went wrong and what to do about it. */
export const errors = {
  /** For a code that is not in `byCode`. */
  unknown: 'Algo salió mal. Intenta de nuevo en unos minutos.',

  /**
   * By the backend's `error_code`, plus the codes of src/lib/api-client.ts.
   * They must make sense anywhere; a screen that knows more passes its own text
   * to toastApiError. One line for each code, in alphabetical order inside its group.
   */
  byCode: {
    // From src/lib/api-client.ts
    invalid_error_body: 'Tuvimos un problema de nuestro lado. Intenta de nuevo en unos minutos.',
    network_error:
      'No pudimos conectarnos. Revisa tu conexión a internet o intenta de nuevo en unos minutos.',
    // General
    duplicate_item: 'Eso ya existe. Prueba con otros datos.',
    external_api_error:
      'Un servicio externo no respondió correctamente. Intenta de nuevo en unos minutos.',
    http_error: 'No pudimos completar la acción. Recarga la página e intenta de nuevo.',
    internal_server_error: 'Tuvimos un problema de nuestro lado. Intenta de nuevo en unos minutos.',
    not_found: 'No encontramos lo que buscas. Es posible que ya no exista. Vuelve al inicio.',
    referenced_item:
      'No se puede hacer: algo relacionado ya no existe o todavía está en uso. Recarga la página.',
    repository_error: 'Tuvimos un problema de nuestro lado. Intenta de nuevo en unos minutos.',
    request_too_large: 'Enviaste demasiados datos. Acórtalos e intenta de nuevo.',
    request_timeout: 'Tu conexión tardó demasiado. Intenta de nuevo.',
    server_busy:
      'Hay mucha gente jugando en este momento. Espera unos segundos e intenta de nuevo.',
    validation_error: 'Hay datos que no son válidos. Revísalos e intenta de nuevo.',
    // Games
    game_not_ready: 'La partida todavía no puede empezar. Espera unos segundos e intenta de nuevo.',
    game_not_running: 'La partida no está en curso. Vuelve al inicio para ver tus partidas.',
    game_not_finished: 'Esta partida todavía no terminó, o se detuvo sin ganador.',
    replay_not_available: 'No podemos mostrar la repetición ni las estadísticas de esta partida.',
    game_busy: 'La partida está ocupada. Intenta de nuevo en unos segundos.',
    chat_limit_reached:
      'Escribiste varios mensajes muy seguidos. Espera unos segundos e intenta de nuevo.',
    // Rooms
    room_not_found: 'No encontramos una sala con ese código. Revísalo e intenta de nuevo.',
    room_closed: 'Esa sala ya se cerró. Pide un enlace nuevo o crea tu propia sala.',
    removed_from_room:
      'Te quitaron de esta sala. Pide a quien la dirige que te deje volver a entrar.',
    room_full: 'La sala está llena. Pide que te hagan un lugar o crea tu propia sala.',
    room_started: 'La partida de esta sala ya empezó. Espera a la próxima o crea tu propia sala.',
    already_playing:
      'Ya estás en una partida. Termínala o abandónala desde la mesa antes de empezar otra.',
    not_room_host: 'Solo quien dirige la sala puede hacer esto. Pídeselo.',
    seat_not_available: 'Ese lugar ya no está libre. Elige otro.',
    colour_taken: 'Alguien ya eligió ese color. Elige otro.',
    expansion_not_available: 'Esa expansión todavía no se puede jugar. Elige otra.',
    colour_not_allowed: 'Ese color no se usa con estos ajustes. Elige otro.',
    bots_not_allowed: 'Esta sala no permite bots. Puedes permitirlos en los ajustes.',
    player_not_in_room: 'Esa persona ya no está en la sala.',
    cannot_remove_yourself:
      'No puedes quitarte de la sala. Si quieres irte, usa la opción de salir.',
    too_many_players:
      'Hay más personas en la sala que lugares. Quita a alguien antes de reducirlos.',
    seats_empty: 'Todavía hay lugares libres en la sala. Invita a alguien o pon bots.',
    players_not_ready: 'Todavía falta que alguien confirme. Espera un momento.',
    start_not_available: 'No pudimos empezar la partida. Intenta de nuevo en unos minutos.',
    room_limit_reached: 'Se crearon demasiadas salas en poco tiempo. Intenta de nuevo en una hora.',
    too_many_wrong_codes: 'Hubo demasiados códigos equivocados. Intenta de nuevo en una hora.',
    spectators_not_allowed: 'Quien dirige la sala no permite espectadores.',
    spectators_too_late: 'Los espectadores solo se pueden permitir antes de empezar.',
    too_many_spectators: 'Ya hay demasiada gente mirando. Intenta de nuevo más tarde.',
    game_not_ended: 'Podrás pedir la revancha cuando termine la partida.',
    no_rematch_in_ranked: 'Las partidas clasificatorias no tienen revancha. Puedes buscar otra.',
    // Friends
    already_in_room: 'Esa persona ya está en la sala.',
    cannot_befriend_yourself: 'Ese código es tuyo. Compártelo con tus amigos.',
    friend_code_not_found:
      'No encontramos a nadie con ese código de amigo. Revísalo e intenta de nuevo.',
    friend_request_limit_reached: 'Enviaste muchas solicitudes de amistad hoy. Intenta mañana.',
    friend_request_not_found: 'Esa solicitud de amistad ya no está pendiente.',
    friend_request_too_soon:
      'Todavía no puedes enviarle otra solicitud a esta persona. Intenta más adelante.',
    invitation_declined: 'Esa persona no quiso entrar a esta sala.',
    invitation_limit_reached: 'Enviaste muchas invitaciones. Intenta de nuevo más tarde.',
    invitation_not_found: 'Esta invitación ya no es válida. Pide una nueva.',
    no_shared_game: 'Todavía no comparten ninguna partida. Pídele su código de amigo.',
    not_friends: 'Esa persona no está en tu lista de amigos.',
    only_host_can_invite: 'A esa persona solo puede invitarla quien dirige la sala.',
    person_blocked: 'Bloqueaste a esa persona. Desbloquéala primero.',
    person_is_guest: 'Esa persona juega sin cuenta. Podrá tener amigos cuando cree una.',
    person_not_found: 'No encontramos a esa persona.',
    too_many_open_requests:
      'Tienes muchas solicitudes sin respuesta. Espera o cancela alguna antes de enviar otra.',
    // Blocks, reports and abandoned games
    already_reported: 'Ya denunciaste a esa persona por esta partida.',
    block_limit_reached: 'Bloqueaste a demasiadas personas. Desbloquea a alguien primero.',
    cannot_block_yourself: 'No puedes bloquearte.',
    cannot_report_yourself: 'No puedes denunciarte.',
    ranked_wait:
      'Abandonaste varias partidas clasificatorias. Espera un poco antes de jugar la próxima.',
    report_limit_reached: 'Enviaste muchas denuncias hoy. Intenta mañana.',
    // Session and account
    already_registered: 'Ya tienes una cuenta. No necesitas crear otra.',
    confirmation_required: 'Confirma antes que eres tú.',
    authentication_error: 'El correo o la contraseña no son correctos.',
    email_already_verified: 'Tu correo ya está confirmado.',
    email_has_account:
      'Ya hay una cuenta con ese correo. Para protegerla, no la abrimos con Google: entra con tu contraseña. Si no la creaste tú, usa otra cuenta de Google.',
    email_limit_reached:
      'Se pidieron demasiados correos. Busca el último también en la carpeta de spam, o intenta de nuevo más tarde.',
    email_sign_up_off: 'Las cuentas nuevas se crean solo con Google.',
    emails_off: 'Por ahora no enviamos correos. Intenta más adelante.',
    guest_limit_reached:
      'Entraron muchas personas sin cuenta desde tu conexión. Intenta más tarde o crea una cuenta.',
    inactive_user: 'Esta cuenta está desactivada. Entra con otra.',
    login_limit_reached:
      'Hubo demasiados intentos de iniciar sesión desde tu conexión. Intenta de nuevo en 15 minutos.',
    invalid_session: 'Tu sesión terminó. Inicia sesión de nuevo.',
    invalid_token: 'El enlace no es válido o ya venció. Pide uno nuevo.',
    password_limit_reached:
      'Hubo demasiados intentos con una contraseña equivocada. Intenta de nuevo en 15 minutos.',
    provider_error: 'Google no respondió bien. Intenta de nuevo en unos minutos.',
    provider_email_unverified:
      'Google todavía no confirmó que ese correo es tuyo. Confírmalo en tu cuenta de Google o entra de otra forma.',
    provider_has_account:
      'Esa cuenta de Google ya tiene su propio perfil aquí. Sigues jugando sin cuenta y no perdiste nada: elige otra cuenta de Google.',
    registration_required: 'Crea una cuenta para hacer esto.',
    registration_limit_reached:
      'Se crearon demasiadas cuentas desde tu conexión. Intenta de nuevo en una hora.',
    session_expired: 'Tu sesión terminó. Inicia sesión de nuevo.',
    sign_in_expired:
      'El inicio de sesión tardó demasiado o empezó en otro navegador. Intenta de nuevo.',
    too_many_sign_ins:
      'Muchas personas están entrando a la vez. Intenta de nuevo en unos segundos.',
    unsupported_oauth_provider:
      'No puedes iniciar sesión con ese servicio. Usa tu correo y tu contraseña.',
    user_not_found: 'No encontramos esa cuenta. Revisa los datos e intenta de nuevo.',
    wrong_password: 'Esa no es tu contraseña actual. Escríbela de nuevo.',
  },

  /** For a 422, by the `type` of the backend's own validation errors (PydanticCustomError). */
  byIssue: {
    chat_text_characters: 'El mensaje tiene caracteres que no se pueden enviar. Bórralos.',
    chat_text_length: 'Escribe entre 1 y 200 caracteres.',
    display_name_length: 'Tu nombre debe tener entre 3 y 20 caracteres.',
    display_name_characters:
      'Tu nombre solo puede tener letras, números, espacios, guiones y guiones bajos.',
    display_name_not_allowed: 'Ese nombre no está permitido. Elige otro.',
    display_name_reserved: 'Ese nombre parece del equipo del juego o de un bot. Elige otro.',
  },

  /** For a form check that has no text of its own (src/router.tsx). */
  invalidField: 'Este dato no es válido',

  /** For any other 422: names the fields the player can correct. */
  checkFields: (labels: string[]) => `Revisa ${listAnd(labels)}.`,
  /** By field name in the backend's request body. */
  field: {
    email: 'la dirección de correo',
    password: 'tu contraseña',
    raw_password: 'tu contraseña',
    new_password: 'tu nueva contraseña',
    display_name: 'tu nombre',
    avatar: 'tu avatar',
  },

  crash: {
    title: 'Algo salió mal',
    description: 'Tuvimos un problema al mostrar esta página. Intenta de nuevo.',
    id: (id: string) => `Código del error: ${id}`,
    copy: 'Copiar los detalles',
    copied: 'Detalles copiados',
    copyFailed: 'No pudimos copiar los detalles',
  },

  /** Files of the page itself did not arrive. */
  lostPage: {
    offline: {
      title: 'No hay conexión',
      description:
        'No pudimos cargar esta página. Revisa tu conexión a internet: cuando vuelva, la página se abre sola.',
    },
    broken: {
      title: 'No pudimos cargar esta página',
      description:
        'La conexión falla o estamos actualizando el juego. Espera un momento e intenta de nuevo.',
    },
  },

  notFound: {
    title: 'No encontramos esta página',
    description: 'Es posible que el enlace esté mal escrito o que la página ya no exista.',
    backHome: 'Volver al inicio',
  },
}

export type ErrorCode = keyof typeof errors.byCode
