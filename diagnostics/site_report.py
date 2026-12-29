"""Export a completed site observation unchanged, independently of the live camera."""
from html import escape
import json
import math
from pathlib import Path
import re


def cell(value):
    if value is None:
        return '—'
    if isinstance(value, float):
        return format(value, '.9g')
    return escape(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, allow_nan=False))


def table(caption, columns, rows):
    headings = ''.join(f'<th scope="col">{cell(label)}</th>' for label in columns)
    records = ''.join('<tr>' + ''.join(f'<td>{cell(value)}</td>' for value in row) + '</tr>' for row in rows)
    return f'<div><table><caption>{escape(caption)}</caption><thead><tr>{headings}</tr></thead><tbody>{records}</tbody></table></div>'


def available(target, key):
    fact = target.get('bodies.' + key)
    return fact if isinstance(fact, dict) and fact.get('status') == 'available' else {}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def drainage_paths(route, side):
    count = side * side
    edges, areas = route.get('receivers'), route.get('areasM2')
    if (not isinstance(edges, list) or len(edges) != count or
            not isinstance(areas, list) or len(areas) != count or
            not all(number(a) and a >= 0 for a in areas)):
        raise ValueError('Invalid drainage grid.')
    # Validate the entire forest before following links from the selected site.
    upstream = [[] for _ in edges]
    outlets = []
    for i, j in enumerate(edges):
        if type(j) is not int or not -1 <= j < count:
            raise ValueError('Invalid drainage receiver.')
        if j == -1:
            outlets.append(i)
        elif max(abs(i % side - j % side), abs(i // side - j // side)) == 1:
            upstream[j].append(i)
        else:
            raise ValueError('Drainage links must join neighbours.')
    for i in outlets:
        outlets.extend(upstream[i])
    if len(outlets) != count:
        raise ValueError('Cycle in drainage routes.')
    contributors = [count // 2]
    for i in contributors:
        contributors.extend(upstream[i])
    path = [count // 2]
    while edges[path[-1]] != -1:
        path.append(edges[path[-1]])
    return contributors[1:], path


def primary_marker(primary, top):
    if primary is None:
        return '', ''
    captions = {'below-horizontal': 'Primary below horizontal', 'terrain': 'Terrain blocks the primary',
                'lit': 'Primary illuminates this slope', 'back-facing': 'Slope faces away from the primary'}
    if not isinstance(primary, dict):
        raise ValueError('Invalid primary source.')
    status, elevation = primary.get('visibility'), primary.get('elevationDeg')
    if not isinstance(status, str) or status not in captions or not number(elevation) or not -90 <= elevation <= 90:
        raise ValueError('Invalid primary visibility or elevation.')
    caption = f'{captions[status]} · elevation {elevation:.2f}°'
    if 'azimuthDeg' not in primary and 'horizonDeg' not in primary:
        return '', f'<p>{caption}</p>'
    az, ridge = primary.get('azimuthDeg'), primary.get('horizonDeg')
    if not number(az) or not 0 <= az < 360 or not number(ridge) or not 0 <= ridge <= 90:
        raise ValueError('Invalid primary bearing or horizon.')
    caption += f' · bearing {az:.2f}° · horizon {ridge:.2f}°'
    if elevation < 0:
        point = '<path d="M-4 69L0 73L4 69" fill="none" stroke-width="2"/>'
    elif elevation > top:
        point = '<path d="M-4 3L0 -1L4 3" fill="none" stroke-width="2"/>'
    else:
        point = f'<circle cy="{72-72*elevation/top:.2f}" r="3" fill="#ffd172"/>'
    marker = (f'<g transform="translate({az:.3f} 0)" stroke="#ffd172"><title>{caption}</title>'
              f'<path d="M0 0V72"/>{point}</g>')
    return marker, f'<p style="color:#ffd172">{caption}</p>'


def horizon_chart(angles, primary=None):
    if (not isinstance(angles, list) or len(angles) != 72 or
            not all(number(a) and 0 <= a <= 90 for a in angles)):
        raise ValueError('Invalid horizon profile.')
    top = max(1, math.ceil(max(angles)))
    marker, caption = primary_marker(primary, top)
    points = ' '.join(f'{5*i},{72-72*a/top:.2f}' for i, a in enumerate(angles + angles[:1]))
    bearings = ''.join(f'<text x="{90*i}" y="92">{b}</text>' for i, b in enumerate('NESWN'))
    return (f'<h3>Horizon above horizontal</h3><svg viewBox="-17 -6 414 102" role="img" '
            f'aria-label="Local horizon clockwise from north. Highest angle {max(angles):.3g} degrees.">'
            '<path d="M0 0H360M0 36H360M0 72H360M90 0V72M180 0V72M270 0V72" stroke="#536777"/>'
            f'<polygon points="0,72 {points} 360,72" fill="#427876"/>'
            f'<polyline points="{points}" fill="none" stroke="#9ae9dc" stroke-width="2"/>'
            f'{marker}<g fill="#cbd7df" font-size="13" text-anchor="middle">{bearings}'
            f'<text x="380" y="5">{top}°</text><text x="380" y="76">0°</text></g></svg>{caption}')


def magnitude(value):
    return f'{value:,.0f}' if value >= 1000 else f'{value:.5g}'


def shelf_chart(target, side, spacing, tiles, notes):
    column = available(target, 'liquid-depth')
    if not column:
        return
    depth = column.get('value')
    if not number(depth) or depth < 0 or column.get('unit') != 'm':
        raise ValueError('Invalid liquid depth.')
    notes.append(f'<h3>Liquid depth · {depth:.3g} m</h3>')
    if depth == 0:
        notes.append('<p>The centre is at sea level.</p>')
        return
    grade = available(target, 'bed-grade')
    if grade:
        slope = grade.get('value')
        if not number(slope) or slope < 0 or grade.get('unit') != '1':
            raise ValueError('Invalid bed grade.')
        notes.append(f'<p>Bed grade · {slope:.3g} rise/run</p>')
    parent = available(target, 'bed-parent').get('value')
    if isinstance(parent, str):
        notes.append(f'<p>Assumed parent material · {cell(parent)}. Surface deposits unknown.</p>')
    reach, edge = available(target, 'liquid-reach'), available(target, 'liquid-edge')
    if not reach or not edge:
        return
    ranges, limits = reach.get('value'), edge.get('value')
    if (reach.get('unit') != 'm' or edge.get('unit') != '1' or
            any(not isinstance(v, list) or len(v) != 8 for v in (ranges, limits))):
        raise ValueError('Invalid liquid survey.')
    origin = 10*side
    rows = []
    for i, bearing in enumerate(('N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW')):
        distance, limited = ranges[i], limits[i]
        extent = spacing*(side//2)*(math.sqrt(2) if i%2 else 1)
        if (not number(limited) or limited not in (0, 1) or not number(distance) or distance <= 0 or
                (not math.isclose(distance, extent) and (limited or distance > extent))):
            raise ValueError('Invalid distance in liquid survey.')
        angle = i*math.pi/4
        x = origin + 20*(distance/spacing)*math.sin(angle)
        y = origin - 20*(distance/spacing)*math.cos(angle)
        style = 'stroke="#bfedff" stroke-dasharray="6 4"' if limited else 'stroke="#ffbe70"'
        tiles.append(f'<path d="M{origin} {origin} L{x:.3f} {y:.3f}" {style} '
                     f'stroke-width="2" pointer-events="none"/>')
        if not limited:
            tiles.append(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="4" fill="#ffbe70" pointer-events="none"/>')
        rows.append((bearing, f'{"≥ " if limited else ""}{distance:,.3g} m',
                     'Survey edge' if limited else 'Shore'))
    notes.append(table('Water from the centre', ('Bearing', 'Distance', 'Endpoint'), rows))
    notes.append('<p>Dots mark interpolated shores. Dashed lines show the minimum extent '
                 'of water in the survey. Narrow features between samples can be missed.</p>')


def slope_loads(target):
    down = available(target, 'slope-downhill')
    normal = available(target, 'slope-normal')
    if not down or not normal:
        return ''
    for fact in (down, normal):
        if (fact.get('unit') != 'm/s2' or not number(fact.get('value')) or fact['value'] < 0
                or not number(fact.get('resolutionM')) or fact['resolutionM'] <= 0):
            raise ValueError('Invalid gravity component or survey width.')
    if down['resolutionM'] != normal['resolutionM']:
        raise ValueError('Gravity components use different survey widths.')
    return (f'<h3>Gravity on the slope · {down["resolutionM"]:.5g} m across</h3>'
            f'<p>{down["value"]:.4g} m/s² downhill · {normal["value"]:.4g} m/s² into the slope</p>'
            '<p>These components alone cannot tell us whether material moves.</p>')


def fragment_areas(target, radius):
    sections = []
    for key, title in [('fragment-area', 'Projected fragment area'),
                       ('shore-fragment-area', 'Potential fragment area on bare ground')]:
        fact = available(target, key)
        if not fact:
            continue
        areas = fact.get('value')
        if (fact.get('unit') != 'm2' or not number(radius) or radius <= 0 or
                not isinstance(areas, list) or len(areas) != 3 or
                not all(number(a) and a >= 0 for a in areas)):
            raise ValueError('Invalid fragment area observation.')
        disk = math.pi * radius * radius
        if not math.isfinite(disk) or disk <= 0 or sum(areas) > disk * (1 + 1e-9):
            raise ValueError('Fragment area exceeds the survey disk.')
        rows = [(name, f'{area:.5g}', f'{area/disk:.3%}')
                for name, area in zip(('Blocks', 'Chips', 'Fines'), areas)]
        sections.append(table(title, ['Material', 'Area (m²)', 'Share of disk'], rows))
        if fact.get('validity'):
            sections.append(f'<p>{cell(fact["validity"])}</p>')
    return ''.join(sections)


def slope_mobility(target):
    # The declared disk and the terrain footprint have different support.
    # Keep the provider's decision even when some controls are unknown.
    deposit = 'deposit' in available(target, 'loose-mass-area')

    def groups(fields):
        readings = {}
        for key, label, unit in fields:
            fact = available(target, key)
            if not fact:
                continue
            value, span = fact.get('value'), fact.get('resolutionM')
            if (fact.get('unit') != unit or not number(value) or value < 0
                    or not number(span) or span <= 0):
                raise ValueError('Invalid slope mobility observation.')
            if key == 'loose-bulk-density' and value == 0:
                raise ValueError('Invalid slope mobility density.')
            if key == 'loose-active':
                if value not in (0, 1):
                    raise ValueError('Invalid slope mobility decision.')
                reading = 'yes' if value else 'no'
            else:
                suffix = {'1': '', 'm': ' m', 'm/s2': ' m/s²', 'Pa': ' Pa',
                          'kg/m2': ' kg/m²', 'kg/m3': ' kg/m³'}[unit]
                reading = f'{value:.4g}' + suffix
            if deposit and key in ('loose-depth', 'loose-resistance', 'loose-mass-area'):
                label += ' at centre'
            readings.setdefault(span, []).append(f'{label} {reading}')
        return readings

    controls = groups([('loose-depth', 'Loose depth', 'm'), ('loose-friction', 'Friction coefficient', '1'),
                       ('loose-resistance', 'Added resistance', 'm/s2'),
                       ('loose-mass-area', 'Mass per slope area', 'kg/m2'),
                       ('loose-bulk-density', 'Bulk density', 'kg/m3'), ('loose-cohesion', 'Cohesion', 'Pa')])
    result = groups([('slope-excess', 'Excess acceleration', 'm/s2'),
                     ('loose-active', 'Potential mobility', '1')])
    if not controls and not result:
        return ''
    text = '<h3>Declared slope experiment</h3>'
    for disk, readings in controls.items():
        text += f'<p>Survey disk · {disk:.5g} m across<br>{" · ".join(readings)}</p>'
    if result:
        span, readings = next(iter(result.items()))
        if len(result) != 1 or any(available(target, key).get('resolutionM', span) != span
                                   for key in ('slope-downhill', 'slope-normal')):
            raise ValueError('Inconsistent slope mobility support.')
        text += f'<p>Terrain footprint · {span:.5g} m across<br>{" · ".join(readings)}</p>'
    if not available(target, 'loose-active'):
        decision = target.get('bodies.loose-active')
        if isinstance(decision, dict):
            text += f'<p>Potential mobility · {cell(decision.get("status"))} · {cell(decision.get("none"))}</p>'
    if available(target, 'regolith-depth'):
        text += '<p>The one-step exchange below uses a separate starting layer.</p>'
    return text


def loose_layer(target):
    depth = available(target, 'regolith-depth')
    if not depth:
        return ''
    incoming = available(target, 'regolith-in')
    outgoing = available(target, 'regolith-out')
    roots = available(target, 'regolith-rooting')
    for field in (depth, incoming, outgoing):
        if field.get('unit') != 'm' or not number(field.get('value')) or field['value'] < 0:
            raise ValueError('Invalid loose layer thickness.')
    bound = depth.get('uncertainty')
    if bound is not None and (not number(bound) or bound < 0):
        raise ValueError('Invalid loose layer uncertainty.')
    uncertainty = 'unknown' if bound is None else f'{bound*1000:.6g} mm'
    text = (f'<h3>Loose layer experiment</h3><p>{incoming["value"]*1000:.2f} mm in, '
            f'{outgoing["value"]*1000:.2f} mm out.</p>'
            f'<p>Thickness after one step <strong>{depth["value"]*1000:.6g} mm</strong>'
            f' · Absolute uncertainty {uncertainty}</p>')
    if bound is not None and depth.get('method'):
        text += f'<p>{cell(depth["method"])}</p>'
    if roots:
        value = roots.get('value')
        if roots.get('unit') != '1' or not number(value) or not 0 <= value <= 1:
            raise ValueError('Invalid potential rooting fraction.')
        text += f'<p>Potential rootable fraction {value:.2%}.</p>'
    return text + f'<p>{cell(depth.get("validity", "Hypothetical exchange only."))}</p>'


def mass_map(grid, side, spacing, peak, *, initial=False):
    size = side*20
    label = 'Initial mass by square' if initial else 'Net gain and loss by square'
    blocks = [f'<svg viewBox="0 0 {size} {size}" role="img" aria-label="{label}">',
              '<g shape-rendering="crispEdges">']
    for i, value in enumerate(grid):
        if value is None:
            continue
        x, y = i % side, i//side
        strength = math.sqrt(abs(value)/peak) if peak else 0
        end = (255, 225, 141) if initial else (98, 255, 241) if value > 0 else (255, 173, 99)
        rgb = tuple(round(a+(b-a)*strength) for a, b in zip((45, 54, 65), end))
        east, north = (x-side//2)*spacing, (y-side//2)*spacing
        reading = f'Initial mass {value:.5g} kg' if initial else f'{value:+.5g} kg'
        hint = f'E {east:+.5g} m · N {north:+.5g} m · {reading}'
        blocks.append(f'<rect x="{20*x}" y="{size-20*(y+1)}" width="20" height="20" fill="rgb{rgb}">'
                      f'<title>{hint}</title></rect>')
    blocks.append(f'</g><rect x="{size//2-9}" y="{size//2-9}" width="18" height="18" '
                  'fill="none" stroke="white" stroke-width="2" pointer-events="none"/></svg>')
    return ''.join(blocks)


def deposit_summary(deposit, spacing):
    if not isinstance(deposit, dict):
        raise ValueError('Invalid deposit description.')
    mass, radius, pitch = (deposit.get(key) for key in ('massKg', 'radiusM', 'cellM'))
    if (not number(mass) or mass < 0 or not number(radius) or radius <= 0
            or not number(pitch) or pitch != spacing):
        raise ValueError('Invalid deposit mass, radius or grid spacing.')
    return (f'<h3>Tapered deposit · {magnitude(mass)} kg declared</h3>'
            f'<p>Fixed to the body · cap radius {radius:.5g} m · grid spacing {pitch:.5g} m</p>')


def initial_chart(initial, net, stock, side, spacing):
    if not isinstance(initial, list) or len(initial) != len(net):
        raise ValueError('Invalid initial mass grid.')
    for amount, change in zip(initial, net):
        if amount is None and change is None:
            continue
        if not number(amount) or amount < 0 or change is None or amount + change < 0:
            raise ValueError('Invalid initial mass or transfer at a square.')
    # The sampled stock can differ from the continuous deposit mass.
    values = [v for v in initial if v is not None]
    if not math.isclose(math.fsum(values), stock, rel_tol=1.e-10):
        raise ValueError('Initial mass grid disagrees with starting stock.')
    peak = max(values)
    return (f'<h3>Initial mass · {magnitude(stock)} kg on surveyed ground</h3>'
            f'{mass_map(initial, side, spacing, peak, initial=True)}'
            f'<figcaption>Grey squares start empty · <span style="color:#ffe18d">■</span> '
            f'up to {magnitude(peak)} kg per square · blank outside the calculation</figcaption>'
            f'<p>Centre {magnitude(initial[len(initial)//2])} kg. '
            'Mass outside the survey or over the sea is not redistributed.</p>')


def exchange_chart(target, side, spacing):
    source = available(target, 'loose-mass-area')
    has_deposit = 'deposit' in source
    summary = deposit_summary(source['deposit'], spacing) if has_deposit else ''
    fact = available(target, 'loose-exchange')
    if not fact:
        return summary
    data = fact.get('exchange')
    if (fact.get('unit') != 'kg' or fact.get('resolutionM') != spacing or
            not number(fact.get('value')) or not isinstance(data, dict) or
            data.get('order') != 'east then north from southwest'):
        raise ValueError('Invalid exchange support.')
    net, stock, moved = (data.get(key) for key in ('netKg', 'stockKg', 'movedKg'))
    if (not isinstance(net, list) or len(net) != side**2 or net[len(net)//2] != fact['value']
            or not all(v is None or number(v) for v in net)
            or not number(stock) or not number(moved) or not 0 <= moved <= stock):
        raise ValueError('Invalid exchange grid.')
    values = [v for v in net if v is not None]
    tolerance = moved * 1.e-10
    if abs(math.fsum(values)) > tolerance or math.fsum(v for v in values if v > 0) > moved + tolerance:
        raise ValueError('Unbalanced mass transfer.')
    if has_deposit != ('initialKg' in data):
        raise ValueError('A deposit and its initial mass grid must be supplied together.')
    if has_deposit:
        if stock > source['deposit']['massKg'] * (1 + 1.e-8):
            raise ValueError('Initial stock exceeds the declared deposit.')
        summary += '<article><figure>' + initial_chart(data['initialKg'], net, stock, side, spacing)
        summary += '</figure><figure>'
    peak = max(map(abs, values))
    centre = ('+' if fact['value'] > 0 else '−' if fact['value'] < 0 else '') + magnitude(abs(fact['value']))
    heading = 'Net change' if has_deposit else 'Declared material'
    return (f'{summary}<h3>{heading} · one trial pass</h3>{mass_map(net, side, spacing, peak)}'
            f'<figcaption><span class="up">■ Gain</span> · <span class="down">■ Loss</span>'
            f' · range ±{magnitude(peak)} kg · blank outside the calculation</figcaption>'
            f'<p>Centre {centre} kg · {len(values)} squares</p>'
            f'<p>{magnitude(moved)} kg crossed shared edges from {magnitude(stock)} kg of starting material. '
            'Each crossing counts once. The survey edge and sea are closed. Moving the boundary can change the two nearest rows. '
            'This pass has no duration and leaves the terrain unchanged.</p>'
            + ('</figure></article>' if has_deposit else ''))


def landscape(target):
    survey = available(target, 'landscape-spacing')
    grid, spacing = survey.get('grid'), survey.get('value')
    if grid is None:
        return ''
    if not isinstance(grid, dict):
        raise ValueError('Invalid landscape grid.')
    side, heights, sea = grid.get('side'), grid.get('groundM'), grid.get('seaLevelM')
    if (type(side) is not int or not 5 <= side <= 31 or side % 2 == 0 or
            not number(spacing) or spacing <= 0 or not isinstance(heights, list) or
            len(heights) != side*side or not all(map(number, heights)) or
            (sea is not None and not number(sea))):
        raise ValueError('Invalid landscape samples.')
    centre = len(heights) // 2
    route = available(target, 'catchment-area').get('route')
    if route is not None and not isinstance(route, dict):
        raise ValueError('Invalid drainage route.')
    if route is not None:
        contributors, path = drainage_paths(route, side)
    low, high = min(heights), max(heights)
    size = 20*side
    tiles = [f'<svg viewBox="0 0 {size} {size}" role="img" '
             'aria-label="Terrain heights with the selected site in the centre, north up, east right.">',
             '<g shape-rendering="crispEdges">']
    for i, h in enumerate(heights):
        x, y = i % side, side-1-i//side
        t = (h-low)/(high-low) if high > low else .5
        color = f'rgb({round(63+177*t)},{round(73+137*t)},{round(72+84*t)})'
        if sea is not None and h <= sea:
            color = '#23568a'
        east, north = (x-side//2)*spacing, (side//2-y)*spacing
        hint = f'E {east:+.5g} m · N {north:+.5g} m · Ground {h:.6g} m'
        if route is not None:
            hint += f' · Contributing area {magnitude(route["areasM2"][i])} m²'
        tiles.append(f'<rect x="{20*x}" y="{20*y}" width="20" height="20" fill="{color}">'
                     f'<title>{hint}</title></rect>')
    tiles.append('</g>')
    notes = [f'<h3>● Ground at the centre · {heights[centre]:.6g} m</h3>',
             f'<p>{low:.6g} m <span class="scale"></span> {high:.6g} m</p>' if high > low
             else '<p>Uniform height across this survey.</p>']
    if sea is not None:
        notes.append(f'<p><span class="sea">■</span> At or below sea level ({sea:.6g} m)</p>')
    material = available(target, 'interface-material').get('value')
    phase = available(target, 'interface-phase').get('value')
    if isinstance(material, str) and isinstance(phase, str):
        notes.append(f'<p>Estimated surface at the centre · {cell(phase)} {cell(material)}</p>')
    bank = available(target, 'bank-rise')
    rise, pitch = bank.get('value'), bank.get('resolutionM')
    if (bank.get('unit') == 'm' and number(rise) and rise >= 0 and number(pitch) and pitch > 0):
        notes.append(f'<p>Connected uphill rise · {magnitude(rise)} m'
                     f' for the largest uninterrupted climb sampled within {magnitude(4*pitch)} m'
                     f' of the centre on the four grid axes.</p>')
    shelf_chart(target, side, spacing, tiles, notes)
    notes.append(slope_loads(target))
    notes.append(slope_mobility(target))
    notes.append(loose_layer(target))
    if route is not None:
        def point(i):
            return f'{20*(i % side)+10},{size-20*(i//side)-10}'

        branches = ''.join(f'M{point(i)}L{point(route["receivers"][i])}' for i in contributors)
        trace = 'M' + 'L'.join(map(point, path))
        tiles.append('<g fill="none" stroke-linecap="round" stroke-linejoin="round" pointer-events="none">')
        for d, color, width in ((branches, '#62fff1', 3), (trace, '#ffad63', 5)):
            if d:
                tiles.append(f'<path d="{d}" stroke="#10212b" stroke-width="{width+3}"/>'
                             f'<path d="{d}" stroke="{color}" stroke-width="{width}"/>')
        tiles.append('</g>')
        outlet = available(target, 'drain-outlet').get('value')
        destination = {'boundary': ' to the survey edge', 'sea': ' to sea level'}.get(str(outlet), '')
        length = available(target, 'drain-length').get('value')
        if number(length):
            destination += f' · {length:.5g} m'
        count = '1 upstream sample' if len(contributors) == 1 else f'{len(contributors)} upstream samples'
        notes.extend(['<h3>Potential drainage</h3>',
                      f'<p><span class="up">━</span> {count} · '
                      f'{magnitude(route["areasM2"][centre])} m² including the dry centre</p>',
                      f'<p><span class="down">━</span> Route from the centre{destination}</p>'])
        if available(target, 'catchment-edge').get('value') == 1:
            notes.append('<p>The catchment touches the edge. More area may contribute from outside.</p>')
        depth = available(target, 'spill-depth').get('value')
        if number(depth) and depth > 0:
            notes.append(f'<p>The centre lies {depth:.4g} m below its spill height.</p>')
            volume = available(target, 'depression-volume').get('value')
            if number(volume) and volume > 0:
                notes.append(f'<p>Estimated volume below spill across this depression · {magnitude(volume)} m³</p>')
        if available(target, 'drain-fill').get('value') == 1:
            notes.append('<p>The route assumes a depression fills and overflows.</p>')
        notes.append('<p>Terrain alone cannot establish actual runoff.</p>')
    tiles.append(f'<circle cx="{size//2}" cy="{size//2}" r="6" stroke="#12212b" '
                 'stroke-width="3" fill="white" pointer-events="none"/></svg>')
    angles = available(target, 'horizon').get('value')
    if angles is not None:
        notes.append(horizon_chart(angles, available(target, 'slope-incidence').get('primary')))
    exposure = []
    for key, label in [('sky-view', 'Sky view'), ('slope-incidence', 'Slope incidence')]:
        fraction = available(target, key).get('value')
        if number(fraction):
            exposure.append(f'{label} {fraction:.1%}')
    if exposure:
        notes.append('<p>' + ' · '.join(exposure) + '</p>')
    support = survey.get('resolutionM')
    source = f' · {support:.5g} m source support' if number(support) else ''
    exchange = exchange_chart(target, side, spacing)
    paired = 'deposit' in available(target, 'loose-mass-area')
    return (f'<section class="landscape"><h2>Local terrain · {cell(target.get("id"))}</h2>'
            f'<p>{side} × {side} samples · {spacing:.5g} m spacing{source} · north ↑ · east →</p>'
            f'<article><figure>{"".join(tiles)}<figcaption>Hover over a sample for local offsets and height.</figcaption>'
            f'{"" if paired else exchange}</figure><aside>{"".join(notes)}</aside></article>'
            f'{exchange if paired else ""}</section>')


def run(args, session, folder: Path, _ray):
    if args:
        raise ValueError('Use tool site-report after inspecting a location.')
    site = session.get('site')
    if not isinstance(site, dict) or not site:
        raise ValueError('Inspect a location first with Inspect site or site BODY LAT LON.')
    sample, frame = site.get('sample'), site.get('frame')
    if not isinstance(sample, dict) or not isinstance(frame, dict) or not isinstance(sample.get('targets'), list):
        raise ValueError('The selected observation has no sample or local frame.')
    summary = (f"System {site['system']} · {site['body']} · {frame['latitude']}°, {frame['longitude']}°"
               f" · {sample['seconds']} s · radius {sample['radius']} m")
    html = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Site observation</title>
<style>body{background:#121820;color:#edf2f5;font:15px/1.5 system-ui;margin:3vw}
h1,caption{color:#ffbc77;text-align:left}caption{font-size:1.3em;margin-top:1.3em}
div{overflow-x:auto}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:.5em;
border-bottom:1px solid #45505d}th,summary{color:#9ed4da;white-space:nowrap}td{font-variant-numeric:tabular-nums}
td:first-child,td:nth-child(2){white-space:nowrap}summary{cursor:pointer}details{margin-top:1em}
.landscape{max-width:64rem}.landscape article{display:grid;grid-template-columns:1fr 1fr;gap:2rem}
.landscape figure{margin:0}.landscape svg{display:block;width:100%}.landscape h2{color:#ffbc77}
.landscape figcaption{color:#b8c6cf;font-size:.93em;margin-top:.4em}
.landscape h3{margin:1.2em 0 .4em}.landscape h3:first-child{margin-top:0}.landscape p{margin:.45em 0}
.landscape .scale{display:inline-block;width:32%;height:.8em;background:linear-gradient(90deg,#3f4948,#f0d29c)}
.sea{color:#4989c7}.up{color:#62fff1}.down{color:#ffad63}
@media(max-width:44rem){.landscape article{grid-template-columns:1fr;gap:1rem}}</style>
<h1>Site observation</h1>''', f'<p>{escape(summary)}</p>',
            *(landscape(t) for t in sample['targets'] if isinstance(t, dict)),
            *(fragment_areas(t, sample['radius']) for t in sample['targets'] if isinstance(t, dict)),
            table('Recorded sample', ['Property', 'Value'], [
                ('Reality', sample.get('reality')), ('Revision', sample.get('revision')),
                ('Host', site.get('host')), ('Frame', sample.get('frame')),
                ('Geographic anchor', site.get('anchorStatus', 'unconfirmed')),
                ('Filter width (m)', sample.get('resolutionM'))])]
    evidence = sample.get('shoreline')
    region = site.get('mapCell')
    if isinstance(region, dict):
        if region.get('status') == 'available':
            color = region.get('color', '')
            html.append(table('Standpoint at the centre only',
                              ['Layer', 'Code', 'Category', 'Column', 'Row', 'Width', 'Height', 'Dark palette'],
                              [[region.get(key) for key in ('layer', 'letters', 'words', 'column', 'row',
                                                           'width', 'height', 'color')]]))
            swatch = (f'<span style="background:{color}">&nbsp;&nbsp;&nbsp;</span> '
                      if isinstance(color, str) and re.fullmatch(r'#[0-9a-fA-F]{6}', color) else '')
            html.append(f'<p>{swatch}{cell(region.get("provenance"))} · {cell(region.get("validity"))}</p>')
        else:
            html.append(f'<p>Standpoint map unavailable · {cell(region.get("none"))}</p>')
    if isinstance(evidence, dict):
        points = evidence.get('points', [evidence])
        if not isinstance(points, list) or any(not isinstance(p, dict) for p in points):
            raise ValueError('Invalid terrain observations.')
        html.append(table('Projected terrain', ['Site', 'Latitude (°)', 'Longitude (°)', 'Ground (m)', 'Depth (m)', 'Sea covered'],
                          [(p.get('name', 'centre'), p.get('latitudeDeg'), p.get('longitudeDeg'),
                            p.get('groundM'), p.get('depthM'), p.get('seaCovered')) for p in points]))
        if len(points) > 1:
            html.append('<p>The wet share counts sampled points. Total flooded area is unknown.</p>')
    lights = site.get('sources', [])
    if not isinstance(lights, list):
        raise ValueError('Invalid illumination sources.')
    if lights:
        html.append('<h2>Incident light at the selected point</h2>'
                    '<p>Irradiance assumes a surface facing each source, before shading or absorption. '
                    'Offsets use local east, up and south axes.</p>')
    for index, target in enumerate(lights + sample['targets']):
        if lights and index == len(lights):
            html.append('<h2>Selected body</h2>')
        if not isinstance(target, dict):
            raise ValueError('Invalid observation target.')
        rows, sources = [], []
        for key, fact in target.items():
            if not isinstance(fact, dict) or 'status' not in fact:
                continue
            rows.append((key, fact.get('status'), fact.get('value'), fact.get('unit'), fact.get('uncertainty'),
                         fact.get('none') or fact.get('note')))
            sources.append((key, fact.get('provider'), fact.get('revision'), fact.get('method'),
                            fact.get('validity'), fact.get('resolutionM')))
        rows.sort(key=lambda row: row[1] != 'available')
        html.append(table(str(target.get('id', 'Observations')),
                          ['Field', 'Status', 'Value', 'Unit', 'Uncertainty', 'Notes'], rows))
        html.append('<details><summary>Sources and limits</summary>')
        html.append(table('Field provenance', ['Field', 'Provider', 'Revision', 'Method', 'Validity', 'Filter (m)'], sources))
        html.append('</details>')
    html.append('<p>Values belong to the recorded site and epoch. A dash marks an unspecified entry.</p></html>')
    data, report = folder / 'site.json', folder / 'site.html'
    data.write_text(json.dumps(site, ensure_ascii=False, allow_nan=False, indent=2) + '\n', encoding='utf-8')
    report.write_text('\n'.join(html), encoding='utf-8')
    return {'summary': summary, 'details': {'data': str(data), 'reports': [str(report)],
                                            'text': 'Recorded site at the time of inspection.'}}
