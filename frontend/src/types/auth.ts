export interface AuthSessionResponse {
  id: string
  expires_at: string
  expires_in: number
}

/** Whether the server has a mail server. */
export interface Emails {
  are_on: boolean
}

/** The sign-in providers that the server has credentials for. */
export interface SignInProviders {
  providers: string[]
}
