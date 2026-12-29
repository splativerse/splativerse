"""Check a seasonal climate survey through site without editing any atmosphere."""
import argparse
import json
import math
from pathlib import Path

from column_session import columns

KEY = 'bodies.column-seasonal-ice'
# Latitude, accepted steps and peak among accepted steps in kg/m².
REFERENCE = {(704, 'p2'): (80, 24, .347795), (276, 'p1'): (70, 6, .06808477),
             (663, 'p9'): (70, 16, .527567), (528, 'p15'): (0, 12, .004959167)}
ABSENT = {(5775, 'p5'): 'inapplicable', (685713, 'p2'): 'unknown', (10, 'p9'): 'inapplicable'}


def survey(seed, body, output):
    case = REFERENCE.get((seed, body))
    latitudes = list(range(-90, 91, 10)) if case else [70]
    commands = ['clock set 36000'] + [f'site {body} column {lat} 0' for lat in latitudes]
    if case:
        commands += ['clock set 72000', f'site {body} column {case[0]} 90']
    results = columns(seed, commands+['quit'])
    if output:
        (output/f'{seed}-{body}.json').write_text(json.dumps(results, allow_nan=False, indent=2))
    for lat, details in zip(latitudes, results[:-1] if case else results, strict=True):
        col = details['column']
        assert (col['system'], col['frame'], col['seconds']) == (str(seed), body, 36000)
        assert col['direction'] == {'latitudeDeg': lat, 'longitudeDeg': 0}
        fields = col['fields']
        observation = fields[KEY]
        assert observation['unit'] == 'kg/m2' and observation['uncertainty'] is None
        assert 'Seasonal ice trial' in details['text']
        # No scenario edits. Seasonal evidence must never switch on an optical layer.
        assert fields['bodies.column-ice-sheet']['value'] is None
        if observation['status'] != 'available':
            assert observation['none'] and observation['value'] is None and 'trials' not in observation
            if case:
                assert observation['status'] == 'unsupported'
            else:
                assert observation['status'] == ABSENT[seed, body]
            continue
        assert case and observation['latitudeDeg'] == lat and observation['resolutionM'] > 0
        trials = observation['trials']
        assert len(trials) == 24
        accepted = [row for row in trials if 'none' not in row]
        assert max(r['iceKgM2'] for r in accepted) == observation['value']
        assert all(0 <= r['iceKgM2'] <= r['waterKgM2'] for r in accepted)
        assert f'{len(accepted)}/24' in details['text']
    if case:
        lat, count, peak = case
        example = results[latitudes.index(lat)]['column']['fields'][KEY]
        assert sum('iceKgM2' in r for r in example['trials']) == count
        assert math.isclose(example['value'], peak, rel_tol=1e-5)
        shifted = results[-1]['column']
        assert shifted['seconds'] == 72000 and shifted['direction']['longitudeDeg'] == 90
        assert shifted['fields'][KEY] == example
        if seed in (276, 704):
            equator = results[latitudes.index(0)]['column']['fields'][KEY]
            assert equator['status'] == 'unsupported' and '1%' in equator['none']
        if seed == 276:
            assert not math.isclose(example['pressurePa'], shifted['fields']['bodies.column-pressure']['value'])
        print(f'{seed}/{body} at {lat}°   {count}/24   {example["value"]:.6g} kg/m²')
    else:
        print(f'{seed}/{body}   {observation["status"]}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    folder = parser.parse_args().output
    if folder:
        folder.mkdir()
    for world in REFERENCE | ABSENT:
        survey(*world, folder)
