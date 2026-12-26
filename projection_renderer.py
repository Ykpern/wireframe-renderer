import math
from pathlib import Path
VERTICES = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
EDGES = [(i, j) for i, a in enumerate(VERTICES) for j, b in enumerate(VERTICES) if i < j and sum((x != y for x, y in zip(a, b))) == 1]

def project(v, angle):
    x, y, z = v
    c, s = (math.cos(angle), math.sin(angle))
    x, z = (c * x + s * z, -s * x + c * z)
    depth = z + 5
    return (200 + x * 130 / depth, 200 - y * 130 / depth)

def render(angle):
    pts = [project(v, angle) for v in VERTICES]
    lines = ''.join((f'<line x1="{pts[a][0]}" y1="{pts[a][1]}" x2="{pts[b][0]}" y2="{pts[b][1]}" stroke="#4f83cc" stroke-width="3"/>' for a, b in EDGES))
    return '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400"><rect width="400" height="400" fill="#101828"/>' + lines + '</svg>'
if __name__ == '__main__':
    Path('cube.svg').write_text(render(0.5))
    print('Generated cube.svg')
