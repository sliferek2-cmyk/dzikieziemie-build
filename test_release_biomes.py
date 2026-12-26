"""Regression tests for the four habitat acceptance markers."""
from pathlib import Path
import tempfile
import unittest
import ReleaseBiomes as release


class HabitatTest(unittest.TestCase):
    def test_exact_set(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d)/'HeroQA.log'
            for ids in ('0123','123','00123','0124','0122'):
                log.write_text(''.join(f'LogTemp: BiomeGrove id={i} faces=500\n' for i in ids))
                if ids=='0123':
                    release.verify_habitats(log)
                else:
                    with self.assertRaises(ValueError):
                        release.verify_habitats(log)
            log.write_text(''.join(f'BiomeGrove id={i} faces={i}\n' for i in '0123'))
            with self.assertRaises(ValueError):
                release.verify_habitats(log)
