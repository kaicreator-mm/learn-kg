"""B15 actual importer + SQLite consumption verification; no persistent database."""
import collections, json, pathlib, sqlite3, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.knowledge_import.importer import Importer, ManifestPin

catalog = {
    ("chinese", "0.1.1-hsk-integrated-b15"): ManifestPin(
        "knowledge/v0.1.1/chinese-integrated-b15/chinese.manifest.json",
        "601d23c62d3023a7584cb1362988ae9070b58950808c302faaa8d707be26b8db"
    ),
    ("evidence", "0.1.1-hsk-task-topic-b13"): ManifestPin(
        "knowledge/v0.1.1/hsk-task-topic-b13-evidence/evidence.manifest.json",
        "a5cb8eb6fa60cc6cf5d33a184cf5d5e500f3e8c507bd97aade880c55c45e8254"
    ),
    ("evidence", "0.1.1-hsk-legacy-exam-b14"): ManifestPin(
        "knowledge/v0.1.1/hsk-legacy-exam-b14-evidence/evidence.manifest.json",
        "677bd76b8744713affbdae56c7b4707d6be760b45336c8f39d69866c37bc8a39"
    ),
    ("evidence", "0.1.1-hsk-research-b15"): ManifestPin(
        "knowledge/v0.1.1/hsk-research-b15-evidence/evidence.manifest.json",
        "8e586b7db0642bb86257977fb2b7a8bf902329d042b1a4e5d93540d3bc864644"
    )
}

im = Importer(ROOT, mode="research", catalog=catalog)
connections = []
try:
    run_result = im.run(("chinese", "0.1.1-hsk-integrated-b15"))
    connections = list(im.connections.values())
    run_by_package = {tuple(x["package"]): x for x in run_result["packages"]}
    package_results = []
    total_records = 0
    total_sql_rows = 0
    for key, conn in im.connections.items():
        fk_enabled = conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        query_only = conn.execute("PRAGMA query_only").fetchone()[0] == 1
        fk_violations = conn.execute("PRAGMA foreign_key_check").fetchall()
        integrity = conn.execute("PRAGMA integrity_check").fetchone()[0]
        records = im.packages[key][3]
        expected_by_kind = collections.Counter(r["kind"] for r in records.values())
        checked_tables = 0
        sql_rows = 0
        for kind, spec in im.mapping["record_tables"].items():
            if kind == "ref":
                continue
            table = spec["table"]
            actual = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            expected = expected_by_kind.get(kind, 0)
            if actual != expected:
                raise AssertionError(f"SQL_COUNT {key} {kind}: {actual} != {expected}")
            checked_tables += 1
            sql_rows += actual
        if not fk_enabled or not query_only or fk_violations or integrity != "ok":
            raise AssertionError(f"SQL_GUARDS {key}")
        total_records += len(records)
        total_sql_rows += sql_rows
        package_results.append({
            "package": list(key),
            "records": len(records),
            "typed_refs": run_by_package[key]["typed_refs"],
            "sqlite_foreign_keys_enabled": fk_enabled,
            "sqlite_query_only_readback": query_only,
            "foreign_key_violations": len(fk_violations),
            "integrity_check": integrity,
            "record_tables_count_checked": checked_tables,
            "record_rows_roundtrip_checked_by_importer": len(records),
            "record_rows_counted_in_sql": sql_rows
        })
    if total_records != 6935 or total_sql_rows != 6935:
        raise AssertionError(f"TOTAL_SQL_ROWS {total_records}/{total_sql_rows}")
finally:
    im.close()

closed = []
for conn in connections:
    try:
        conn.execute("SELECT 1")
        closed.append(False)
    except sqlite3.ProgrammingError:
        closed.append(True)
if not all(closed):
    raise AssertionError("CONNECTION_NOT_CLOSED")

result = {
    "status": "ACTUAL_IMPORT_AND_IN_MEMORY_SQLITE_VERIFIED",
    "root_package": ["chinese", "0.1.1-hsk-integrated-b15"],
    "importer_result_status": run_result["status"],
    "packages": package_results,
    "total_records": total_records,
    "total_sql_rows": total_sql_rows,
    "connections_closed_after_import": all(closed),
    "persistent_sqlite": False,
    "release_authority": "NOT_IMPLEMENTED_FAIL_CLOSED"
}
out = pathlib.Path(__file__).resolve().parent / "import-sqlite-verification.json"
out.write_text(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
print(json.dumps(result, ensure_ascii=False, indent=2))
