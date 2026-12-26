from projection_renderer import render, EDGES, project
assert len(EDGES) == 12
assert project((0, 0, 0), 0) == (200, 200)
assert render(0.5).count('<line') == 12
print('Rendering tests passed')
