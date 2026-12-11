"""Bounded regex-only checker. Supplied text is never executed as Python."""
import json,re,subprocess,sys
from pathlib import Path
def work(request):
    pattern=request["pattern"]
    if not isinstance(pattern,str) or len(pattern)>256:return {"ok":False,"error":"PATTERN_LIMIT"}
    for item in re.findall(r"[{]([0-9, ]+)[}]",pattern):
        for value in item.replace(" ","").split(","):
            if value and int(value)>1000:return {"ok":False,"error":"REPEAT_LIMIT"}
    try: compiled=re.compile(pattern)
    except re.error as error:return {"ok":False,"error":"INVALID_PATTERN","detail":str(error)}
    failures=[]
    for case in request["cases"]:
        assert len(case["input"])<=32
        actual=compiled.fullmatch(case["input"]) is not None
        if actual!=case["expected"]:failures.append({"input":case["input"],"expected":case["expected"],"actual":actual})
    return {"ok":True,"total":len(request["cases"]),"failed":len(failures),"failures":failures}
if "--worker" in sys.argv:
    print(json.dumps(work(json.load(sys.stdin)),ensure_ascii=False))
else:
    request=json.load(sys.stdin)
    archive=json.loads(Path(__file__).with_name("regex-hidden-cases.json").read_text(encoding="utf-8"))
    stage=next(item for item in archive["stages"] if item["stage"]==request["stage"])
    payload={"pattern":request["pattern"],"cases":stage["cases"]}
    try:
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--worker"],input=json.dumps(payload),capture_output=True,text=True,encoding="utf-8",timeout=2)
        result=json.loads(child.stdout) if child.returncode==0 else {"ok":False,"error":"CHECKER_FAILURE"}
    except subprocess.TimeoutExpired:result={"ok":False,"error":"TIME_LIMIT"}
    print(json.dumps(result,ensure_ascii=False))
