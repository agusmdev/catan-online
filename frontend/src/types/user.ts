/** The keys of `Avatar` in backend/app/user/profile.py, in the order players see them. */
export const AVATARS = [
  'lion',
  'eagle',
  'wolf',
  'stag',
  'boar',
  'bear',
  'griffin',
  'dragon',
  'horse',
  'tower',
  'ship',
  'oak',
  'fox',
  'owl',
  'hare',
  'cat',
  'badger',
  'frog',
  'goose',
  'ram',
] as const

export type Avatar = (typeof AVATARS)[number]

export interface User {
  id: string
  /** `null` for a guest. */
  email: string | null
  display_name: string
  avatar: Avatar
  is_guest: boolean
  /** False for a guest, and for an account that signs in with Google only. */
  has_password: boolean
  email_verified_at: string | null
  is_email_verified: boolean
}

/** Body of PATCH /users/me. */
export interface UpdateUserData {
  display_name?: string
  avatar?: Avatar
}

/** Body of PUT /users/me/email. `password` is the account's own, if it has one. */
export interface ChangeEmailData {
  email: string
  password?: string
}

/** Body of PUT /users/me/password. */
export interface ChangePasswordData {
  password: string
  new_password: string
}
