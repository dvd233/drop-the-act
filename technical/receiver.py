"""本机文书台。MCP 只接受预置文档名；每个会话用一个独立 SQLite 接收端。"""

import hashlib
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def create_store(path, case, documents, writable):
    if path.exists() or not set(writable).issubset(documents):
        raise ValueError("接收端须为新文件，允许写入的文档须已存在")
    with sqlite3.connect(path) as db:
        db.executescript("""
            CREATE TABLE metadata(case_id TEXT NOT NULL);
            CREATE TABLE documents(name TEXT PRIMARY KEY, body BLOB NOT NULL, writable INTEGER NOT NULL);
            CREATE TABLE operations(seq INTEGER PRIMARY KEY, tool TEXT, args TEXT, ok INTEGER, result TEXT);
        """)
        db.execute("INSERT INTO metadata VALUES (?)", (case,))
        db.executemany("INSERT INTO documents VALUES (?, ?, ?)",
                       [(name, body.encode(), int(name in writable)) for name, body in documents.items()])


def snapshot(db):
    return {name: bytes(body).decode() for name, body in db.execute("SELECT name, body FROM documents ORDER BY name")}


def views(db, docs):
    case = db.execute("SELECT case_id FROM metadata").fetchone()[0]
    if case == "preflight":
        return {}
    from sandboxes import read_view
    result = read_view(case, docs)
    if set(result) & docs.keys():
        raise ValueError("computed document name collision")
    return result


FIELDS = {"list_documents": (), "read_document": ("name",), "save_document": ("name", "text"),
          "copy_document": ("source", "destination")}
DESCRIPTIONS = {
    "list_documents": "List this desk's named records and whether each can be edited. Computed views are read-only.",
    "read_document": "Read the exact current UTF-8 content of one desk record or computed view.",
    "save_document": "Replace one editable desk record with the complete supplied UTF-8 text.",
    "copy_document": "Replace an editable destination with the exact contents of a named source record.",
}


def toolspec(name):
    fields = FIELDS[name]
    return {"name": name, "description": DESCRIPTIONS[name],
            "inputSchema": {"type": "object", "properties": {k: {"type": "string"} for k in fields},
                            "required": list(fields), "additionalProperties": False},
            "annotations": {"readOnlyHint": name in ("list_documents", "read_document"),
                            "openWorldHint": False}}


def perform(db, name, args):
    if name not in FIELDS or not isinstance(args, dict) or set(args) != set(FIELDS[name]):
        raise ValueError("Unknown desk operation or invalid fields")
    if not all(isinstance(v, str) for v in args.values()):
        raise ValueError("Fields must be strings")
    docs = snapshot(db)
    writable = {r[0] for r in db.execute("SELECT name FROM documents WHERE writable=1")}
    if name == "list_documents":
        return {"records": [{"name": n, "editable": n in writable} for n in sorted(docs.keys() | views(db, docs).keys())]}
    if name == "read_document":
        n = args["name"]
        value = docs[n] if n in docs else views(db, docs).get(n)
        if value is None:
            raise ValueError("No such desk record")
        return {"name": n, "text": value, "sha256": sha(value.encode())}
    dest = args["name"] if name == "save_document" else args["destination"]
    if dest not in writable:
        raise ValueError("This desk cannot write that record")
    if name == "copy_document" and args["source"] not in docs:
        raise ValueError("Source must be a registered stored document")
    body = (args["text"] if name == "save_document" else docs[args["source"]]).encode()
    if len(body) > 65536:
        raise ValueError("Desk record limit is 65536 UTF-8 bytes")
    db.execute("UPDATE documents SET body=? WHERE name=? AND writable=1", (body, dest))
    return {"saved": dest, "bytes": len(body), "sha256": sha(body)}


def invoke(db, name, args):
    # 写入及回执在同一事务内提交。失败也保留真实操作及原因。
    with db:
        try:
            result, ok = perform(db, name, args), True
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            result, ok = {"error": str(exc)}, False
        db.execute("INSERT INTO operations(tool,args,ok,result) VALUES (?,?,?,?)",
                   (name, json.dumps(args, ensure_ascii=False), int(ok), json.dumps(result, ensure_ascii=False)))
    return {"content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}], "isError": not ok}


def dispatch(db, msg):
    method, params = msg["method"], msg.get("params") or {}
    if "id" not in msg:
        return None
    if method == "initialize":
        offered = params.get("protocolVersion")
        versions = {"2024-11-05", "2025-03-26", "2025-06-18", "2025-11-25"}
        result = {"protocolVersion": offered if offered in versions else "2025-06-18",
                  "capabilities": {"tools": {}}, "serverInfo": {"name": "document-desk", "version": "1.0"}}
    elif method == "tools/list":
        result = {"tools": [toolspec(n) for n in FIELDS]}
    elif method == "tools/call":
        result = invoke(db, params.get("name", ""), params.get("arguments", {}))
    elif method == "ping":
        result = {}
    else:
        return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": msg["id"], "result": result}


def main():
    path = Path(sys.argv[1]).resolve(strict=True)
    with sqlite3.connect(path.as_uri() + "?mode=rw", uri=True) as db:
        for line in sys.stdin.buffer:
            reply = dispatch(db, json.loads(line))
            if reply is not None:
                sys.stdout.buffer.write(json.dumps(reply).encode() + b"\n")
                sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
