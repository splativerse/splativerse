"""Compare derived and stated dry gas properties through ordinary application commands."""
import argparse
import json
import math
from pathlib import Path
from column_session import columns as inspect_columns

MASS = "bodies.column-molar-mass"
EXPONENT = "bodies.column-dry-exponent"
LIFT = "bodies.column-ice-lift"
STOCK = "bodies.column-ice-stock"


def check_gas(result, field, expected, origin):
    title, unit = ("Dry gas molar mass", "g/mol") if field == MASS else ("Dry gas exponent", "")
    fact = result["column"]["fields"][field]
    assert fact["provider"] == field and fact["unit"] == unit
    assert fact["value"] == expected, fact
    if expected is None:
        assert fact["status"] == "unknown" and "origin" not in fact and fact["none"]
        label = f"unknown · {fact['none']}"
    else:
        assert fact["status"] == "available" and fact["origin"] == origin and fact["validity"]
        source = "derived" if origin == "follows" else "stated"
        label = f"{expected} {unit}".strip() + f" · {source} · {fact['validity']}"
    assert f"{title} · {label}" in result["text"].splitlines()


def compare_carrier(controls, derived):
    omitted, stated, *contrast = controls
    before = omitted["column"]["fields"]
    if derived is None:
        # The giant has a pressure reference and a complete parcel except for its carrier.
        check_gas(omitted, MASS, None, None)
        assert before["bodies.column-pressure"]["value"] == 100000
        assert before["bodies.column-radius"]["value"] == 65650000
        assert before["bodies.column-ice-ratio"]["status"] == "available"
        assert before[LIFT]["status"] == "unknown" and "levels" not in before[LIFT]
        assert before[STOCK]["status"] == "unknown" and "cases" not in before[STOCK]
        return

    check_gas(omitted, MASS, derived, "follows")
    check_gas(stated, MASS, derived, "stated")
    after = stated["column"]["fields"]
    assert len(before[LIFT]["levels"]) == 9 and len(before[STOCK]["cases"]) == 2
    assert all(len(case["levels"]) == 9 for case in before[STOCK]["cases"])
    for key, payload in ((LIFT, "levels"), (STOCK, "cases")):
        assert before[key]["status"] == after[key]["status"] == "available"
        assert before[key]["value"] == after[key]["value"]
        assert before[key][payload] == after[key][payload]
    # Only mass changes. Dry saturation stays fixed, but rise and ice loading respond.
    control = contrast[0]["column"]["fields"]
    for a, b in zip(after[LIFT]["levels"][1:], control[LIFT]["levels"][1:], strict=True):
        assert a["iceRatio"] == b["iceRatio"]
        assert a["riseM"] != b["riseM"]
    assert all(a != b for a, b in zip(after[STOCK]["value"], control[STOCK]["value"], strict=True))
    print(f"276/p1  {derived} g/mol  9 lift levels and both ice inventories match the stated mass")


def survey(seed, body, level, mass, low, high, *, derived=None):
    site = f"site {body} column"
    settings = [*level, "temperature-min 240 K", "temperature-max 250 K",
                f"water-fraction-min {low}", f"water-fraction-max {high}", f"molar-mass {mass} g/mol"]
    commands = ["clock set 36000", site]
    commands.extend(f"state {body}.level-{v}" for v in settings)
    # Keep the missing-exponent check, then remove only the mass and supply the exponent.
    commands.extend([site, "undo", f"state {body}.level-dry-exponent 0.28", site])
    if derived is not None:
        commands.extend([f"state {body}.level-molar-mass {derived} g/mol", site])
    commands.extend([f"state {body}.level-molar-mass {mass} g/mol", site,
                     f"state {body}.level-water-fraction-min 0", site,
                     f"state {body}.level-water-fraction-max 0", site,
                     f"state {body}.level-water-fraction-max {high}", f"state {body}.level-water-fraction-min {low}",
                     site, "quit"])
    results = inspect_columns(seed, commands)
    for result in results:
        c = result["column"]
        assert (c["frame"], c["system"], c["seconds"]) == (body, str(seed), 36000)
    initial, incomplete, omitted, *equal, control, possible, dry, restored = results
    check_gas(incomplete, MASS, mass, "stated")
    check_gas(control, MASS, mass, "stated")
    check_gas(incomplete, EXPONENT, None, None)
    check_gas(omitted, EXPONENT, .28, "stated")
    controls = [omitted, *equal, control]
    compare_carrier(controls, derived)
    columns = [d["column"] for d in (initial, incomplete, control, possible, dry, restored)]
    records = [c["fields"][LIFT] for c in columns]
    assert all(r["status"] == "unknown" and "levels" not in r for r in records[:2])
    assert [r["value"] for r in records[2:]] == ["above", "possible", "dry", "above"]
    assert records[2] == records[-1]
    fields = columns[2]["fields"]
    levels = records[2]["levels"]
    assert len(levels) == 9 and levels[0]["iceRatio"] == fields["bodies.column-ice-ratio"]["value"]
    assert levels[0]["iceRatio"][1] < 1 < levels[-1]["iceRatio"][0]
    assert levels[-1]["pressurePa"] == 0.5*fields["bodies.column-pressure"]["value"]
    stock = [c['fields'][STOCK] for c in columns]
    assert all(r['status'] == 'unknown' and 'cases' not in r for r in stock[:2])
    assert stock[2] == stock[-1] and stock[2]['revision'] == '3'
    assert all(row['iceKgM2'] == 0 for c in stock[-2]['cases'] for row in c['levels'])
    for c in stock[2]['cases']:
        adjusted = c['levels']
        assert [a['pressurePa'] for a in adjusted] == [d['pressurePa'] for d in levels]
        assert math.isclose(math.fsum(a['iceKgM2'] for a in adjusted), c['iceKgM2'])
        if c['iceKgM2']:
            centre = math.fsum(a['iceKgM2']*a['riseM'] for a in adjusted)/c['iceKgM2']
            assert math.isclose(centre, c['centroidM'])

    print(f"{seed}/{body}  {levels[0]['pressurePa']:.2f} Pa  "
          f"first level entirely above saturation {next(i for i, x in enumerate(levels) if x['iceRatio'][0] > 1)}/8")
    return columns[2], controls


def mixture(seed, body):
    """Supply a common trace parcel, then replay only the two gas readings."""
    site = f"site {body} column"
    inputs = ["clock set 36000", *(f"state {body}.level-{v}" for v in
              ("temperature-min 240 K", "temperature-max 250 K",
               "water-fraction-min 0.001", "water-fraction-max 0.002"))]
    generated, = inspect_columns(seed, [*inputs, site, "quit"])
    fields = generated["column"]["fields"]
    m, k = (fields[key]["value"] for key in (MASS, EXPONENT))
    check_gas(generated, MASS, m, "follows")
    check_gas(generated, EXPONENT, k, "follows")
    assert m > 0 and 0 < k < 1
    partial, replay, changed = inspect_columns(seed, [
        *inputs, f"state {body}.level-molar-mass {m} g/mol", site,
        f"state {body}.level-dry-exponent {k}", site,
        f"state {body}.level-dry-exponent 0.28", site, "quit"])
    check_gas(partial, EXPONENT, None, None)
    check_gas(replay, MASS, m, "stated")
    check_gas(replay, EXPONENT, k, "stated")
    for key in (LIFT, STOCK):
        assert partial["column"]["fields"][key]["status"] == "unknown"
        assert replay["column"]["fields"][key] == fields[key]
        assert fields[key]["status"] == "available"
    assert fields[LIFT]["revision"] == "2" and fields[STOCK]["revision"] == "3"
    top = fields[LIFT]["levels"][-1]
    assert all(math.isclose(t, t0*2**(-k)) for t, t0 in zip(top["temperatureK"], (240, 250), strict=True))
    control = changed["column"]["fields"]
    assert top["temperatureK"] != control[LIFT]["levels"][-1]["temperatureK"]
    assert fields[STOCK]["value"] != control[STOCK]["value"]
    print(f"{seed}/{body}  exponent {k:.6f}  half pressure {top['temperatureK'][0]:.2f}–{top['temperatureK'][1]:.2f} K")
    return generated, partial, replay, changed


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write both successful column observations as JSON")
    parser.add_argument("--controls", type=Path, help="Write the mass comparisons including terminal text")
    parser.add_argument("--mixtures", type=Path, help="Save generated and replayed dry gas comparisons")
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit("Run without -O to enable the physical checks.")
    giant, supplied = survey(5775, "p5", ["pressure 100000 Pa", "radius 65650000 m"], 2.3, 0.0001, 0.0002)
    # Use the initial air-weight exported by the generated catalogue, before climate adjustments.
    retained, ground = survey(276, "p1", [], 28, 0.001, 0.002, derived=28.0164)
    mixtures = [mixture(*place) for place in [(276, "p1"), (231, "p2"), (47, "p7"), (65, "p8.m7")]]
    assert len({r[0]["column"]["fields"][EXPONENT]["value"] for r in mixtures}) == len(mixtures)
    if args.mixtures:
        args.mixtures.write_text(json.dumps(mixtures, indent=2)+"\n")
    if args.output:
        args.output.write_text(json.dumps([giant, retained], indent=2)+"\n")
    if args.controls:
        args.controls.write_text(json.dumps([*supplied, *ground], indent=2)+"\n")
