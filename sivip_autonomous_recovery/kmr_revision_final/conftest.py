from pathlib import Path
import sys
root = Path(__file__).resolve().parent
sys.path[:0] = [str(root / name) for name in ('.deps','audit','work')]
