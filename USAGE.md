# apitester — Usage Guide

A YAML-driven CLI for running REST API test suites.

## Installation

```bash
python3 -m venv .venv
.venv/bin/pip install -e .
```

## Running Suites

```bash
# Single suite
apitester suite.yaml

# Multiple suites
apitester suite1.yaml suite2.yaml

# With options
apitester suite.yaml --var base_token=abc123 --on-failure continue --log-file out.log
```

**Exit code:** `0` if all suites pass, `1` if any step fails or errors.

---

## CLI Options

| Option | Description |
|---|---|
| `SUITE.yaml...` | One or more suite files (required) |
| `--var KEY=VALUE` | Inject or override a variable; repeatable |
| `--on-failure stop\|continue` | Override `on_failure` for all suites |
| `--log-file PATH` | Append each request/response to a JSON Lines file |
| `-h`, `--help` | Show help |

---

## Suite File Structure

```yaml
name: My API Suite           # required
base_url: https://api.example.com  # required; prepended to all step URLs
variables:                   # optional; key/value pairs available as {{var}}
  user_id: 42
on_failure: stop             # optional; "stop" (default) or "continue"

steps:
  - ...
```

---

## Step Structure

```yaml
- name: Step Name            # required; display label
  method: GET                # required; HTTP method (case-insensitive)
  url: /path/{{variable}}    # required; appended to base_url
  headers:                   # optional
    Authorization: "Bearer {{token}}"
    Content-Type: application/json
  body:                      # optional; sent as JSON
    key: value
  expect:                    # optional; assertions to run
    status: 200
    body:
      field: expected_value
    headers:
      content-type: "!string"
  capture:                   # optional; extract values for later steps
    var_name: dot.path
  on_failure: continue       # optional; overrides suite-level on_failure
```

---

## Variables & Interpolation

Variables are referenced with `{{variable_name}}` (Jinja2 syntax) in `url`, `headers`, `body`, and `capture` paths.

**Sources (merged in this order, later wins):**
1. `variables:` block in the suite file
2. `--var KEY=VALUE` CLI flags

An undefined variable raises an error immediately (strict mode).

```yaml
variables:
  env: production

steps:
  - name: Get Status
    method: GET
    url: /{{env}}/status
```

```bash
apitester suite.yaml --var env=staging
```

---

## Captures

Extract values from a response body and store them as variables for later steps.

- Dot-notation paths traverse nested objects: `user.address.city`
- Integer segments index into arrays: `results.0.id`
- Captures only run **after all assertions pass**

```yaml
- name: Login
  method: POST
  url: /login
  body:
    email: user@example.com
    password: secret
  expect:
    status: 200
  capture:
    token: session_token        # stores response body's "session_token" field
    user_id: user.id            # nested path

- name: Get Profile
  method: GET
  url: /users/{{user_id}}
  headers:
    Authorization: "Bearer {{token}}"
```

---

## Assertions (`expect`)

### Status

```yaml
expect:
  status: 200
```

### Body

Keys are dot-notation paths into the JSON response body. Values are either a literal (exact match) or a **directive**.

```yaml
expect:
  body:
    message: "login successful"   # exact match
    id: "!number"
    "items.0.name": "!string"
    active: "!bool"
    tags: "!array"
    address: "!object"
    title: "!exists"
    description: "!contains:hello"
    email: "!regex:^[^@]+@[^@]+$"
```

#### Body Directives

| Directive | Passes when |
|---|---|
| `!exists` | Field is present (any value) |
| `!string` | Value is a string |
| `!number` | Value is an integer or float (not bool) |
| `!bool` | Value is `true` or `false` |
| `!array` | Value is a JSON array |
| `!object` | Value is a JSON object |
| `!contains:TEXT` | Value is a string containing `TEXT` |
| `!regex:PATTERN` | Value is a string matching regex `PATTERN` |
| any other value | Exact equality match |

### Headers

Same directives apply to response headers.

```yaml
expect:
  headers:
    content-type: "!contains:application/json"
    x-request-id: "!exists"
```

---

## Failure Behaviour

Controls what happens when a step fails or errors.

| Value | Behaviour |
|---|---|
| `stop` | Abort the suite immediately (default) |
| `continue` | Mark the step as failed, keep running |

Set at suite level, per-step, or via CLI:

```yaml
on_failure: continue   # suite level

steps:
  - name: Optional Check
    on_failure: continue  # step level overrides suite
    ...
```

```bash
apitester suite.yaml --on-failure continue   # overrides everything
```

---

## Logging

`--log-file PATH` appends one JSON object per step (JSON Lines format):

```json
{"suite": "My Suite", "step": "Login", "request": {...}, "response": {...}}
```

---

## Full Example

```yaml
name: Auth API Suite
base_url: https://api.example.com
variables:
  admin_email: admin@example.com
on_failure: stop

steps:
  - name: Login
    method: POST
    url: /login
    body:
      email: "{{admin_email}}"
      password: "{{admin_password}}"
    expect:
      status: 200
      body:
        message: "login successful"
        session_token: "!string"
    capture:
      token: session_token

  - name: List Users
    method: GET
    url: /users
    headers:
      Authorization: "Bearer {{token}}"
    expect:
      status: 200
      body:
        "0.id": "!number"
        "0.email": "!string"
    capture:
      first_user_id: 0.id

  - name: Get User
    method: GET
    url: /users/{{first_user_id}}
    headers:
      Authorization: "Bearer {{token}}"
    expect:
      status: 200
      body:
        id: "!number"
        email: "!string"
        role: "!exists"
```

Run it:

```bash
apitester auth_suite.yaml --var admin_password=secret --log-file run.log
```
