# Database Testing Guide (Draft)

> **Status:** Contributor-prepared draft based on [Mozark Optics PR #752](https://github.com/mozarkai/optics-framework/pull/752), branch `21prnv:feat/db-testing`, as reviewed on 2026-12-01. This is not yet official Optics documentation. Confirm the final configuration and behavior against the merged implementation before publishing.

## 1. What database checks add

A UI test can confirm that an action appears to succeed on screen. A database assertion can also check whether the expected state was persisted in the application's database.

The database keywords proposed in PR #752 run within the same Optics test session as the other test steps. This lets a test perform an application action and then query the configured database in sequence.

The feature is intended for checking application state. It is not a database administration or data-migration tool.

## 2. Requirements

The PR implementation specifies:

- Python 3.12 or later, consistent with the current project package metadata.
- The Optics Framework package.
- The optional SQLAlchemy dependency.
- The database's SQLAlchemy driver when the selected database requires one.

Install the SQLAlchemy extra:

```bash
pip install "optics-framework[sqlalchemy]"
```

SQLite is supported by SQLAlchemy without installing a separate database driver. For PostgreSQL, for example, the URL can use the `psycopg` dialect:

```text
postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

Install the matching driver separately, following the SQLAlchemy dialect's installation instructions. Other databases require their corresponding SQLAlchemy-compatible driver.

## 3. Configure the database

Add a `databases` list to the project's `config.yaml`:

```yaml
databases:
  - sqlalchemy:
      enabled: true
      url: ${APP_DB_URL}
```

Set `APP_DB_URL` in the environment in which Optics runs. Do not put real credentials in a committed YAML file.

Example environment values:

**SQLite**

```text
APP_DB_URL=sqlite:////absolute/path/to/app.db
```

**PostgreSQL**

```text
APP_DB_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/DATABASE
```

The PR uses the same environment-variable expansion convention as other project configuration values. Keep the database URL in an environment variable or an approved secret store, and ensure it is available to the Optics process.

The PR description specifies one enabled database entry per project. Named/multiple database selection is not part of the proposed feature.

## 4. Run Query

Use `Run Query` to execute a read query.

- A result containing exactly one row and one column is returned as a single value.
- Other result shapes are returned as a list of row objects (column names mapped to values).
- Use `store_as=name` to make the result available to later steps as `${name}`.

Example:

```text
- Run Query "SELECT count(*) FROM todos" store_as=todo_count
```

The value can then be referenced by a later test step as `${todo_count}`.

## 5. Assert Query

Use `Assert Query` when the test must verify one database value.

The query must return exactly one row and one column. The expected value may be an exact value or a comparison expression.

Supported comparison operators in the PR implementation:

| Operator | Meaning |
|---|---|
| `==` | Equal |
| `!=` | Not equal |
| `>` | Greater than |
| `>=` | Greater than or equal |
| `<` | Less than |
| `<=` | Less than or equal |

If no operator is supplied, equality is used.

Example:

```text
- Assert Query "SELECT count(*) FROM todos" ">= 1"
```

### Polling and timeout

The proposed implementation retries the query every half second because an application's database write may complete shortly after the preceding UI step returns.

- Default timeout: 5 seconds.
- A custom timeout is expressed in seconds.
- A timeout of `0` performs one attempt.
- A query that returns no rows is treated as not matching yet.
- If the value does not match before the timeout, the assertion fails.

Example:

```text
- Assert Query "SELECT count(*) FROM todos" ">= 1" 10
```

This example allows up to 10 seconds for the expected value to appear.

## 6. Combine UI actions and database assertions

A typical flow records the database value before an action, performs the action, and checks the new value afterward.

The following is adapted from the example in PR #752:

```text
- Run Query "SELECT count(*) FROM todos WHERE title = '${todo_text}'" store_as=rows_before
- Evaluate ${rows_after} "${rows_before} + 1"
- Enter Text ${todo_input} ${todo_text}
- Press Element ${add_button}
- Assert Presence ${todo_text}
- Assert Query "SELECT count(*) FROM todos WHERE title = '${todo_text}'" ${rows_after}
```

This checks both the visible UI result and the persisted database state. Use test-controlled values for query text; do not interpolate untrusted external input into SQL.

## 7. Reports and result codes

The PR implementation proposes a `db_queries.json` file in the execution output directory. Each query entry records information such as:

- Keyword and SQL statement.
- Expected value, when applicable.
- Row count and a preview of up to the first 20 rows.
- Number of attempts and duration.
- Pass, fail or error status.
- Error details, when present.

The report summary includes total, pass, fail and error counts. Query keyword outcomes are also included in the JUnit report.

The PR describes these database error codes:

| Code | Meaning |
|---|---|
| `E1001` | Database connection/setup failure |
| `E1002` | Query failed or returned an unsupported result shape |
| `E1003` | Query value did not match the expected value before timeout |

Do not treat the JSON report's 20-row preview as the full query result. The report preview is bounded; the actual `Run Query` result contract is separate.

## 8. Security and operational precautions

Database checks should use a dedicated test database or a database account with only the minimum permissions required.

**Important review note:** PR #752 describes the feature as read-only, but its review raised a concern that checking whether a statement returns rows and relying on connection close/rollback may not prevent every write or DDL side effect across database engines. Until the maintainer resolves and verifies that concern, do not rely on the keyword implementation alone as a write-protection boundary.

Recommended precautions:

1. Use a dedicated test database with disposable or reproducible data.
2. Use database-enforced read-only credentials/permissions wherever possible.
3. Never use production credentials for exploratory tests.
4. Keep database URLs and passwords out of source control, screenshots, logs and issue comments.
5. Avoid placing sensitive personal or business data in query results or reports.
6. Do not allow untrusted users to supply SQL or database connection strings.

The PR explicitly keeps database configuration out of `optics serve`, `optics mcp` and the Optics facade so a remote caller cannot choose which database the server connects to. Do not assume database testing is available through those remote interfaces.

## 9. Current scope and limitations in PR #752

The following limitations are stated in the PR description:

- One database per project; named databases are not supported.
- No keyword to seed or clean up test data.
- User-facing documentation is a follow-up item.
- The database keywords are registered for the CSV/YAML runner and Optics live.
- SQLAlchemy provides the engine layer for supported SQL databases, with the appropriate dialect driver installed separately.

The PR is still under review. Its configuration shape, behavior, security guarantees and supported execution paths may change before merge.

## 10. References

- [PR #752 — feat(database): check the application's database from a test](https://github.com/mozarkai/optics-framework/pull/752)
- [SQLAlchemy documentation](https://docs.sqlalchemy.org/)
- [SQLAlchemy database URLs](https://docs.sqlalchemy.org/en/20/core/engines.html#database-urls)

---

**Contributor note:** This draft is intended for maintainer review. It should be moved into the upstream documentation structure and revised against the final merged implementation before being presented as official user guidance.
