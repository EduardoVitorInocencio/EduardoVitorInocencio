"""Testes leves para a configuração e a determinismo do gerador."""

from __future__ import annotations

import hashlib
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / '.github' / 'scripts' / 'build_profile.py'
SPEC = importlib.util.spec_from_file_location('build_profile', SCRIPT)
assert SPEC and SPEC.loader
BUILD_PROFILE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUILD_PROFILE
SPEC.loader.exec_module(BUILD_PROFILE)


class ProfileGeneratorTests(unittest.TestCase):
    """Confere contratos básicos sem depender de bibliotecas externas."""

    def test_profile_json_is_valid_and_centralized(self) -> None:
        profile = BUILD_PROFILE.load_profile()
        self.assertEqual(profile['profile']['login'], 'EduardoVitorInocencio')
        self.assertEqual(len(profile['profile']['contacts']), 4)
        self.assertGreater(len(profile['projects']), 0)
        self.assertGreater(len(profile['tracks']), 0)

    def test_invalid_profile_has_actionable_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'profile.json'
            path.write_text('{}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'seção profile'):
                BUILD_PROFILE.load_profile(path)

    def test_generation_is_deterministic(self) -> None:
        BUILD_PROFILE.generate_profile()
        generated = [ROOT / 'README.md', ROOT / '.github' / 'scripts' / 'hero-contact.html']
        generated += sorted((ROOT / 'src' / 'ascii').glob('*.svg'))

        def snapshot() -> dict[str, str]:
            return {
                str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                for path in generated
            }

        first = snapshot()
        BUILD_PROFILE.generate_profile()
        self.assertEqual(first, snapshot())


if __name__ == '__main__':
    unittest.main()
