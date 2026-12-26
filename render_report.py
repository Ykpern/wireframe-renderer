"""Generate a rotation sequence of 3D cube projections, compute visible bounding boxes and edge lengths and create independent SVG frames."""
import math
from projection_renderer import VERTICES, EDGES, project, render

def base_run(data):
    frames = []
    for angle in data['angles']:
        points = [project(v, angle) for v in VERTICES]
        xs = [p[0] for p in points]
        ys = [p[1] for p in points]
        frames.append({'angle': angle, 'bounds': [min(xs), min(ys), max(xs), max(ys)], 'edge_count': len(EDGES), 'mean_edge_length': round(sum((math.dist(points[a], points[b]) for a, b in EDGES)) / len(EDGES), 4), 'svg': render(angle)})
    return {'frames': frames, 'all_edges': all((x['svg'].count('<line') == len(EDGES) for x in frames))}


from camera_projection import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
