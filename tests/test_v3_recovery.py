"""Offline, public evidence checks for the existing unittest discovery workflow."""
from pathlib import Path
import subprocess
import sys
import unittest

BASE=Path(__file__).resolve().parents[1]/'docs'/'research'/'recovery_v3'

class RecoveryEvidenceTest(unittest.TestCase):
    def test_v3_evidence(self):
        for command in [('recovery_checks.py','--self-test'),('reference_contract.py',),('check_results.py',)]:
            subprocess.run([sys.executable,*command],cwd=BASE,check=True,timeout=45)
