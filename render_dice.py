"""离线生成骰子图集。开发时运行一次，游戏运行时只需 PNG。"""
from pathlib import Path

import numpy as np
from PIL import Image

TILE = 160
ANGLES = (35, 64, 18, 54, 27)
# 顶面从 1 到 6，对面相加为 7，前面、右面随顶面旋转。
SIDES = ((2, 3), (6, 3), (2, 6), (2, 1), (1, 3), (5, 3))
PIPS = (
    ((0, 0),),
    ((-1, -1), (1, 1)),
    ((-1, -1), (0, 0), (1, 1)),
    ((-1, -1), (-1, 1), (1, -1), (1, 1)),
    ((-1, -1), (-1, 1), (0, 0), (1, -1), (1, 1)),
    tuple((x, y) for x in (-1, 1) for y in (-1, 0, 1)),
)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)


def render(angle):
    # 正交相机，光线与倒圆角的立方体求交。
    a, e = np.radians([angle, 46])
    eye = np.array([np.sin(a)*np.cos(e), -np.cos(a)*np.cos(e), np.sin(e)])
    right = np.array([np.cos(a), np.sin(a), 0])
    up = np.cross(eye, right)
    n = TILE * 2
    axis = ((np.arange(n) + .5) / n - .5) * 2.76
    point = (axis[None, :, None]*right - axis[:, None, None]*up + eye*2.3).astype('f')
    for _ in range(36):
        delta = point - point.clip(-.45, .45)
        distance = np.linalg.norm(delta, axis=2) - .55
        point -= distance.clip(0, .22)[:, :, None] * eye
    normal = unit(point - point.clip(-.45, .45))
    nx, ny, nz = normal @ right, normal @ up, normal @ eye
    light = unit(np.array([-.42, .8, .48]))
    diffuse = (.5 + .5*(nx*light[0] + ny*light[1] + nz*light[2]))
    gloss = np.maximum(0, -.27*nx + .39*ny + .88*nz)**32
    shade = .49 + .45*diffuse + .043*ny + .31*gloss + .08*(1-nz)**3
    white = shade[:, :, None]*[255, 257, 264] - [0, 0, 2]
    x, y, z = point.transpose(2, 0, 1)
    for top, (front, side) in enumerate(SIDES, 1):
        color = white.copy()
        for face, plane, u, v in ((top, z, x, y), (front, -y, x, z), (side, x, y, z)):
            radius = .27 if face == 1 else (.151 if face == 6 else .17)
            d = np.minimum.reduce([np.hypot(u-i*.395, v-j*.395) for i,j in PIPS[face-1]]) / radius
            pigment = [235, 28, 44] if face in (1, 4) else [15, 21, 37]
            mask = (plane > .949) & (d < 1.0)
            ink = (.9 + .18*ny - .32*d**6)[:, :, None]*pigment
            color[mask] = ink[mask] + (d[mask]**3 * 22)[:, None]
            color[(plane > .949) & (d >= 1) & (d < 1.09)] *= .87
        rgba = np.dstack((color.clip(0, 255), (distance < .002)*255))
        yield Image.fromarray(rgba.astype('uint8')).resize((TILE, TILE), Image.Resampling.LANCZOS)


if __name__ == "__main__":
    atlas = Image.new("RGBA", (len(ANGLES)*TILE, 6*TILE))
    for col, angle in enumerate(ANGLES):
        for row, tile in enumerate(render(angle)):
            atlas.paste(tile, (col*TILE, row*TILE))
    atlas.save(Path(__file__).with_name("dice3d.png"))
