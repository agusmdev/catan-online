# Add a frontend feature

Recipe for a new feature in `frontend/src/`. The snippets
are a complete `notes` example: copy them and change the names. `notes` does
not exist in the app. Live code of the same patterns:

| Piece | Live example |
|---|---|
| Types | `src/types/user.ts` |
| Endpoints | `src/lib/api-endpoints.ts` |
| Query keys | `src/lib/query-keys.ts` |
| Zod schema + form | `src/features/auth/auth-schemas.ts`, `src/routes/recuperar.tsx` |
| Query hook | `src/hooks/useCurrentUser.ts` |
| Page | `src/routes/_authed/home.tsx` |
| E2E | `e2e/auth.spec.ts`, helpers in `e2e/fixtures.ts` |

Every text a player reads is in the catalogue, `src/i18n/`: neutral Latin
American Spanish with "tú", short and natural. oxlint fails on text written
anywhere else (step 4).

Stack: React 19, TanStack Start + Router (file routes), TanStack Query,
react-hook-form + Zod, Tailwind v4, shadcn/ui, bun. Run commands from `frontend/`.

**Read-only page (list only)?** Steps 5 and 7 are optional, and you need only
the query hook. Add to `API` only the endpoints the UI calls: every entry
must be used by a spec or `e2e/fixtures.ts`, or `e2e/guards.spec.ts` fails.

## Layout

```
src/
├── types/note.ts                      # API shapes
├── lib/api-endpoints.ts               # + API.NOTES, buildNotesListUrl
├── lib/query-keys.ts                  # + queryKeys.notes
├── i18n/es/notes.ts                   # every text of the feature
├── features/notes/note-schemas.ts     # Zod form schema + form -> payload
├── hooks/useNotes.ts                  # useNotes, useCreateNote, useUpdateNote, useDeleteNote
├── components/NoteFormDialog.tsx      # + CreateNoteDialog, EditNoteDialog, DeleteNoteDialog
└── routes/_authed/notes.tsx           # the /notes page (signed-in users)
```

Rules: components stay flat in `src/components/` (no feature subfolders);
`src/components/ui/` is shadcn only; `src/lib/` is generic infrastructure plus
the endpoint list; hooks are flat in `src/hooks/`.

## 1. Types (`src/types/note.ts`)

Match the backend response exactly (field names are snake_case, dates are ISO
strings). Copy the fields from the backend `<Entity>Response` schema.

```ts
export interface NotesParams {
  page?: number
  size?: number
  /** Sent to the API as `name__ilike` for case-insensitive substring match */
  name?: string
}

export interface Note {
  id: string
  user_id: string
  name: string
  description: string | null
  created_at: string
  updated_at: string
}

export interface NotesResponse {
  items: Note[]
  total: number
  page?: number
  size?: number
  pages?: number
}

export interface CreateNoteData {
  name: string
  description?: string | null
}

export interface UpdateNoteData {
  name?: string
  /** `null` clears the description; a missing key leaves it unchanged. */
  description?: string | null
}
```

## 2. Endpoints (`src/lib/api-endpoints.ts`)

Paths have no `/api` prefix: the backend serves `/users/me`, `/auth/...` at the root.

```ts
export const API = {
  // ... AUTH, USERS ...
  NOTES: {
    LIST: '/notes',
    CREATE: '/notes',
    DETAIL: (id: string) => `/notes/${id}`, // GET, PATCH, DELETE
  },
} as const

/** Translates semantic params to wire keys (name -> name__ilike=%name%). */
export function buildNotesListUrl(params?: NotesParams): string {
  const queryParams = new URLSearchParams()
  if (params?.page) queryParams.append('page', params.page.toString())
  if (params?.size) queryParams.append('size', params.size.toString())
  if (params?.name) queryParams.append('name__ilike', `%${escapeLikePattern(params.name)}%`)
  const queryString = queryParams.toString()
  return queryString ? `${API.NOTES.LIST}?${queryString}` : API.NOTES.LIST
}
```

`escapeLikePattern` is already in the file (makes `%`, `_`, `\` literal).
Every endpoint here must be used by an e2e spec or `e2e/fixtures.ts`, or
`e2e/guards.spec.ts` fails.

## 3. Query keys (`src/lib/query-keys.ts`)

```ts
export const queryKeys = {
  // ... users ...
  notes: {
    all: ['notes'] as const,
    list: (params?: NotesParams) => ['notes', 'list', params] as const,
  },
}
```

First level = feature; always include the params in the key.

## 4. Texts (`src/i18n/es/notes.ts`)

One file per area, and each task owns the file of its area: edit no other one.
The areas of the plan already have an empty file listed in `src/i18n/es.ts`
(`matchmaking.ts`, `hand.ts`, …), so fill yours and leave the index alone. Only an
area that is not there gets a new file, an import and a line.

`errors.ts` is shared: add one line for each new backend `error_code`, in
alphabetical order inside its group, and change nothing else.

```ts
import { count } from '../format'

/** The player's notes. */
export const notes = {
  title: 'Notas',
  loading: 'Cargando notas…',
  empty: 'Todavía no tienes notas.',
  noMatch: 'Ninguna nota coincide.',
  search: 'Buscar por nombre',
  create: 'Crear nota',
  save: 'Guardar',
  cancel: 'Cancelar',
  remove: 'Eliminar',
  removeNamed: (name: string) => `Eliminar ${name}`,
  fields: { name: 'Nombre', description: 'Descripción' },
  form: {
    createTitle: 'Nueva nota',
    editTitle: 'Editar nota',
    description: 'Completa los datos de la nota.',
  },
  confirmRemove: {
    title: 'Eliminar nota',
    description: (name: string) => `¿Quieres eliminar "${name}"? No podrás recuperarla.`,
  },
  validation: {
    nameRequired: 'Escribe un nombre',
    tooLong: (max: number) =>
      `Usa hasta ${count(max, { one: 'carácter', other: 'caracteres' })}`,
  },
  failed: {
    create: 'No se pudo crear la nota',
    save: 'No se pudo guardar la nota',
    remove: 'No se pudo eliminar la nota',
  },
  pagination: {
    label: 'Paginación',
    previous: 'Anterior',
    next: 'Siguiente',
    page: (page: number, pages: number) => `Página ${page} de ${pages}`,
  },
}
```

- Use it as `import { t } from '@/i18n/es'` and `t.notes.title`. A wrong key
  fails `tsc`.
- Values are function arguments. Plurals, numbers and lists come from
  `src/i18n/format.ts` (`count`, `plural`, `number`, `listAnd`, `listOr`).
- Write whole sentences. Do not join pieces of text in a component.
- Words of the game (carretera, ladrón, cereales, …) are never written by hand:
  the area takes `terms`, as `src/i18n/es/game.ts` does, and uses `terms.road.the`,
  `terms.road.count(3)`, `terms.road.agree('colocad')`. `e2e/i18n.spec.ts` fails
  on a game word written in an area file.
- The app's name is never in the catalogue: pass `getConfig().appName` as a value.
- `comarca/no-hardcoded-text` (`frontend/lint/no-hardcoded-text.js`) reports
  every string outside the catalogue that looks like text, `error.message` on
  screen, and Zod checks with no text. No comment turns it off. For a string no
  player reads, see "Texts" in `frontend/AGENTS.md`.

## 5. Form schema (`src/features/notes/note-schemas.ts`)

Mirror the backend limits, so the user sees the error before the request. Give
every check a text (lint asks for it): without one the player reads only
`t.errors.invalidField`.

```ts
import { z } from 'zod'
import { t } from '@/i18n/es'

export const noteSchema = z.object({
  name: z
    .string()
    .min(1, t.notes.validation.nameRequired)
    .max(255, t.notes.validation.tooLong(255)),
  description: z.string().max(5000, t.notes.validation.tooLong(5000)).optional(),
})

export type NoteFormData = z.infer<typeof noteSchema>

/**
 * Maps form values to the mutation payload shape.
 * An empty description is sent as `null`, not left out: the update endpoint
 * keeps fields that are missing from the body, so `null` is how a user clears it.
 */
export function noteFormToPayload(data: NoteFormData) {
  return { name: data.name, description: data.description || null }
}
```

## 6. Hooks (`src/hooks/useNotes.ts`)

```ts
import { keepPreviousData, useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api } from '@/lib/api-client'
import { API, buildNotesListUrl } from '@/lib/api-endpoints'
import { queryKeys } from '@/lib/query-keys'
import type { Note, NotesParams, NotesResponse, CreateNoteData, UpdateNoteData } from '@/types/note'

export function useNotes(params?: NotesParams, enabled = true) {
  return useQuery({
    queryKey: queryKeys.notes.list(params),
    queryFn: () => api.get<NotesResponse>(buildNotesListUrl(params)),
    enabled,
    // Keep the current page on screen while the next page or search loads.
    placeholderData: keepPreviousData,
  })
}

export function useCreateNote() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: CreateNoteData) => api.post<Note>(API.NOTES.CREATE, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.notes.all })
    },
  })
}

export function useUpdateNote(noteId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (data: UpdateNoteData) => api.patch<Note>(API.NOTES.DETAIL(noteId), data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.notes.all })
    },
  })
}

export function useDeleteNote(noteId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.delete(API.NOTES.DETAIL(noteId)),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.notes.all })
    },
  })
}
```

When the UI must update at once, make the delete optimistic, with a rollback:

```ts
export function useDeleteNote(noteId: string) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.delete(API.NOTES.DETAIL(noteId)),
    onMutate: async () => {
      await queryClient.cancelQueries({ queryKey: queryKeys.notes.all })
      const previousData = queryClient.getQueriesData<NotesResponse>({ queryKey: queryKeys.notes.all })
      queryClient.setQueriesData<NotesResponse>({ queryKey: queryKeys.notes.all }, old =>
        old && { ...old, items: old.items.filter(n => n.id !== noteId), total: old.total - 1 }
      )
      return { previousData }
    },
    onError: (_error, _variables, context) => {
      for (const [key, data] of context?.previousData ?? []) queryClient.setQueryData(key, data)
    },
    onSettled: () => {
      queryClient.invalidateQueries({ queryKey: queryKeys.notes.all })
    },
  })
}
```

`api` (`src/lib/api-client.ts`) has `get`, `post`, `put`, `patch`, `delete`.
It adds `Authorization: Bearer <token>` and throws `ApiError` on any non-2xx.

## 7. Components

One form dialog serves create and edit (`src/components/NoteFormDialog.tsx`):

```tsx
interface NoteFormDialogProps {
  /** The note to edit; leave it out to create one. */
  note?: Note
  trigger: React.ReactNode
  onSubmit: (data: NoteFormData) => Promise<void>
  isPending: boolean
}

export function NoteFormDialog({ note, trigger, onSubmit, isPending }: NoteFormDialogProps) {
  const [open, setOpen] = useState(false)
  const values = { name: note?.name ?? '', description: note?.description ?? '' }
  const form = useForm<NoteFormData>({ resolver: zodResolver(noteSchema), defaultValues: values })

  const handleOpenChange = (next: boolean) => {
    setOpen(next)
    form.reset(values) // opens with the current note, closes without leftovers
  }

  const handleSubmit = async (data: NoteFormData) => {
    try {
      await onSubmit(data)
      setOpen(false)
    } catch (error) {
      // The dialog stays open, so the user keeps what they typed.
      toastApiError(error, note ? t.notes.failed.save : t.notes.failed.create)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{note ? t.notes.form.editTitle : t.notes.form.createTitle}</DialogTitle>
          <DialogDescription>{t.notes.form.description}</DialogDescription>
        </DialogHeader>
        <Form {...form}>
          <form
            method="post"
            action="#"
            noValidate
            onSubmit={form.handleSubmit(handleSubmit)}
            className="space-y-4"
          >
            <FormField
              control={form.control}
              name="name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>{t.notes.fields.name}</FormLabel>
                  <FormControl>
                    <Input {...field} />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />
            {/* description: the same, with <Textarea {...field} rows={3} /> */}
            <DialogFooter>
              <Button type="button" variant="outline" onClick={() => handleOpenChange(false)}>
                {t.notes.cancel}
              </Button>
              <Button type="submit" disabled={isPending}>
                {t.notes.save}
              </Button>
            </DialogFooter>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}
```

`CreateNoteDialog.tsx` and `EditNoteDialog.tsx` wire a mutation hook to it:

```tsx
export function CreateNoteDialog({ trigger }: { trigger: React.ReactNode }) {
  const createNote = useCreateNote()
  return (
    <NoteFormDialog
      trigger={trigger}
      isPending={createNote.isPending}
      onSubmit={async data => {
        await createNote.mutateAsync(noteFormToPayload(data))
      }}
    />
  )
}
```

`DeleteNoteDialog.tsx` asks first:

```tsx
export function DeleteNoteDialog({ note, trigger }: { note: Note; trigger: React.ReactNode }) {
  const [open, setOpen] = useState(false)
  const deleteNote = useDeleteNote(note.id)

  const handleDelete = async () => {
    try {
      await deleteNote.mutateAsync()
      setOpen(false)
    } catch (error) {
      toastApiError(error, t.notes.failed.remove)
    }
  }

  return (
    <AlertDialog open={open} onOpenChange={setOpen}>
      <AlertDialogTrigger asChild>{trigger}</AlertDialogTrigger>
      <AlertDialogContent>
        <AlertDialogHeader>
          <AlertDialogTitle>{t.notes.confirmRemove.title}</AlertDialogTitle>
          <AlertDialogDescription>
            {t.notes.confirmRemove.description(note.name)}
          </AlertDialogDescription>
        </AlertDialogHeader>
        <AlertDialogFooter>
          <AlertDialogCancel disabled={deleteNote.isPending}>
            {t.notes.cancel}
          </AlertDialogCancel>
          <AlertDialogAction
            variant="destructive"
            disabled={deleteNote.isPending}
            onClick={e => {
              e.preventDefault() // keep the dialog open until the request ends
              void handleDelete()
            }}
          >
            {t.notes.remove}
          </AlertDialogAction>
        </AlertDialogFooter>
      </AlertDialogContent>
    </AlertDialog>
  )
}
```

Rules:
- `FormControl` puts the id and aria attributes on its only child, so
  `<FormLabel>` names the input. Tests find fields with `getByLabel`.
- Icon-only buttons need `aria-label` (jsx-a11y is on), e.g.
  `aria-label={t.notes.removeNamed(note.name)}`.
- `Button` has no `asChild`. To style a `Link` as a button use
  `className={buttonVariants({ variant: 'outline' })}`.
- Errors: `toastApiError(error, title)` shows one toast (title + reason). A form
  that can explain a code better passes its own text:
  `toastApiError(error, title, { duplicate_item: t.account.email.taken })`.
  `getErrorMessage(error)` gives the text for inline error states.

## 8. Page (`src/routes/_authed/notes.tsx`)

```tsx
// Signed-in users only: the _authed layout guards every page in routes/_authed/.
export const Route = createFileRoute('/_authed/notes')({
  component: Notes,
})

function Notes() {
  const [page, setPage] = useState(1)
  const [searchInput, setSearchInput] = useState('')
  const search = useDebounce(searchInput, 300)
  const { data, isLoading, isError, error, isPlaceholderData } = useNotes({
    page,
    size: 9,
    name: search || undefined,
  })

  if (isLoading) return <p>{t.notes.loading}</p>
  if (isError) return <p role="alert">{getErrorMessage(error)}</p>

  const notes = data?.items ?? []
  const pages = data?.pages ?? 1
  // The page can empty out (its last note was deleted): go to the last page
  // that has notes. Skip while the previous page's data is on screen.
  if (!isPlaceholderData && data?.pages && page > data.pages) setPage(data.pages)

  return (
    <div className="mx-auto max-w-5xl px-4 pt-32 pb-8">
      <h1 className="text-3xl font-bold">{t.notes.title}</h1>
      <CreateNoteDialog trigger={<Button>{t.notes.create}</Button>} />
      <Input
        aria-label={t.notes.search}
        value={searchInput}
        onChange={e => {
          setSearchInput(e.target.value)
          setPage(1) // a new search starts again at page 1
        }}
      />
      {notes.length === 0 ? (
        <p>{search ? t.notes.noMatch : t.notes.empty}</p>
      ) : (
        <ul>{/* one card per note, with EditNoteDialog and DeleteNoteDialog */}</ul>
      )}
      <nav aria-label={t.notes.pagination.label}>
        <Button disabled={page <= 1} onClick={() => setPage(p => p - 1)}>
          {t.notes.pagination.previous}
        </Button>
        {t.notes.pagination.page(page, pages)}
        <Button disabled={page >= pages} onClick={() => setPage(p => p + 1)}>
          {t.notes.pagination.next}
        </Button>
      </nav>
    </div>
  )
}
```

- The fixed header is 72px high: start a page with top padding (`pt-32`).
- Pages for signed-in users go in `src/routes/_authed/`. The folder name is
  not in the URL. The `_authed` layout is client-only (`ssr: false`) and sends
  anonymous users to `/login?redirect=<page>`.
- Never redirect in `beforeLoad`: the token is in localStorage (the server
  cannot read it), and a redirect during hydration breaks the page.
- Public pages go directly in `src/routes/`. A server-rendered form there must
  stay disabled until `useHydrated()` (`src/hooks/useHydrated.ts`) is true,
  like `src/routes/login.tsx`. Use `noValidate` so the Zod messages show.
- `src/routeTree.gen.ts` is regenerated by `bun run dev` or `bun run build`.
  Do not edit it by hand; commit the regenerated file.
- After you add or rename a route file, run `bun run build` once (or keep
  `bun run dev` running) **before** `bun run typecheck`. (`make check` builds
  first, so it is safe.) A stale `routeTree.gen.ts` fails `tsc` with `"/notes" is not assignable ...` /
  `"/_authed/notes" is not keyof FileRoutesByPath`.

## 9. Navigation (`src/components/Navigation.tsx`)

Add a `Link` next to "Inicio", in the `isAuthenticated` branch for protected pages:

```tsx
<Link to="/notes" className={buttonVariants({ variant: 'ghost' })}>
  {t.notes.title}
</Link>
```

## 10. Errors from the API

| Case | What the app gets |
|---|---|
| Any backend error | `ApiError` with `status`, `code` (= backend `error_code`) and `message` (= backend `detail`, in English) |
| 422 | `issues` = `{ field, type }` for each rejected field |
| 401 with a token, or 401 `Not authenticated` without one | token cleared, `code` `session_expired`, one toast with `t.errors.byCode.session_expired`; `_authed` pages go to `/login?redirect=...` |
| 401 without a token (wrong password) | the normal error for its code |
| Network failure | `status` 0, `code` `network_error` |

Never show `error.message`: it is for developers. `getErrorMessage` and
`toastApiError` pick the text by `code` from `src/i18n/es/errors.ts` (`byCode`),
by the `type` of a custom validation error (`byIssue`), or name the rejected
fields (`field`). A code without a text gets
`t.errors.unknown`. For a new backend `error_code`, add one line to `byCode`,
in alphabetical order inside its group (`e2e/i18n.spec.ts` fails without it); for a new body field, add its label to
`field`.

## 11. E2E tests (mandatory)

1. In `e2e/fixtures.ts`, next to `registerUser`, add seed helpers that call the
   real API (`createNote(api, owner, data)`, `listNotes(api, owner)`).
2. Write `e2e/notes.spec.ts` that imports `{ test, expect } from './fixtures'`:
   open the page with `page.goto('/notes')`, drive the UI, check the result in
   the UI and through the `api` fixture.
3. Cover: empty state, create, validation message, edit, clearing an optional
   field (save an empty description, then check it is `null` through the API),
   delete (cancel, then confirm), the anonymous redirect to
   `/login?redirect=...`, and another user's rows never on screen.
   With search and pages: `%` and `_` in the search match themselves, a new
   search starts at page 1, and deleting the last row of the last page goes
   back one page.
   For a failed change: delete the row through `api` while the page still shows
   it, then edit it. The real 404 must show as an error toast (`errorToast`),
   and the dialog stays open.
   For a session that ended elsewhere: revoke it through `api`, then submit a
   change. The user goes to `/login?redirect=...` and sees the toast
   `t.errors.byCode.session_expired`

The guards fail if `/notes` is never visited or an endpoint in `API.NOTES` is
never used. See [e2e-testing.md](e2e-testing.md).

## Checklist

- [ ] `types/<feature>.ts` matches the backend response
- [ ] `API.<FEATURE>` (+ list URL builder) in `lib/api-endpoints.ts`
- [ ] `queryKeys.<feature>` in `lib/query-keys.ts`
- [ ] texts in `i18n/es/<feature>.ts` (+ a line in `i18n/es.ts` for a new area)
- [ ] Zod schema in `features/<feature>/<entity>-schemas.ts` (e.g. `features/notes/note-schemas.ts`)
- [ ] hooks in `hooks/use<Feature>.ts`; mutations invalidate `queryKeys.<feature>.all`
- [ ] dialogs in `components/`, errors via `toastApiError`
- [ ] page in `routes/_authed/` (or `routes/` if public, with `useHydrated`)
- [ ] nav link
- [ ] `e2e/<feature>.spec.ts` + helpers in `e2e/fixtures.ts`
- [ ] `bun run lint`, `bun run format:check`, `bun run build` (regenerates `routeTree.gen.ts`), `bun run typecheck`, `bun run test:e2e` green
