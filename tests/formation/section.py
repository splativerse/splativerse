"""Cut each supplied OBJ at the same observer Z and show an equal-scale section."""
from study import POSES
import numpy as np


def draw(folder, sections, result):
    x, eye, z = POSES['under'][0]
    plot = ['<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="478" viewBox="0 0 1200 478">',
            '<rect width="1200" height="478" fill="#172535"/>',
            '<g font-family="DejaVu Sans,sans-serif" fill="#f3f6f7">',
            '<text x="27" y="39" font-size="24" font-weight="bold">The same cap can shelter a walk or block it</text>',
            '<text x="28" y="67" font-size="16">Section at z = 0.03 m  ·  The dot marks the proposed eye at 1.60 m above the sand.</text>']

    labels = [(204, 'hoodoo', 'Undercut', f"{result['shelteredColumnY_M'][0]:.2f} m clear beneath the cap"),
              (601, 'height', 'Height field', f"Filled to {result['heightControlY_M']:.2f} m"),
              (998, 'resistant', 'Less erosion', 'Pedestal still blocks the walk')]
    for cx, name, label, note in labels:
        tri = sections[name]
        edges = []
        for face in tri[(tri[:, :, 2].min(axis=1) < z) & (tri[:, :, 2].max(axis=1) > z)]:
            ends = [None, None]
            for a, b in zip(face, np.roll(face, -1, axis=0)):
                if (a[2] < z) != (b[2] < z):
                    p = a + (b-a)*(z-a[2])/(b[2]-a[2])
                    ends[int(a[2] < z)] = (cx + 60*p[0], 403 - 60*p[1])
            edges.append(ends)
        links = {tuple(np.round(p, 5)): tuple(np.round(q, 5)) for p, q in edges}
        start = p = next(iter(links))
        path = []
        while p in links:
            path.append('%.2f,%.2f'%p)
            p = links.pop(p)
        assert p == start and not links and len(path) == len(edges)
        dot = '#73e6ca' if name == 'hoodoo' else '#ffd1ba'
        plot.extend([f'<text x="{cx}" y="108" text-anchor="middle" font-size="20" font-weight="bold">{label}</text>',
                     f'<polygon points="{" ".join(path)}" fill="#975838" stroke="#ffc790" stroke-width="2"/>',
                     f'<path d="M{cx-180} 403h360" stroke="#fae6bf" stroke-width="3"/>',
                     f'<path d="M{cx+60*x} 120V403" stroke="{dot}" stroke-width="1.5" stroke-dasharray="6 4"/>',
                     f'<circle cx="{cx+60*x}" cy="{403-60*eye}" r="7" fill="{dot}" stroke="#172535" stroke-width="2"/>',
                     f'<text x="{cx}" y="448" font-size="18" fill="{dot}" text-anchor="middle">{note}</text>'])
    (folder / 'section.svg').write_text('\n'.join(plot+['</g></svg>'])+'\n')
