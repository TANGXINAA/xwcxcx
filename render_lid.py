"""离线生成 45° 开盖图集。默认生成锦鲤，仙鹤用 python render_lid.py --skin crane。"""
import argparse
import math
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).parent
SIDE = 512
GRID = 6
MAX_ANGLE = math.radians(45)
TRAY_PITCH = math.radians(25)
# 原画各水平截面的中心高度、外半径。最上方是封闭的平面，最下方是圆角包边。
PROFILE = (
    (111, 0), (111, 150), (111, 300), (113, 311), (118, 322),
    (127, 332), (138, 338), (150, 340), (162, 338), (167, 336),
    (180, 349), (200, 364), (220, 377), (250, 393), (300, 414),
    (350, 429), (400, 440), (500, 456), (600, 471), (700, 489),
    (800, 508), (900, 531), (930, 540), (950, 546), (960, 555),
    (980, 570), (1000, 577), (1020, 580), (1029, 578), (1034, 570),
    (1036, 553),
)
RADIUS = 553
CROWN_PITCH = math.asin(.25)
PITCH = math.asin(.338)
HINGE = 1036 - RADIUS * math.sin(PITCH)
# 弱透视投影以冠部中心的后退量确定整只盅的画面比例。
# 盅身、卷边与内壁共用同一比例，避免盅顶变窄、盅口被拉宽。
CAMERA_DISTANCE = 2090
CROWN_HEIGHT = (HINGE + RADIUS * math.sin(CROWN_PITCH) - PROFILE[0][0]) / math.cos(CROWN_PITCH)


def view_scale(angle):
    retreat = CROWN_HEIGHT * math.sin(angle) + RADIUS * (1 - math.cos(angle))
    return CAMERA_DISTANCE / (CAMERA_DISTANCE + retreat)


def surface():
    """将剖面绕竖轴旋转，各环的俯视角按原画上下两个椭圆校准。"""
    rings = np.array(PROFILE, dtype='f')
    v, radius = rings[:, 0:1], rings[:, 1:2]
    pitch = np.arcsin(np.interp(v, (150, 1020), (math.sin(CROWN_PITCH), math.sin(PITCH))))
    a = np.linspace(-math.pi, math.pi, 129)
    x, z = radius * np.sin(a), radius * np.cos(a)
    # d 为到后侧支点的水平距离，h 为到盘面的高度，uv 用于采样原画。
    d = RADIUS + z
    h = (HINGE + RADIUS * np.sin(pitch) - v) / np.cos(pitch)
    uv = np.stack((627 + x, v + z * np.sin(pitch)), -1)
    verts = np.arange(x.size).reshape(x.shape)
    tl, tr = verts[:-1, :-1], verts[:-1, 1:]
    bl, br = verts[1:, :-1], verts[1:, 1:]
    faces = np.stack((tl, tr, bl, bl, tr, br), -1).reshape(-1, 3)
    return x, d, h, pitch, uv, faces


def project(mesh, angle):
    x, d, h, pitch, uv, faces = mesh
    # 后沿 (d=0, h=0) 始终不动。前沿抬升，盅顶向远端转去。
    c, s = math.cos(angle), math.sin(angle)
    forward = d * c - h * s
    up = d * s + h * c
    scale = view_scale(angle)
    # 随着盅身远离观察者，原画中近大远小的俯角逐渐过渡到托盘的俯角。
    pitch = pitch + (TRAY_PITCH - pitch) * angle / MAX_ANGLE
    y = HINGE + (forward * np.sin(pitch) - up * np.cos(pitch)) * scale
    pos = np.stack((627 + x * scale, y, forward * np.cos(pitch) + up * np.sin(pitch)), -1)
    # 露出盅口后，背面的金边由单独的内壁层绘制，避免挡住后排骰子。
    if angle > pitch[-1, 0]:
        back = (h < 46) & (d < RADIUS * .95)
        faces = faces[~back.ravel()[faces].all(1)]
    return pos.reshape(-1, 3), uv.reshape(-1, 2), faces

def texels(pos, uv, faces, pixels):
    """按三角形的外接矩形批量光栅化，取离相机最近的可见面。"""
    xy = pos[:, :2] * (pixels / 1254) - .5
    a, b, c = xy[faces].transpose(1, 0, 2)
    ab, ac = b - a, c - a
    det = ab[:, 0] * ac[:, 1] - ab[:, 1] * ac[:, 0]
    lo = np.ceil(xy[faces].min(1)).astype(int).clip(0, pixels - 1)
    hi = np.floor(xy[faces].max(1)).astype(int).clip(0, pixels - 1)
    w, h = (hi - lo + 1).T
    counts = np.where(det > 1e-6, w * h, 0)
    # 展开每个三角形覆盖的像素，用重心坐标同时插值深度和纹理位置。
    idx = np.repeat(np.arange(len(faces)), counts)
    offsets = np.arange(len(idx)) - (counts.cumsum() - counts)[idx]
    x = lo[idx, 0] + offsets % w[idx]
    y = lo[idx, 1] + offsets // w[idx]
    dx, dy = x - a[idx, 0], y - a[idx, 1]
    u = (dx * ac[idx, 1] - dy * ac[idx, 0]) / det[idx]
    v = (dy * ab[idx, 0] - dx * ab[idx, 1]) / det[idx]
    inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001)
    tri, dst = faces[idx[inside]], (y * pixels + x)[inside]
    weights = np.stack((1-u-v, u, v), 1)[inside]
    depth = np.sum(pos[tri, 2] * weights, axis=1)
    zbuf = np.full(pixels * pixels, -np.inf)
    np.maximum.at(zbuf, dst, depth)
    front = zbuf[dst] == depth
    src = np.einsum('ij,ijk->ik', weights[front], uv[tri[front]])
    return dst[front], src.T


def lining(angle, pixels, skin):
    """盅口投影是椭圆，最低点固定在后沿。金边和内壁画在骰子后面。"""
    pitch = PITCH + (TRAY_PITCH - PITCH) * angle / MAX_ANGLE
    field = np.zeros((pixels * 3 // 8, pixels, 4), dtype=np.uint8)
    if angle <= pitch:
        return field
    scale = view_scale(angle)
    # 包边的外缘略宽于转轴所在的盅口。
    rx = 573 * scale
    ry = RADIUS * math.sin(angle - pitch) * scale
    axis = (np.arange(pixels, dtype='f') + .5) * (1254 / pixels)
    x = (axis[None, :] - 627) / rx
    y = (axis[pixels*3//8:pixels*3//4, None] - (HINGE - ry)) / ry
    r = np.hypot(x, y)
    # 内壁被卷边遮光，近后沿保留一圈环境反射。
    glow = np.maximum(0, .53*y - .24*x + .38)
    if skin == "crane":
        color = np.array([26, 5, 12]) + glow[..., None]**2 * [105, 44, 24]
    else:
        color = np.array([5, 10, 28]) + glow[..., None]**2 * [22, 72, 90]
    color = color * (1 - .72 * np.clip((r-.72)/.17, 0, 1))[..., None]
    band = np.interp(r, [.888, .905, .923, .942, .957, .98, 1],
                     [.17, .48, .32, .62, 1.22, .86, .32])
    reflection = .74 + .18*y + .14*np.cos(x*15) + .48*np.exp(-((x+.48)/.14)**2)
    gold = (band * reflection)[..., None] * [255, 182, 83] + [21, 10, 5]
    field[:, :, :3] = np.where((r < .888)[..., None], color, gold).clip(0, 255)
    field[:, :, 3] = (r <= 1) * 255
    return field


def render(mesh, angle, texture, skin):
    pixels = SIDE * 2
    pos, uv, faces = project(mesh, angle)
    assert pos[:, 1].min() >= 0 and pos[:, 1].max() < 1254
    assert np.allclose(pos[-1], (627, HINGE, 0)), "后沿转轴偏移"
    # 横向不参与后翻旋转，每一圈的直径应保持相同的缩放比例。
    rings_x = pos[:, 0].reshape(mesh[0].shape)
    assert np.allclose(np.ptp(rings_x, axis=1), np.ptp(mesh[0], axis=1) * view_scale(angle)), "盅身比例失真"
    dst, (u, v) = texels(pos, uv, faces, pixels)
    frame = np.zeros((pixels * pixels, 4), dtype=np.uint8)
    # 原画轮廓是抗锯齿的。采样贴近轮廓的实色像素，透明度由模型几何决定。
    opaque = texture[:, :, 3] > 220
    left = opaque.argmax(axis=1)
    right = 1253 - opaque[:, ::-1].argmax(axis=1)
    row = v.astype(int).clip(36, 1220)
    col = u.astype(int).clip(left[row]+2, right[row]-2)
    frame[dst, :3] = texture[row, col, :3]
    frame[dst, 3] = 255
    layers = np.vstack((frame.reshape(pixels, pixels, 4), lining(angle, pixels, skin)))
    return Image.fromarray(layers).resize((SIDE, SIDE * 11 // 8), Image.Resampling.LANCZOS)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skin", choices=("koi", "crane"), default="koi")
    skin = parser.parse_args().skin
    folder = ROOT if skin == "koi" else ROOT / "skins" / skin
    mesh = surface()
    texture = np.asarray(Image.open(folder / "cup3d.png").convert("RGBA"))
    assert texture.shape == (1254, 1254, 4)
    # 客户端只需按时间依次播放。第 0 帧直接使用摇盅贴图。
    height = SIDE * 11 // 8
    atlas = Image.new("RGBA", (SIDE * GRID, height * GRID))
    for i in range(GRID * GRID):
        t = (i + 1) / (GRID * GRID)
        angle = MAX_ANGLE * t * t * (3 - 2 * t)
        image = render(mesh, angle, texture, skin)
        atlas.paste(image, ((i % GRID) * SIDE, (i // GRID) * height))
    atlas.save(folder / "lid45.webp", quality=95, method=4)


if __name__ == "__main__":
    main()
