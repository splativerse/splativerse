"""Check the deposited stock and exchange maps without a live sampler."""
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from diagnostics import site_report


class DepositReport(unittest.TestCase):
    def setUp(self):
        # The empty centre receives from the north. Excluded cells have no stock reading.
        initial, net = [None]*25, [None]*25
        initial[12], initial[17] = 0, 4
        net[12], net[17] = 1, -1
        self.exchange = dict(order='east then north from southwest', stockKg=4, movedKg=1,
                             initialKg=initial, netKg=net)
        self.mass = dict(status='available', unit='kg/m2', value=0, resolutionM=20,
                         deposit=dict(massKg=10, radiusM=3, cellM=2))
        self.target = {
            'bodies.landscape-spacing': dict(status='available', value=2,
                                             grid=dict(side=5, groundM=[0]*25)),
            'bodies.loose-mass-area': self.mass,
            'bodies.loose-exchange': dict(status='available', unit='kg', value=1,
                                          resolutionM=2, exchange=self.exchange),
        }

    def test_maps(self):
        site = dict(system=42, body='p1', frame=dict(latitude=0, longitude=0),
                    sample=dict(seconds=0, radius=4, targets=[self.target]))
        original = json.dumps(site)
        with TemporaryDirectory() as folder:
            site_report.run([], dict(site=site), Path(folder), None)
            self.assertEqual(json.loads(Path(folder, 'site.json').read_text()), json.loads(original))
            report = Path(folder, 'site.html').read_text()
        self.assertIn('Tapered deposit · 10 kg declared', report)
        self.assertIn('cap radius 3 m · grid spacing 2 m', report)
        self.assertIn('Mass per slope area at centre 0 kg/m²', report)
        self.assertIn('Initial mass · 4 kg on surveyed ground', report)
        self.assertIn('Net change · one trial pass', report)
        self.assertIn('outside the survey or over the sea is not redistributed', report)
        stock, transfer = report.split('Net gain and loss by square')
        stock = stock.split('Initial mass by square')[1]
        for chart in (stock, transfer):
            self.assertEqual(chart.count('<title>'), 2)
            self.assertIn('x="40" y="20"', chart)
        self.assertIn('N +2 m · Initial mass 4 kg', stock)
        self.assertIn('N +0 m · Initial mass 0 kg', stock)
        self.assertIn('N +2 m · -1 kg', transfer)
        self.assertIn('N +0 m · +1 kg', transfer)

    def test_no_exchange(self):
        self.target['bodies.loose-exchange'] = dict(status='unknown', value=None)
        chart = site_report.landscape(self.target)
        self.assertIn('Tapered deposit', chart)
        self.assertNotIn('Initial mass', chart)
        self.assertNotIn('one trial pass', chart)

    def test_uniform(self):
        del self.mass['deposit'], self.exchange['initialKg']
        chart = site_report.landscape(self.target)
        self.assertIn('Survey disk · 20 m across<br>Mass per slope area 0 kg/m²', chart)
        self.assertIn('Centre +1 kg', chart)
        self.assertNotIn('Initial mass', chart)
        self.assertNotIn('Tapered deposit', chart)

    def test_sampled_stock(self):
        self.mass['deposit']['massKg'] = 3.99
        with self.assertRaisesRegex(ValueError, 'exceeds'):
            site_report.landscape(self.target)
        self.mass['deposit']['massKg'] = 4
        self.exchange['stockKg'] = 4 + 1.e-14
        self.assertIn('Initial mass · 4 kg', site_report.landscape(self.target))
        self.exchange['initialKg'][17] = 0
        self.exchange['netKg'][12] = self.exchange['netKg'][17] = 0
        self.exchange.update(movedKg=0, stockKg=0)
        self.target['bodies.loose-exchange']['value'] = 0
        self.assertIn('Initial mass · 0 kg', site_report.landscape(self.target))

    def test_invalid_deposit(self):
        valid = self.mass['deposit']
        for invalid in (None, {}, dict(valid, massKg=-1), dict(valid, massKg=True),
                        dict(valid, radiusM=0), dict(valid, radiusM=float('inf')), dict(valid, cellM=1)):
            with self.subTest(deposit=invalid), self.assertRaisesRegex(ValueError, 'deposit'):
                self.mass['deposit'] = invalid
                site_report.landscape(self.target)
        del self.mass['deposit']
        with self.assertRaisesRegex(ValueError, 'deposit'):
            site_report.landscape(self.target)

    def test_invalid_stock(self):
        initial = self.exchange.pop('initialKg')
        with self.assertRaisesRegex(ValueError, 'initial mass'):
            site_report.landscape(self.target)
        for invalid in (None, initial[:-1], '0'*25):
            with self.subTest(grid=invalid), self.assertRaisesRegex(ValueError, 'initial mass'):
                self.exchange['initialKg'] = invalid
                site_report.landscape(self.target)
        for index, value in ((0, 0), (12, None), (12, False), (12, -1), (12, float('nan')), (17, 5)):
            with self.subTest(index=index, value=value), self.assertRaisesRegex(ValueError, 'mass'):
                self.exchange['initialKg'] = initial.copy()
                self.exchange['initialKg'][index] = value
                site_report.landscape(self.target)
        # A balanced total can hide a loss greater than the donor's own stock.
        self.exchange['initialKg'] = initial
        initial[12], initial[17] = 3.5, .5
        with self.assertRaisesRegex(ValueError, 'square'):
            site_report.landscape(self.target)


if __name__ == '__main__':
    unittest.main()
