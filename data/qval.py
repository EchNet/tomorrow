import json
from pathlib import Path


def main():
  path = Path("questions.json")
  data = json.loads(path.read_text())

  # Build maps
  ids = {node["id"] for node in data if "id" in node}
  referenced = set()
  referential_errors = []

  for node in data:
    answers = node.get("answers", {})
    for ans_key, ans_val in answers.items():
      nxt = ans_val.get("next")
      if nxt:
        referenced.add(nxt)
        if nxt not in ids:
          referential_errors.append((node["id"], nxt))

  # Derive counts and roots
  question_nodes = [n for n in data if "answers" in n]
  roots = [n["id"] for n in data if n["id"] not in referenced]

  # Print results
  print(f"Total nodes: {len(data)}")
  print(f"Question nodes: {len(question_nodes)}")
  print(f"Referential errors: {len(referential_errors)}")
  for nid, bad in referential_errors:
    print(f"  {nid} → {bad} (missing target)")
  print(f"Root nodes ({len(roots)}): {', '.join(roots)}")


if __name__ == "__main__":
  main()
