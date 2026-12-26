"""Perspective camera point transform with depth clipping."""

from math import sin,cos

VERTICES=[(x,y,z) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
def camera(angle,distance=4,near=.1):
    points=[]
    for x,y,z in VERTICES:
        rx=x*cos(angle)-z*sin(angle)
        depth=x*sin(angle)+z*cos(angle)+distance
        if depth<=near: continue
        points.append({"x":rx/depth,"y":y/depth,"depth":depth})
    return points
def analyze(data):
    frames=[]
    for angle in data["angles"]:
        points=camera(angle)
        frames.append({"angle":angle,"visible_vertices":len(points),
                       "bounds":[min(p["x"] for p in points),min(p["y"] for p in points),
                                 max(p["x"] for p in points),max(p["y"] for p in points)]})
    return {"frames":frames}
