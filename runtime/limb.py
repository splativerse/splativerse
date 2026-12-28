"""Measure the angular radius of a bright surface against a dark sky."""
import math
from statistics import median


def measure_limb(camera, picture):
    """Use the first sustained bright edge on central columns of an orbital image."""
    from PIL import Image

    eye = camera['position']
    distance = math.hypot(*eye)
    inward = [-v / distance for v in eye]
    forward, up = camera['forward'], camera['up']
    right = [forward[i-2]*up[i-1] - forward[i-1]*up[i-2] for i in range(3)]
    def projection(axis):
        return sum(v * b for v, b in zip(inward, axis, strict=True))

    cx, cy, cz = map(projection, (right, up, forward))
    with Image.open(picture) as source:
        width, height = source.size
        if list(source.size) != camera['pixels']:
            raise ValueError('The saved image and camera have different dimensions.')
        sky = source.convert('L')
    fx = width / (2 * math.tan(math.radians(camera['horizontalFovDeg']) / 2))
    fy = height / (2 * math.tan(math.radians(camera['verticalFovDeg']) / 2))
    pixels = sky.load()
    angles = []
    # Ignore isolated stars. Measure the boundary between the last dark
    # pixel and the first bright one, with the lens and attitude as recorded.
    for i in range(-10, 11):
        col = int(width * (.5 + .018*i))
        start = next((j for j in range(height-3)
                      if all(pixels[col, j+k] >= 12 for k in range(4))), None)
        if not start:
            continue
        x, y = (col+.5-width/2) / fx, (height/2-start) / fy
        cosine = (cx*x + cy*y + cz) / math.hypot(1, x, y)
        angles.append(math.acos(max(-1, min(cosine, 1))))
    if len(angles) < 7:
        raise ValueError('Too little illuminated limb above the terrain. Inspect the orbital capture.')
    angle = median(angles)
    return dict(columns=len(angles), distanceM=distance, observedDeg=math.degrees(angle),
                observedRadiusM=distance * math.sin(angle), pixelDeg=math.degrees(1/fy),
                medianDeviationDeg=math.degrees(median(abs(x - angle) for x in angles)))
