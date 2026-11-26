import json


def ndjson(obj) -> str:
    return json.dumps(obj, ensure_ascii=False) + "\n"
