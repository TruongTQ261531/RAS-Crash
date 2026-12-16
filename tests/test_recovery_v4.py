from pathlib import Path
import subprocess,sys,unittest

class RecoveryV4(unittest.TestCase):
    def test_public_evidence(self):
        root=Path(__file__).resolve().parents[1]/'docs'/'research'/'recovery_v4'
        subprocess.run([sys.executable,'check.py'],cwd=root,check=True,timeout=30)
