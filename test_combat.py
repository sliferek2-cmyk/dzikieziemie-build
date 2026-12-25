"""Offline regression tests of the Win64 report parser and isolated staging."""
from pathlib import Path
import tempfile
import unittest
import CombatWin64 as qa


class Checks(unittest.TestCase):
    def test_matrix(self):
        """One melee case per rig, three bow finishes and two moving props."""
        self.assertEqual(len(set(qa.CASES)),9)
        for i,(form,bow,kg) in enumerate(qa.CASES):
            text=(f'DuelQA lethal frame=312\nDuelQA rag form={form} contacts=835 fixture=9 rootZ=0\n'
                  f'DuelQA result=PASS form={form}\nDuelQA box impulses=5 travel_cm=1.97 moved=1')
            result=qa.duel_result(text,i)
            self.assertEqual(result['kg'],kg)
            self.assertEqual(result['bow'],i>=4)
            self.assertEqual(result.get('cm'),1.97 if i>=7 else None)
            for tag in ['contacts=835','PASS','lethal'] + (['fixture=9'] if form else []) + (
                    ['impulses=5','moved=1','travel_cm=1.97'] if kg else []):
                with self.assertRaises(ValueError):
                    qa.duel_result(text.replace(tag,'missing'),i)

    def test_copy(self):
        """Avoid carrying an identity, settings, log or player save across tests."""
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/'Windows'
            exe = src/qa.EXE
            exe.parent.mkdir(parents=True)
            exe.write_bytes(b'fixture')
            (src/'Saved').mkdir()
            (src/'Saved/local.ini').write_text('ignore')
            (src/'last.log').touch()
            (src/'other.SAV').touch()
            copy = qa.copy_game(src,Path(tmp)/'Copy')
            self.assertEqual(copy.read_bytes(),b'fixture')
            self.assertEqual([p for p in (Path(tmp)/'Copy').rglob('*') if p.is_file()],[copy])
            self.assertEqual((src/'Saved/local.ini').read_text(),'ignore')

    def test_lan(self):
        """A host must not satisfy the guest checkpoint and the new game cannot satisfy reload."""
        from unittest.mock import patch, Mock
        with tempfile.TemporaryDirectory() as tmp, patch('time.sleep'):
            log=Path(tmp)/'test.log'
            proc=Mock()
            proc.poll.return_value=None
            log.write_text('DZLAN PASS host=0 reload=1 xp=20 level=3 talent=1 attribute=1')
            qa.wait_player(proc,log,False,1)
            for h,r in ((True,1),(False,0)):
                with self.assertRaises(ValueError):
                    qa.wait_player(proc,log,h,r)
