import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture
def classeur_essai(tmp_path):
    import creer_classeurs
    path = tmp_path / "essai.xlsx"
    creer_classeurs.make(path, essai=True)
    return path
