# DevTrack

A minimal backend API for tracking engineering issues. Engineers file bugs, set
priorities, and track status — a stripped-down GitHub Issues.

Built with Django and Django REST Framework (function-based `@api_view` views).
Records are modelled as plain Python classes and persisted to two JSON files, so
there is no database and no migrations to run.

---

## How to run the project

**Requirements:** Python 3.13, Django 6.1 and Django REST Framework 3.18.
No database — records live in JSON files.

```bash
# 1. from the project root
cd dev-track-py

# 2. create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate          # macOS / Linux
# .venv\Scripts\activate           # Windows

# 3. install dependencies
pip install -r requirements.txt

# 4. start the server
python manage.py runserver
```

The API is then live at **`http://127.0.0.1:8000/api/`**.

No `migrate` step is needed — data lives in `data/reporters.json` and
`data/issues.json`. Both start as `[]` and are created automatically if
missing. To wipe all data, reset them:

```bash
echo '[]' > data/reporters.json && echo '[]' > data/issues.json
```

### Testing in Postman

Import `postman/DevTrack.postman_collection.json` into Postman. It contains
**27 requests** covering every endpoint — successes and failures — split into
`Reporters` and `Issues` folders. Requests prefixed `FAIL` are *expected* to
return 4xx; that is the correct result, not a broken request.

The collection uses a `baseUrl` variable set to `http://127.0.0.1:8000/api`,
so pointing it at another host means editing one value.

Every request carries a test script asserting its status code, so you can run
the whole thing through **Collection Runner** and see 27 passes rather than
clicking each one.

Run it top to bottom — reporters are created before the issues that reference
them. Because IDs are fixed and the API rejects duplicates, a second run returns
400 on the create requests; reset the store first:

```bash
echo '[]' > data/reporters.json && echo '[]' > data/issues.json
```

For POST requests the body is already set to **raw → JSON**.

---

## Dependencies

`requirements.txt` pins a single package:

```
Django==6.1
djangorestframework==3.18.0
```

Django REST Framework provides the API layer in `issues/views.py` —
`@api_view`, `Response`, and `request.data`.

DRF is used here for its HTTP plumbing, not its serializers. Because records are
plain Python objects persisted to JSON rather than ORM models, there is nothing
for a `ModelSerializer` to wrap; validation stays in `Reporter.validate()` and
`Issue.validate()`. What DRF does contribute:

- `request.data` parses the JSON body, so views never call `json.loads`
- `Response` renders dicts *and* lists without the `safe=False` dance
- `@api_view(['GET', 'POST'])` returns 405 on other verbs automatically
- no `@csrf_exempt` needed — `@api_view` handles CSRF for non-session clients
- a browsable HTML API at the same URLs when opened in a browser

---

## Project structure

```
dev-track-py/
├── manage.py
├── data/
│   ├── reporters.json      # data store for reporters
│   └── issues.json         # data store for issues
├── devtrack/               # project package
│   ├── settings.py         # 'issues' registered in INSTALLED_APPS
│   └── urls.py             # includes issues/urls.py under /api/
└── issues/                 # app
    ├── models.py           # ALL OOP classes live here
    ├── views.py            # HTTP handling only — imports from models.py
    └── urls.py             # route table
```

---

## Data model

Two entities, related **1:many** — one Reporter files many Issues. The link is
stored as `reporter_id` on the Issue, never as a list of issues on the Reporter.

### Reporter

| Field   | Type   | Notes                            |
| ------- | ------ | -------------------------------- |
| `id`    | int    | unique                           |
| `name`  | string | required, cannot be empty        |
| `email` | string | required, must contain `@`       |
| `team`  | string | e.g. `backend`, `frontend`, `devops` |

### Issue

| Field         | Type   | Notes                                             |
| ------------- | ------ | ------------------------------------------------- |
| `id`          | int    | unique                                            |
| `title`       | string | required, cannot be empty                         |
| `description` | string | full details                                      |
| `status`      | string | one of `open`, `in_progress`, `resolved`, `closed` |
| `priority`    | string | one of `low`, `medium`, `high`, `critical`        |
| `reporter_id` | int    | the Reporter who filed it                         |
| `created_at`  | string | set automatically via `str(datetime.now())`       |

### Class hierarchy

```
BaseEntity (ABC)                 abstract validate(); shared to_dict()
├── Reporter                     validate(): name not empty, email has '@'
└── Issue                        validate(): title/status/priority
    ├── CriticalIssue            overrides describe()
    └── LowPriorityIssue         overrides describe()
```

`BaseEntity` is an abstract base class — instantiating it directly raises
`TypeError`. `to_dict()` is defined once on the base and inherited by every
entity; `validate()` is abstract, so each subclass must supply its own.

`CriticalIssue` and `LowPriorityIssue` override `describe()`. The view picks the
right class from the incoming `priority` (medium and high use the base `Issue`),
then puts `describe()` into the `message` field of the response.

---

## Endpoints

Base URL: `http://127.0.0.1:8000/api`

### Reporter endpoints

| Method | Endpoint                | What it does                                        |
| ------ | ----------------------- | --------------------------------------------------- |
| `POST` | `/api/reporters/`       | Creates a reporter. Validates name and email, rejects duplicate IDs, appends to `data/reporters.json`. Returns **201**. |
| `GET`  | `/api/reporters/`       | Returns every reporter as a JSON array. **200**.    |
| `GET`  | `/api/reporters/?id=1`  | Returns the single reporter with that ID, or **404** if no match. |

### Issue endpoints

| Method | Endpoint                     | What it does                                   |
| ------ | ---------------------------- | ---------------------------------------------- |
| `POST` | `/api/issues/`               | Creates an issue. Instantiates `CriticalIssue`, `LowPriorityIssue`, or `Issue` based on `priority`, validates it, saves it, and returns the record plus a `message` from `describe()`. **201**. |
| `GET`  | `/api/issues/`               | Returns every issue as a JSON array. **200**.  |
| `GET`  | `/api/issues/?id=1`          | Returns the single issue with that ID, or **404** if no match. |
| `GET`  | `/api/issues/?status=open`   | Returns only issues with that status. An unknown status returns **400**. |

### Sample request — `POST /api/issues/`

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1
}
```

**201 Created** — note `message`, produced by `CriticalIssue.describe()`:

```json
{
  "id": 1,
  "title": "Login button not working on mobile",
  "description": "Users on iOS 17 cannot tap the login button",
  "status": "open",
  "priority": "critical",
  "reporter_id": 1,
  "created_at": "2026-08-19 11:24:53.060628",
  "message": "[URGENT] Login button not working on mobile — needs immediate attention"
}
```

How `message` changes with priority:

| Priority             | Class used          | `message`                                        |
| -------------------- | ------------------- | ------------------------------------------------ |
| `critical`           | `CriticalIssue`     | `[URGENT] <title> — needs immediate attention`   |
| `low`                | `LowPriorityIssue`  | `<title> — low priority, handle when free`       |
| `medium` / `high`    | `Issue`             | `<title> [<priority>]`                           |

### Error responses

**400 Bad Request** — validation failure:

```json
{ "error": "Title cannot be empty" }
```

**404 Not Found** — no record with that ID:

```json
{ "error": "Issue not found" }
```

Every validation message the API can return:

| Condition                          | Status | Response                                                    |
| ---------------------------------- | ------ | ----------------------------------------------------------- |
| Empty issue title                  | 400    | `Title cannot be empty`                                      |
| Status outside the allowed four    | 400    | `Status must be one of: open, in_progress, resolved, closed` |
| Priority outside the allowed four  | 400    | `Priority must be one of: low, medium, high, critical`       |
| Empty reporter name                | 400    | `Name cannot be empty`                                       |
| Email with no `@`                  | 400    | `Invalid email`                                              |
| Missing field in body              | 400    | `<field> is required`                                        |
| Body is not valid JSON             | 400    | `Request body must be valid JSON`                            |
| Reusing an existing ID             | 400    | `Issue with id 1 already exists`                             |
| Unknown issue/reporter ID on GET   | 404    | `Issue not found` / `Reporter not found`                     |

---

## Postman screenshots

### Success — `POST /api/issues/` returns 201

![POST /api/issues/ success 201](docs/screenshots/post-issue-success.png)

### Failure — `POST /api/issues/` with an empty title returns 400

![POST /api/issues/ failure 400](docs/screenshots/post-issue-failure.png)

---

## Design decision: validation lives in the model classes, not the views

Every rule about what makes a record valid is enforced inside `issues/models.py`
— `Issue.validate()` owns the title/status/priority checks, `Reporter.validate()`
owns the name/email checks, and the allowed values are class attributes
(`Issue.ALLOWED_STATUSES`, `Issue.ALLOWED_PRIORITIES`) rather than literals typed
into the view. The views do only HTTP work: parse the body, build the object,
call `validate()`, and translate a raised `ValueError` into a 400.

```python
# issues/views.py — the view never decides what "valid" means
try:
    issue.validate()
except ValueError as exc:
    return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
```

**Why:** the status filter on `GET /api/issues/?status=` needs the same list of
valid statuses that `POST /api/issues/` validates against. Had I inlined those
strings in the views, the same list would exist in two places and would drift the
moment a fifth status was added — the POST would start accepting a value the GET
filter would still reject. Keeping the list on the class means both endpoints
read one definition, and adding a status is a one-line change in `models.py`.

It also keeps the OOP model genuinely reusable. Because validation travels with
the object rather than the request handler, the classes can be imported and
exercised with no Django running at all:

```python
>>> from issues.models import CriticalIssue
>>> i = CriticalIssue(1, "DB down", "prod unreachable", "open", "critical", 1)
>>> i.validate()          # raises ValueError if the data is bad
>>> i.describe()
'[URGENT] DB down — needs immediate attention'
```

A related consequence: `POST` rejects an ID that already exists (400) rather than
appending a second record. Because IDs are supplied by the client here, a
duplicate would otherwise create a shadow record that `?id=` could never reach —
the lookup loop returns on the first match, so the second copy would be written
but permanently unreadable.
