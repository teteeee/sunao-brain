"""Rebuildable local index. The original Markdown remains authoritative."""

import hashlib, json, os, sqlite3, tempfile
from pathlib import Path
import router


def fingerprint(path):
    s = path.stat()
    return [s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def manifest(root, kinds):
    return {
        str(p.relative_to(root)): fingerprint(p)
        for k in kinds
        for p in sorted((root / k).glob("*.md"))
    }


def rebuild(root, files, read):
    fd, temp = tempfile.mkstemp(dir=root)
    os.close(fd)
    db = sqlite3.connect(temp)
    try:
        db.executescript(
            """
        CREATE TABLE manifest(snapshot TEXT);
        CREATE TABLE notes(id TEXT PRIMARY KEY, path TEXT, scope TEXT, meta TEXT, summary TEXT, body_norm TEXT, fields TEXT, digest TEXT);
        CREATE INDEX by_scope ON notes(scope);
        """
        )
        db.execute("INSERT INTO manifest VALUES (?)", (json.dumps(files),))
        for name in files:
            path = root / name
            m, b = read(path)
            summary = m.get("summary") or m["key"]
            attrs = [v for values in m.get("facets", {}).values() for v in values]
            fields = router.norm(" ".join([m["key"], summary, *attrs]))
            digest = hashlib.sha256(router.norm(b).encode()).hexdigest()
            revision = hashlib.sha256(
                json.dumps([m, b], sort_keys=True).encode()
            ).hexdigest()[:16]
            uid = f"{path.parent.name}:{path.stem}:{revision}"
            db.execute(
                "INSERT INTO notes VALUES (?,?,?,?,?,?,?,?)",
                (
                    uid,
                    name,
                    m["scope"],
                    json.dumps(m),
                    summary,
                    router.norm(b),
                    fields,
                    digest,
                ),
            )
        db.commit()
    finally:
        db.close()
    os.replace(temp, root / ".search-v4.sqlite")


def connect(root, kinds, read):
    path = root / ".search-v4.sqlite"
    files = manifest(root, kinds)

    def open_db():
        db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        return db

    if path.exists():
        db = open_db()
        try:
            if (
                json.loads(db.execute("SELECT snapshot FROM manifest").fetchone()[0])
                == files
            ):
                return db
        except (sqlite3.DatabaseError, ValueError, TypeError):
            pass
        db.close()
    rebuild(root, files, read)
    return open_db()


def candidates(db, scope, terms, expanded, filters, tags, strict, review):
    scopes = router.visible(scope)
    where = ["scope IN (" + ",".join("?" for _ in scopes) + ")"]
    params = list(scopes)
    if (
        not terms
        and not expanded
        and not filters
        and not tags
        and scope != router.UNIVERSAL
    ):
        where.append("scope != ?")
        params.append(router.UNIVERSAL)

    def matches(words, column):
        params.extend(sorted(words))
        return "+".join(f"(instr({column},?)>0)" for _ in words) or "0"

    direct = matches(terms, "body_norm || ' ' || fields")
    aliases = matches(expanded, "body_norm || ' ' || fields")
    attrs = matches(terms, "fields")
    sql = f"""WITH permitted AS (SELECT * FROM notes WHERE {' AND '.join(where)})
        SELECT id,path,meta,summary,digest,({direct}) AS hits,({aliases}) AS expanded,({attrs}) AS attrs
        FROM permitted"""
    if terms or expanded:
        sql += " WHERE hits>0" if strict else " WHERE hits>0 OR expanded>0"
    for row in db.execute(sql, params):
        m = json.loads(row["meta"])
        if not router.compatible(m, filters, tags):
            continue
        # Do not widen the old v3 cross-project tag boundary.
        if (
            m["scope"] == router.UNIVERSAL
            and (m.get("schema", 1) < 4 or m.get("legacy_tag_gate"))
            and not tags
            and not review
        ):
            continue
        yield row, m
