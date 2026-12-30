# Filters and pagination (backend)

List endpoints use `fastapi-filter` (2.0.1) for filtering and sorting and
`fastapi-pagination` (0.14.2) for pages. Shared code:
`ModelFilter` in `backend/app/core/filters.py` and `get_all_paginated` in
`backend/app/repositories/sql_repository.py`. The examples use the `notes`
module of [backend-entity.md](backend-entity.md).

## The filter class

```python
from app.core.filters import ModelFilter
from app.modules.notes.models import Note


class NoteFilter(ModelFilter):
    order_by: list[str] = ["created_at"]
    name__ilike: str | None = None
    search: str | None = None

    class Constants(ModelFilter.Constants):
        model = Note
        search_model_fields = ["name", "description"]
```

`NoteFilter` declares only these three params:

| Param | Meaning |
|---|---|
| `order_by` | comma-separated fields; `-field` = descending. Default `created_at`. Unknown field or the same field twice = 422 `validation_error`. |
| `name__ilike` | name, case-insensitive pattern. Send the `%` wildcards yourself: `%lamp%`. |
| `search` | `ILIKE '%term%'` on every field in `search_model_fields` (name OR description). |

A param works only if it is declared on the filter class.

## Operators for new filters

Declare `<field>__<op>: <type> | None = None`:

| `op` | Example query | SQL |
|---|---|---|
| (none) | `?status=active` | `= 'active'` |
| `neq` | `?status__neq=deleted` | `!= 'deleted'` |
| `gt` / `gte` / `lt` / `lte` | `?quantity__gte=10` | `>= 10` |
| `like` / `ilike` | `?name__ilike=%lamp%` | `ILIKE '%lamp%'` |
| `in` / `not_in` | `?status__in=a,b` (type `list[str] \| None`) | `IN ('a', 'b')` |
| `isnull` | `?description__isnull=true` | `IS NULL` |
| `not` | `?status__not=deleted` | `IS NOT 'deleted'` |

- There is **no `__eq`**. Equality uses the bare field name.
- `like` / `ilike`: pass `%` explicitly. Auto-wrapping a value without `%` is
  deprecated in fastapi-filter and only works with a warning.
- Frontend: escape user text before you put it in a pattern (see
  `escapeLikePattern` in `frontend/src/lib/api-endpoints.ts`).
- Cross-table filters: there is no join-filter helper in this project. Build
  the join in the service with `QueryOptions(base_query=select(...).join(...))`.

## In the router

```python
from fastapi_filter import FilterDepends
from fastapi_pagination import Page, Params

async def list_notes(
    pagination: Params = Depends(),
    note_filter: NoteFilter = FilterDepends(NoteFilter),
    user_id: uuid.UUID = Depends(require_current_user_id),
    note_service: NoteService = Depends(get_note_service),
) -> Page[NoteResponse]:
```

Always `FilterDepends(...)`. Plain `Depends()` reads list fields such as
`order_by` from the request body, and the query param is ignored.

## Pagination

`Params` from `fastapi_pagination`:

| Param | Default | Limit |
|---|---|---|
| `page` | 1 | >= 1 |
| `size` | 50 | 1..100 (more = 422) |

Response (`Page[T]`):

```json
{ "items": [...], "total": 100, "page": 1, "size": 50, "pages": 2 }
```

## How the query runs

1. The service builds an optional base query, e.g.
   `QueryOptions(base_query=select(Note).where(Note.user_id == user_id))`.
2. `SQLAlchemyRepository._build_filtered_query` applies `entity_filter.filter(query)`
   and then `entity_filter.sort(query)`.
3. `get_all_paginated(pagination_params, entity_filter, options)` returns
   `Page[T]`; `get_all(entity_filter, options)` returns `list[T]` (no pages).

Always scope user-owned lists in the service (base query), never in the filter.

## Tests

Every declared filter param, `order_by` (asc, desc, invalid), and paging
(`page`, `size`, `total`, `pages`) needs an e2e test. Write them in
`tests/e2e/test_<name>_listing.py`:

```python
def _names(response: httpx.Response) -> list[str]:
    assert response.status_code == 200, response.text
    return [note["name"] for note in response.json()["items"]]


@pytest.fixture
def fruit(auth_client: httpx.Client) -> httpx.Client:
    """A user with three notes, created in this order."""
    for name, description in [
        ("Mango", "sweet tropical fruit"),
        ("Apple", "crunchy fruit"),
        ("Banana", "TROPICAL and yellow"),
    ]:
        create_note(auth_client, name=name, description=description)
    return auth_client


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, ["Mango", "Apple", "Banana"]),  # default order: oldest first
        ({"order_by": "name"}, ["Apple", "Banana", "Mango"]),
        ({"order_by": "-created_at"}, ["Banana", "Apple", "Mango"]),
        ({"name__ilike": "%AN%"}, ["Mango", "Banana"]),
        ({"search": "tropical"}, ["Mango", "Banana"]),
        ({"search": "fruit", "order_by": "-name", "size": 1, "page": 2}, ["Apple"]),
    ],
)
def test_filters_and_order(
    fruit: httpx.Client, params: dict[str, Any], expected: list[str]
) -> None:
    assert _names(fruit.get("/notes", params=params)) == expected


# "metadata" and "__table__" are model attributes, not columns: without
# ModelFilter they are a 500. The same field twice is ambiguous.
@pytest.mark.parametrize("order_by", ["nope", "metadata", "-__table__", "name,-name"])
def test_order_by_rejects_invalid_values(
    auth_client: httpx.Client, order_by: str
) -> None:
    response = auth_client.get("/notes", params={"order_by": order_by})

    body = assert_error(response, 422, "validation_error")
    assert body["detail"][0]["loc"][-1] == "order_by"


@pytest.mark.parametrize(
    ("params", "field"), [({"size": 101}, "size"), ({"size": 0}, "size"), ({"page": 0}, "page")]
)
def test_pagination_rejects_invalid_values(
    auth_client: httpx.Client, params: dict[str, Any], field: str
) -> None:
    body = assert_error(auth_client.get("/notes", params=params), 422, "validation_error")
    assert body["detail"][0]["loc"] == ["query", field]
```

Also cover: a page after the last one is empty with the right `total`; the
filters never return another user's rows; a NUL character in a text filter
(`?search=%00`) is a 422 (add the route to `NUL_INPUTS` in `test_errors.py`);
and `/openapi.json` lists the filter params as query parameters, with no
`requestBody` on the GET. See [e2e-testing.md](e2e-testing.md).
