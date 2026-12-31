# -*- coding: utf-8 -*-
"""摇骰音效：固定某一种 / 随机（不与上一次重复）。

此模块不依赖 Qt，选音效与随机去重逻辑可直接复用到未来的网页版。
"""

import os
import random
import sys

try:
    import winsound
except ImportError:
    winsound = None

SOUND_NAMES = [
    "摇骰子",
    "掷骰子",
    "摇骰子",
    "骰子滚动（三颗）",
    "赌场现场投掷",
    "摇骰子",
]
RANDOM_KEY = "random"
DEFAULT_KEY = "1"


def sound_dir():
    """开发时读项目 sounds/，打包后读 exe 内嵌的临时资源目录。"""
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return os.path.join(base, "sounds")
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")


def normalize_key(key):
    if key == RANDOM_KEY:
        return RANDOM_KEY
    try:
        n = int(key)
        if 1 <= n <= len(SOUND_NAMES):
            return str(n)
    except (TypeError, ValueError):
        pass
    return DEFAULT_KEY


class DiceSound:
    def __init__(self, key=DEFAULT_KEY, muted=False):
        self.mode = normalize_key(key)
        self.muted = bool(muted)
        self._last = None
        self.last_error = None

    def wav_path(self, idx):
        return os.path.join(sound_dir(), "dice_%d.wav" % idx)

    def set_mode(self, key):
        self.mode = normalize_key(key)
        self._last = None

    def label(self):
        if self.muted:
            return "已静音"
        if self.mode == RANDOM_KEY:
            return "随机"
        return "%s 号 · %s" % (self.mode, SOUND_NAMES[int(self.mode) - 1])

    def pick(self):
        """返回本次摇骰要播的编号；随机模式避免连续两次抽到同一个。"""
        if self.mode != RANDOM_KEY:
            return int(self.mode)
        n = len(SOUND_NAMES)
        if n <= 1:
            return 1
        idx = random.choice([i for i in range(1, n + 1) if i != self._last])
        self._last = idx
        return idx

    def _emit(self, path):
        if winsound is None:
            self.last_error = "winsound unavailable"
            return
        try:
            # winsound 不支持 SND_MEMORY | SND_ASYNC，必须按文件路径异步播放
            winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            self.last_error = None
        except Exception as e:
            self.last_error = repr(e)

    def play(self, strong=False):
        """一次摇骰调用一次，播放选中的完整音效（strong 仅兼容旧签名）。"""
        if self.muted:
            return
        self._emit(self.wav_path(self.pick()))

    def preview(self, idx):
        """设置页试听指定编号，不受静音开关影响，也不改变随机状态。"""
        self._emit(self.wav_path(idx))
