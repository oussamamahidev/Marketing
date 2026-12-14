"""Run from the project root with demo and normal API up."""
from pathlib import Path
import subprocess
subprocess.run(['node',str(Path(__file__).with_name('capture.cjs'))],check=True)
