"""Convert the map worker's JSON schema to Rojo's model.json schema."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
source = ROOT / "assets" / "day4" / "World.model.json"
output = ROOT / "World.rojo.json"
data = json.loads(source.read_text(encoding="utf-8"))


def convert(node):
    if isinstance(node, dict):
        return {("ClassName" if key == "$className" else key): convert(value) for key, value in node.items()}
    if isinstance(node, list):
        return [convert(value) for value in node]
    return node


output.write_text(json.dumps(convert(data), indent=2) + "\n", encoding="utf-8")
print(f"Wrote {output}")
