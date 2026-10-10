# Makes the vendored marcos_client importable (same role as external.py in the MaRCoS tutorials).
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "third_party" / "marcos_client"))
