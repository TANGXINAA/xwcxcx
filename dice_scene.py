"""骰盅皮肤与开盖动画。大厅和对局共用同一套画面，点数由对局传入。"""
import math
from pathlib import Path
import time

from PySide6.QtCore import QPointF, QRect, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPixmap, QRadialGradient
from PySide6.QtWidgets import QFrame, QWidget


DEFAULT_SKIN = "koi"
SKINS = {"koi": "锦鲤跃月", "crane": "丹鹤祥云"}


def _texture(name, skin=DEFAULT_SKIN):
    folder = Path(__file__).parent
    if skin != DEFAULT_SKIN:
        folder = folder / "skins" / skin
    image = QPixmap(str(folder / name))
    if image.isNull():
        raise RuntimeError(f"无法加载骰盘素材 {name}")
    return image


class SkinArt:
    """每个窗口只加载当前皮肤的一套图集，大厅和对局共享。"""

    def __init__(self, key=DEFAULT_SKIN):
        if key not in SKINS:
            raise ValueError("未知的骰盅皮肤")
        self.key = key
        self.cup = _texture("cup3d.png", key).scaledToWidth(600, Qt.SmoothTransformation)
        self.tray = _texture("tray.png", key).scaledToWidth(900, Qt.SmoothTransformation)
        self.lake = _texture("lake.png", key)
        self.frames = _texture("lid45.webp", key)
        # 每格上方是盅身，下方 3/8 格是盅内壁。
        if self.frames.height() * 8 != self.frames.width() * 11:
            raise RuntimeError("骰盅开盖图集尺寸异常")


def skin_preview(key):
    """用实际场景素材绘制选择卡片，不加载另一套开盖图集。"""
    pm = QPixmap(448, 384)
    pm.fill(Qt.transparent)
    with QPainter(pm) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        path = QPainterPath()
        path.addRoundedRect(QRectF(pm.rect()), 20, 20)
        p.setClipPath(path)
        p.drawPixmap(pm.rect(), _texture("lake.png", key))
        p.drawPixmap(QRect(22, 160, 404, 202), _texture("tray.png", key))
        p.drawPixmap(QRect(79, 22, 290, 290), _texture("cup3d.png", key))
    return pm


class LakePanel(QFrame):
    """将远景铺到整个面板，标题和按钮所在的上下两端保留暗色。"""

    def __init__(self, art=None):
        super().__init__()
        self.setObjectName("Stage")
        self.lake = art.lake if art else _texture("lake.png")

    def set_skin(self, art):
        self.lake = art.lake
        self.update()

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            path = QPainterPath()
            path.addRoundedRect(QRectF(self.rect()), 22, 22)
            p.setClipPath(path)
            p.drawPixmap(self.rect(), self.lake)


class DiceStage(QWidget):
    """舞台中心为 x=0，纵向 360 个逻辑单位。盅、盘和骰子分层绘制。"""

    def __init__(self, sound, parent=None, *, art=None):
        super().__init__(parent)
        self.sound = sound
        self.dice_atlas = _texture("dice3d.png")
        self.set_skin(art or SkinArt())
        self.setMinimumHeight(240)
        self.opaque = True
        self.phase = "idle"
        self.has_rolled = False
        self.dice_values = [1] * 5
        self.final_values = [1] * 5
        self.elapsed = 0.0
        self.timer = QTimer(self)
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(16)
        self.timer.timeout.connect(self.step)
        self.on_finish = None

    SHAKE = 1.02
    REVEAL = .62
    CUP_SIZE = 287
    CUP_BASE = 249
    GRID = 6  # render_lid.py 生成 6×6 帧，最后一帧绕后沿开启 45°。

    def set_skin(self, art):
        # 即使在摇盅中切换，也只替换画面，不重置计时、点数和回调。
        self.cup, self.tray, self.lid_frames = art.cup, art.tray, art.frames
        self.update()

    @staticmethod
    def _ease(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def start(self, final_values, on_finish=None):
        if self.phase != "idle":
            return
        self.final_values = list(final_values)
        self.on_finish = on_finish
        self.has_rolled = False
        self.phase = "shaking"
        self.elapsed = 0.0
        self.started_at = time.monotonic()
        self.timer.start()
        self.update()

    def cancel(self):
        self.timer.stop()
        self.phase = "idle"
        self.on_finish = None
        self.update()

    def step(self):
        if self.phase == "idle":
            return
        previous = self.elapsed
        self.elapsed = time.monotonic() - self.started_at
        if self.elapsed >= self.SHAKE + self.REVEAL:
            self.timer.stop()
            self.phase = "idle"
            self.has_rolled = True
            self.dice_values = list(self.final_values)
            cb, self.on_finish = self.on_finish, None
            self.update()
            if cb:
                cb(self.dice_values)
            return
        if self.elapsed >= self.SHAKE:
            if self.phase == "shaking":
                self.sound.play(strong=True)
            self.phase = "revealing"
        elif int(self.elapsed * 7) != int(previous * 7):
            self.sound.play()
        self.update()

    @staticmethod
    def _shadow(p, x, y, rx, ry, alpha):
        p.save()
        p.translate(x, y)
        p.scale(rx, ry)
        shade = QRadialGradient(0, 0, 1)
        shade.setColorAt(0, QColor(3, 8, 26, alpha))
        shade.setColorAt(.62, QColor(3, 8, 26, int(alpha * .64)))
        shade.setColorAt(1, QColor(3, 8, 26, 0))
        p.setPen(Qt.NoPen)
        p.setBrush(shade)
        p.drawEllipse(QPointF(), 1, 1)
        p.restore()

    def _swing(self):
        if self.phase != "shaking":
            return 0.0
        t = self.elapsed / self.SHAKE
        envelope = self._ease(t / .22) * self._ease((1 - t) / .24)
        return envelope * math.sin(math.tau * (3.15 * t + .35 * t * t))

    def _draw_lid(self, p, frame, progress, interior=False):
        # 开盖全程使用同一个绘制矩形，后沿在托盘上的位置固定。
        side = self.CUP_SIZE
        target = QRectF(-side / 2, -.81 * side, side, side)
        if frame == 0:
            image = self.cup
            source = QRectF(image.rect())
        else:
            image = self.lid_frames
            row, col = divmod(frame - 1, self.GRID)
            tile = image.width() // self.GRID
            source = QRectF(col * tile, row * tile * 11 / 8, tile, tile)
            if interior:
                source.translate(0, tile)
                source.setHeight(tile * 3 / 8)
                target.translate(0, side * 3 / 8)
                target.setHeight(side * 3 / 8)
        p.save()
        if not self.opaque:
            p.setOpacity(.40 + .60 * self._ease(progress))
        p.drawPixmap(target, image, source)
        p.restore()

    def _hinge(self, p):
        # 盅口中心和后沿分别位于原画高度的 81% 和 67.7% 处。
        p.save()
        p.translate(0, self.CUP_BASE - .133 * self.CUP_SIZE)
        self._shadow(p, 0, 4, 43, 7, 248)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor("#102333"))
        p.drawRoundedRect(QRectF(-16, -2, 32, 9), 3, 3)
        gold = QLinearGradient(0, -3, 0, 6)
        for stop, color in ((0, "#8B4E1C"), (.28, "#FFF2AB"), (.52, "#D69B47"),
                            (.83, "#70401F"), (1, "#C38A3C")):
            gold.setColorAt(stop, QColor(color))
        p.setBrush(gold)
        for x, width in ((-15, 6), (-8, 16), (9, 6)):
            p.drawRoundedRect(QRectF(x, -3, width, 9), 1.5, 1.5)
        p.restore()

    def _draw_dice(self, p, progress, shake):
        # 同一颗骰子在半透明盅内、揭盅途中和落定后共用一条轨迹。
        tile = self.dice_atlas.width() // 5
        values = self.final_values if self.phase != "idle" else self.dice_values
        motion = math.sin(math.pi * shake) ** 2
        sprites = []
        # 从后往前画，索引始终对应原始点数顺序。
        for i, x0, y0, x1, y1 in (
            (1, -34, 217, -51, 221),
            (3,  34, 216,  50, 223),
            (0, -71, 245, -98, 262),
            (4,  71, 245,  98, 263),
            (2,   0, 259,   0, 278),
        ):
            t = self._ease((progress - .08 - .025 * i) / .8)
            size = 54 + 16 * t
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t
            hop = (7 + 2 * abs(i - 2)) * 4 * t * (1 - t)
            angle = (i - 2) * (1 - t) * 9
            face = values[i]
            if motion:
                phase = (3.5 * shake + .37 * i) % 1
                hop += 100 * motion * 4 * phase * (1 - phase)
                x += (6 * math.sin(math.tau * phase) - .12 * x0) * motion
                angle += 85 * motion * math.sin(math.tau * phase)
                if shake < .8:
                    face = (int(shake * 14) + i) % 6 + 1
            self._shadow(p, x + 6, y + size * .37, size * .6, size * .24, 150)
            self._shadow(p, x, y + size * .41, size * .44, size * .13, int(196 / (1 + hop / 12)))
            sprites.append((i, x, y - hop, size, angle, face))
        for i, x, y, size, angle, face in sprites:
            p.save()
            p.translate(x, y)
            p.rotate(angle)
            source = QRectF(i * tile, (face - 1) * tile, tile, tile)
            p.drawPixmap(QRectF(-size / 2, -size / 2, size, size), self.dice_atlas, source)
            p.restore()

    @staticmethod
    def _glints(p, progress):
        # 提盅时从两侧散开的金色微光。落定后不再触发重绘。
        p.setPen(Qt.NoPen)
        for i in range(16):
            t = (progress - .1 - (i * 7 % 9) * .03) / .61
            if not 0 < t < 1:
                continue
            x = (1 if i % 2 else -1) * (70 + (i * 37 % 62) + 39 * t)
            y = 219 - (102 + i * 23 % 88) * t + 49 * t * t
            radius = (1.1 + i % 3 * .4) * math.sin(t * math.pi)
            p.setBrush(QColor(255, 218, 137, 214))
            p.drawEllipse(QPointF(x, y), radius * .7, radius)

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            zoom = min(self.width() / 400, self.height() / 360)
            p.translate(self.width() / 2, (self.height() - 360 * zoom) / 2)
            p.scale(zoom, zoom)
            progress = 1.0 if self.has_rolled else 0.0
            if self.phase == "revealing":
                progress = (self.elapsed - self.SHAKE) / self.REVEAL
            self._shadow(p, 0, 307, 201, 51, 220)
            p.drawPixmap(QRectF(-197, 160, 394, 197), self.tray, QRectF(self.tray.rect()))

            swing = self._swing()
            x, base = 19 * swing, self.CUP_BASE - 10 * abs(swing)
            frame = round(progress * self.GRID ** 2)
            opening = self._ease(progress)
            # 影子逐渐收向后沿，仍与盘面接触。
            self._shadow(p, x, 251 - 40 * opening, 157 - 16 * opening, 61 - 28 * opening, 222)
            self._shadow(p, x, base + 40 - 78 * opening, 129 - 25 * opening, 19, 205)

            if frame:
                self._hinge(p)
            p.translate(x, base)
            p.rotate(6 * swing)
            if frame:
                self._draw_lid(p, frame, progress, interior=True)
            show_inside = self.phase == "shaking" and not self.opaque
            if self.has_rolled or self.phase == "revealing" or show_inside:
                p.save()
                p.translate(0, -self.CUP_BASE)
                shake = self.elapsed / self.SHAKE if self.phase == "shaking" else 0
                self._draw_dice(p, progress, shake)
                if self.phase == "revealing":
                    self._glints(p, progress)
                p.restore()
            self._draw_lid(p, frame, progress)
