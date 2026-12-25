"""Simulate local deployment and rollback without UE or player data."""
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import InstallLevels as app


class InstallTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.live = self.root / app.GAME
        self.stage = self.root / 'candidate'
        for root, files in [(self.live, ['Windows/LAN-Dolacz.bat','Windows/LAN-Host.bat','Windows/LAN.txt',
                                         'Windows/Bohater.txt','WYTYCZNE-INTERFEJSU.md', 'src/'+app.INI, app.SAVED/'player.sav']),
                             (self.stage, ['src/'+app.INI, 'build/Windows/START-Dzikie-Ziemie.bat',
                                           'build/Windows/SurvivalStarter.exe','build/Windows/SurvivalStarter/Binaries/Win64/SurvivalStarter.exe',
                                           Path('build')/app.SAVED/'qa.sav'])]:
            for name in files:
                f = root / name
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b'precious')
        (self.live / '.dz-managed').write_text(app.BASE)

    def simulate(self, result):
        with patch.object(app, 'inactive'), patch.object(app, 'git', side_effect=[app.BASE, '', result]):
            app.promote(self.root, self.stage, 'next', '123-1')

    def test_promote(self):
        self.simulate('next')
        self.assertEqual(app.inventory(self.live/app.SAVED), app.inventory(self.root/'Previous-123-1'/app.SAVED))
        self.assertEqual(list(app.inventory(self.live/app.SAVED)), [Path('player.sav')])
        self.assertEqual((self.live/'.dz-managed').read_text().strip(), 'next')

    def test_rollback(self):
        with self.assertRaisesRegex(ValueError, 'verification failed'):
            self.simulate('unexpected')
        self.assertEqual((self.live/'.dz-managed').read_text(), app.BASE)
        self.assertEqual((self.live/app.SAVED/'player.sav').read_bytes(), b'precious')
