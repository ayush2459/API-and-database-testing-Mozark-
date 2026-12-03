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

if [ "$MERGE_STATUS" -ne 0 ]; then
  mapfile -t CONFLICTS < <(git -C "$OPTICS_DIR" diff --name-only --diff-filter=U)
  for path in "${CONFLICTS[@]}"; do
    case "$path" in
      CLAUDE.md|optics_framework/common/config_handler.py)
        git -C "$OPTICS_DIR" checkout --ours -- "$path"
        git -C "$OPTICS_DIR" add "$path"
        ;;
      *)
        echo "Unreviewed merge conflict: $path" >&2
        printf '%s\n' "${CONFLICTS[@]}" > "$EVIDENCE_DIR/unresolved-conflicts.txt"
        exit 2
        ;;
    esac
  done
fi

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
end = source.find("]", start)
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

git -C "$OPTICS_DIR" add optics_framework/common/config_handler.py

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
git -C "$OPTICS_DIR" diff --stat "$MERGE_BASE" HEAD > "$EVIDENCE_DIR/combined-diff-stat.txt"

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
  "compatibility_bridge": "preserve API prototype config validation and add databases config field plus dependency registration only when absent"
}
JSON

echo "Prepared combined Optics source at $MERGED_SHA"
