#!/usr/bin/env bash
set -euo pipefail

API_REPO="https://github.com/Margesh06/optics-framework.git"
DB_REPO="https://github.com/21prnv/optics-framework.git"
API_SHA="033b3c559d3fb114ed3fcaff818279aa63825ec1"
DB_SHA="ccf56930fc31c6581f59f77d2b09a4ad19cda2e7"
OPTICS_DIR="${OPTICS_DIR:-/tmp/optics-combined}"
EVIDENCE_DIR="${EVIDENCE_DIR:-${GITHUB_WORKSPACE:-$PWD}/demo/artifacts/combined}"

rm -rf "$OPTICS_DIR"
mkdir -p "$EVIDENCE_DIR"

git clone "$API_REPO" "$OPTICS_DIR"
git -C "$OPTICS_DIR" checkout --detach "$API_SHA"
git -C "$OPTICS_DIR" remote add database-pr "$DB_REPO"
git -C "$OPTICS_DIR" fetch database-pr "$DB_SHA"
git -C "$OPTICS_DIR" config user.name "github-actions[bot]"
git -C "$OPTICS_DIR" config user.email "41898282+github-actions[bot]@users.noreply.github.com"

MERGE_BASE="$(git -C "$OPTICS_DIR" merge-base "$API_SHA" FETCH_HEAD)"
printf '%s\n' "$MERGE_BASE" > "$EVIDENCE_DIR/merge-base.txt"

set +e
git -C "$OPTICS_DIR" merge --no-commit --no-ff FETCH_HEAD
MERGE_STATUS=$?
set -e

CONFLICTS=()
if [ "$MERGE_STATUS" -ne 0 ]; then
  mapfile -t CONFLICTS < <(git -C "$OPTICS_DIR" diff --name-only --diff-filter=U)
  for path in "${CONFLICTS[@]}"; do
    case "$path" in
      CLAUDE.md|poetry.lock|optics_framework/common/config_handler.py|optics_framework/common/error.py|optics_framework/common/execution.py|optics_framework/common/optics_builder.py|optics_framework/common/session_manager.py|optics_framework/helper/live.py)
        git -C "$OPTICS_DIR" checkout --ours -- "$path"
        git -C "$OPTICS_DIR" add "$path"
        ;;
      *)
        echo "Unreviewed merge conflict: $path" >&2
printf '%s\n' "${CONFLICTS[@]:-No merge conflicts}" > "$EVIDENCE_DIR/resolved-conflicts.txt"
        exit 2
        ;;
    esac
  done
fi
printf '%s\n' "${CONFLICTS[@]:-No merge conflicts}" > "$EVIDENCE_DIR/resolved-conflicts.txt"

# Preserve the API prototype's newer Config validation and permission handling.
# Carry over only the database config field/registration if Git could not
# auto-merge those additions.
python - "$OPTICS_DIR/optics_framework/common/config_handler.py" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
field = "    databases: List[Dict[str, DependencyConfig]] = Field(default_factory=list)\n"
if field not in source:
    anchor = "    llm_models: List[Dict[str, DependencyConfig]] = Field(default_factory=list)\n"
    if anchor not in source:
        raise SystemExit("Cannot safely add the database config field: Config anchor not found")
    source = source.replace(anchor, anchor + field, 1)

start = source.find("DEPENDENCY_KEYS: List[str] = [")
if start < 0:
    raise SystemExit("Cannot safely register database config: DEPENDENCY_KEYS not found")
end = source.find("\n    ]", start)
block = source[start:end]
if '"databases"' not in block and "'databases'" not in block:
    anchor = '"llm_models"'
    if anchor not in block:
        anchor = "'llm_models'"
    if anchor not in block:
        raise SystemExit("Cannot safely register database config: llm_models anchor not found")
    absolute = start + block.index(anchor) + len(anchor)
    tail = source[absolute:]
    leading = len(tail) - len(tail.lstrip())
    if tail[leading:].startswith(","):
        absolute += leading + 1
        insertion = "\n        \"databases\","
    else:
        insertion = ",\n        \"databases\""
    source = source[:absolute] + insertion + source[absolute:]

path.write_text(source)
PY

# Port the database capability into the newer API prototype architecture.
# The older database PR registers keywords directly in execution.py and live.py.
# This prototype centralizes project-runner registration in api/keywords.py,
# so the database keyword is registered there instead. Live support is not
# claimed by this experiment.
python - "$OPTICS_DIR" <<'PY'
from pathlib import Path
import sys

root = Path(sys.argv[1])

def replace_once(path, old, new, label):
    file = root / path
    source = file.read_text()
    if new in source:
        return
    if old not in source:
        raise SystemExit(f"Cannot safely port {label}: anchor missing in {path}")
    file.write_text(source.replace(old, new, 1))

# Error taxonomy: keep the API prototype's newer ErrorSpec registry.
replace_once(
    "optics_framework/common/error.py",
    '    GENERAL = "general"\n',
    '    GENERAL = "general"\n    DATABASE = "database"\n',
    "database error category",
)
replace_once(
    "optics_framework/common/error.py",
    '    E0901 = "E0901"\n',
    '    E0901 = "E0901"\n\n    # Database issues\n    E1001 = "E1001"\n    E1002 = "E1002"\n    E1003 = "E1003"\n',
    "database error codes",
)
replace_once(
    "optics_framework/common/error.py",
    '     "Add the element to the elements file of the project."),\n)',
    '     "Add the element to the elements file of the project."),\n'
    '    (Code.E1001, Category.DATABASE, 500, "Cannot connect to the database", None),\n'
    '    (Code.E1002, Category.DATABASE, 500, "Database query failed", None),\n'
    '    (Code.E1003, Category.DATABASE, 500, "Database query result did not match", None),\n)',
    "database error specifications",
)

# Builder: use the API prototype's current InstanceFallback and typing conventions.
replace_once(
    "optics_framework/common/optics_builder.py",
    "from pydantic import BaseModel\n",
    "from pydantic import BaseModel, Field\n",
    "builder Field import",
)
replace_once(
    "optics_framework/common/optics_builder.py",
    "from optics_framework.common.llm_interface import LLMInterface\n",
    "from optics_framework.common.llm_interface import LLMInterface\n"
    "from optics_framework.common.database_interface import DatabaseInterface\n",
    "database interface import",
)
replace_once(
    "optics_framework/common/optics_builder.py",
    "    LLMFactory,\n)",
    "    LLMFactory,\n    DatabaseFactory,\n)",
    "database factory import",
)
replace_once(
    "optics_framework/common/optics_builder.py",
    "    llm_config: Optional[str | List[str | Dict] | List[Dict[Any, Any]]] = None\n",
    "    llm_config: Optional[str | List[str | Dict]] = None\n"
    "    database_config: List[Dict[Any, Any]] = Field(default_factory=list)\n",
    "database builder config",
)
replace_once(
    "optics_framework/common/optics_builder.py",
    '        self.config.llm_config = self.normalise_config(config)\n        return self\n\n    # Instantiation methods\n',
    '        self.config.llm_config = self.normalise_config(config)\n        return self\n\n'
    '    def add_database(self, config: List[Dict[Any, Any]]) -> "OpticsBuilder":\n'
    '        self.config.database_config = config\n'
    '        return self\n\n'
    '    # Instantiation methods\n',
    "database builder registration",
)
replace_once(
    "optics_framework/common/optics_builder.py",
    '        return self._instances.get("llm", None)\n\n    def build(self, cls: Type[T]) -> T:\n',
    '        return self._instances.get("llm", None)\n\n'
    '    def get_database(self) -> DatabaseInterface:\n'
    '        """The project database, connected on first use."""\n'
    '        if "database" not in self._instances:\n'
    '            configs = self.config.database_config\n'
    '            if len(configs) != 1:\n'
    '                found = "none is" if not configs else f"{len(configs)} are"\n'
    '                raise OpticsError(\n'
    '                    Code.E0501,\n'
    '                    message=f"Database keywords need exactly one enabled entry under \\\'databases\\\' in config.yaml, and {found}.",\n'
    '                )\n'
    '            self._instances["database"] = DatabaseFactory.get_database(configs[0])\n'
    '        return self._instances["database"]\n\n'
    '    def close_database(self) -> None:\n'
    '        database = self._instances.pop("database", None)\n'
    '        if database is not None:\n'
    '            database.close()\n\n'
    '    def build(self, cls: Type[T]) -> T:\n',
    "database builder lifecycle",
)

# Session: initialize the configured database and close it at session teardown.
replace_once(
    "optics_framework/common/session_manager.py",
    '        enabled_llm_configs = _get_enabled_config_list(self.config, "llm_models")\n',
    '        enabled_llm_configs = _get_enabled_config_list(self.config, "llm_models")\n'
    '        enabled_database_configs = _get_enabled_config_list(self.config, "databases")\n',
    "session database config",
)
replace_once(
    "optics_framework/common/session_manager.py",
    '        self.optics.add_llm(enabled_llm_configs)\n',
    '        self.optics.add_llm(enabled_llm_configs)\n'
    '        self.optics.add_database(enabled_database_configs)\n',
    "session database builder",
)
replace_once(
    "optics_framework/common/session_manager.py",
    '            session.inline_templates.clear()\n',
    '            session.inline_templates.clear()\n'
    '            try:\n'
    '                session.optics.close_database()\n'
    '            except Exception as e:\n'
    '                internal_logger.warning("Failed to close the database: %s", e)\n',
    "session database cleanup",
)

# Project runner: register Database beside the other keywords in the shared builder.
replace_once(
    "optics_framework/api/keywords.py",
    "from optics_framework.api.action_keyword import ActionKeyword\n",
    "from optics_framework.api.action_keyword import ActionKeyword\n"
    "from optics_framework.api.database import Database\n",
    "Database keyword import",
)
# Keep Database out of KEYWORD_SOURCES so the SDK facade is not extended by this experiment.
replace_once(
    "optics_framework/api/keywords.py",
    "    verifier: Optional[Verifier] = None\n",
    "    verifier: Optional[Verifier] = None\n"
    "    database: Optional[Database] = None\n",
    "keyword bundle database field",
)
replace_once(
    "optics_framework/api/keywords.py",
    "    action_keyword = app_management = verifier = None\n",
    "    action_keyword = app_management = verifier = None\n"
    "    database = session.optics.build(Database)\n"
    "    registry.register(database)\n",
    "project runner database keyword registration",
)
replace_once(
    "optics_framework/api/keywords.py",
    "    return Keywords(registry.keyword_map, flow_control, action_keyword, app_management, verifier)\n",
    "    return Keywords(registry.keyword_map, flow_control, action_keyword, app_management, verifier, database)\n",
    "keyword bundle return",
)

# SQLite DDL is not reliably rolled back by Python sqlite3 transaction semantics.
# Enable SQLite's connection-level read-only guard before executing any user statement.
replace_once(
    "optics_framework/engines/databases/sqlalchemy.py",
    "        with connection:\n            try:\n                # no_parameters:",
    "        with connection:\n            try:\n                if self._engine.dialect.name == \"sqlite\":\n"
    "                    connection.exec_driver_sql(\"PRAGMA query_only = ON\")\n"
    "                # no_parameters:",
    "SQLite query_only guard",
)

print("Ported database wiring and applied the SQLite query_only guard in the temporary validation checkout.")
PY

git -C "$OPTICS_DIR" add \
  optics_framework/common/config_handler.py \
  optics_framework/common/error.py \
  optics_framework/common/optics_builder.py \
  optics_framework/common/session_manager.py \
  optics_framework/api/keywords.py \
  optics_framework/engines/databases/sqlalchemy.py

if git -C "$OPTICS_DIR" rev-parse -q --verify MERGE_HEAD >/dev/null; then
  git -C "$OPTICS_DIR" commit -m "test: combine API and database data-step prototypes"
fi

MERGED_SHA="$(git -C "$OPTICS_DIR" rev-parse HEAD)"
if ! git -C "$OPTICS_DIR" merge-base --is-ancestor "$DB_SHA" HEAD; then
  echo "Database implementation commit is not present in the combined checkout" >&2
  exit 3
fi
git -C "$OPTICS_DIR" status --short > "$EVIDENCE_DIR/merged-tree-status.txt"
git -C "$OPTICS_DIR" log --oneline --decorate -3 > "$EVIDENCE_DIR/combined-source-history.txt"
git -C "$OPTICS_DIR" diff --stat "$API_SHA" HEAD > "$EVIDENCE_DIR/combined-diff-stat.txt"

cat > "$EVIDENCE_DIR/source-revisions.json" <<JSON
{
  "api_prototype": {
    "repository": "Margesh06/optics-framework",
    "ref": "prototype/data-steps",
    "pinned_commit": "$API_SHA"
  },
  "database_implementation": {
    "repository": "21prnv/optics-framework",
    "ref": "feat/db-testing",
    "pinned_commit": "$DB_SHA"
  },
  "merge_base": "$MERGE_BASE",
  "combined_validation_commit": "$MERGED_SHA",
  "integration_method": "temporary CI-only merge; no upstream branch or repository is modified",
  "compatibility_bridge": "preserve the API prototype error model and shared build_keywords path; port database error codes, OpticsBuilder database factory/lifecycle, Session config/cleanup, Config databases field/registration, and runner keyword registration; leave live.py and poetry.lock on the API prototype side; apply SQLite PRAGMA query_only before executing statements as a CI-only regression patch"
}
JSON

echo "Prepared combined Optics source at $MERGED_SHA"
