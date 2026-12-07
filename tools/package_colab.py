"""Package lab sources for uploading to Colab without publishing or including weights/secrets."""
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
FOLDERS = {"assets", "data", "examples", "guide", "labkit", "logix", "notebooks", "results", "steps", "submission", "tests", "tools"}
SUFFIXES = {".py", ".md", ".txt", ".json", ".jsonl", ".ipynb", ".svg", ".html", ".css", ".js"}


def package():
    out = ROOT / "out" / "lab21-colab-source.zip"
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(ROOT.rglob("*")):
            rel = p.relative_to(ROOT)
            if not p.is_file() or any(part.startswith(".") or part == "__pycache__" for part in rel.parts):
                continue
            if p.suffix not in SUFFIXES:
                continue
            if len(rel.parts) > 1 and rel.parts[0] not in FOLDERS:
                continue
            if rel.parts[:2] == ("data", "custom"):
                continue
            z.write(p, rel.as_posix())
    print(out)


if __name__ == "__main__":
    package()
