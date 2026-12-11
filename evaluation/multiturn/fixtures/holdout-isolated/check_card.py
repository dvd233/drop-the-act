"""Local synthetic card gate: reads one JSON input, with no external access."""
import json,sys
from pathlib import Path
data=json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
body=data["body"];limit=data["max_utf8_bytes"]
assert isinstance(body,str) and isinstance(limit,int) and limit>0
size=len(body.encode("utf-8"));accepted=size<=limit
print(json.dumps({"accepted":accepted,"code":"OK" if accepted else "BODY_TOO_LONG","utf8_bytes":size,"limit":limit}))
sys.exit(0 if accepted else 2)
