"""Execute versioned notebooks and save evaluated copies to the data directory."""

from pathlib import Path

import nbformat
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / "data" / "processed" / "notebooks"
    output.mkdir(parents=True, exist_ok=True)
    for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
        notebook = nbformat.read(path, as_version=4)
        client = NotebookClient(
            notebook, timeout=150, kernel_name="python3", resources={"metadata": {"path": str(ROOT)}}
        )
        nbformat.write(client.execute(), output / path.name)
        print(f"Executed {path.name}")


if __name__ == "__main__":
    main()
