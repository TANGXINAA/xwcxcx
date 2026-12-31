# -*- coding: utf-8 -*-
"""下午茶小程序 - 双人对战与三人淘汰赛"""

from html import escape
from string import Template
import json
import math
import os
import random
import secrets
import sys
import tempfile
import time
from datetime import date, datetime

from PySide6.QtCore import QPoint, QPointF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor, QFont, QIcon, QPixmap, QLinearGradient, QPainter, QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFrame, QGridLayout, QHBoxLayout,
    QGraphicsDropShadowEffect,
    QLabel, QLineEdit, QMessageBox, QPushButton, QScrollArea, QSpinBox, QStackedWidget, QTextBrowser, QToolButton, QVBoxLayout, QWidget,
)

import net
from dice_scene import DEFAULT_SKIN, SKINS, DiceStage, LakePanel, SkinArt, skin_preview
from dice_sound import DEFAULT_KEY, RANDOM_KEY, SOUND_NAMES, DiceSound, normalize_key
import rules

APP_NAME = "下午茶小程序"
APP_VER = net.APP_VER
DEFAULT_NAMES = ["甲", "乙", "丙"]
FONT = "Microsoft YaHei UI"

# 同一行分别为锦鲤与仙鹤的配色。按钮、手绘图标和聊天共用这些颜色。
_COLORS = {
    "canvas": ("#F2F6F8", "#F8F1E8"),
    "surface": ("#FFFFFF", "#FFFDF9"),
    "panel": ("#F5F8FA", "#F9F3EC"),
    "line": ("#D9E4EB", "#E8D5C4"),
    "ink": ("#162A41", "#44232A"),
    "secondary": ("#22465E", "#723637"),
    "muted": ("#5E7082", "#80645A"),
    "nav": ("#173754", "#642437"),
    "nav_hover": ("#204E6B", "#833448"),
    "accent": ("#096F76", "#A33325"),
    "accent_dark": ("#076168", "#922B21"),
    "primary_start": ("#0E807E", "#C2422B"),
    "primary_end": ("#0B6871", "#A02120"),
    "primary_edge": ("#09505C", "#761D1A"),
    "focus": ("#299592", "#C86D38"),
    "tint": ("#E9F6F5", "#FCEBDF"),
    "tint_hover": ("#D5EEEB", "#F9DDCB"),
    "tint_pressed": ("#BFE6E3", "#F1C6AD"),
    "tint_line": ("#C1DEDD", "#EBC3AA"),
    "turn": ("#E3F5F2", "#FFF0D3"),
    "turn_edge": ("#91D1C7", "#E3AD5D"),
    "turn_text": ("#116954", "#863D0A"),
    "ready": ("#13725A", "#875017"),
    "success_bg": ("#EDFBF5", "#FFF4DF"),
    "success_line": ("#B6E4DA", "#EDD2A3"),
    "seat0": ("#285092", "#963325"),
    "seat0_bg": ("#D8E7FF", "#FFDBCE"),
    "seat1": ("#096A58", "#755013"),
    "seat1_bg": ("#C8F1E6", "#F8E5AF"),
    "seat2": ("#A13C55", "#7D355C"),
    "seat2_bg": ("#FFDCE5", "#F5DCEC"),
    "disabled": ("#EFF0F8", "#F2ECE7"),
    "disabled_text": ("#717994", "#90786C"),
    "disabled_line": ("#E2E5F2", "#E9DED4"),
    "stage_text": ("#B8CED9", "#F1D9CA"),
    "roll_top": ("#FFE9B3", "#FFF1C6"),
    "roll_bottom": ("#FFC66C", "#F9B64C"),
    "roll_edge": ("#CC8F3F", "#B46527"),
    "roll_text": ("#423220", "#602510"),
    "roll_off": ("#162F44", "#482231"),
    "roll_off_text": ("#B6D3DF", "#F8DFCC"),
    "roll_off_edge": ("#32526A", "#82483F"),
    "switch_on": ("#259D99", "#C86C36"),
    "switch_off": ("#45566A", "#73535A"),
    "shadow": ("#1E3948", "#612B27"),
    "scroll": ("#C5D4DE", "#DDC6B4"),
}
THEMES = {
    "koi": {role: pair[0] for role, pair in _COLORS.items()},
    "crane": {role: pair[1] for role, pair in _COLORS.items()},
}

DICE_RED = "#EE566B"
DICE_DARK = "#162A41"
WHITE = "#FFFFFF"

PIP_LAYOUT = {
    1: [(0.5, 0.5)],
    2: [(0.28, 0.28), (0.72, 0.72)],
    3: [(0.26, 0.26), (0.5, 0.5), (0.74, 0.74)],
    4: [(0.28, 0.28), (0.72, 0.28), (0.28, 0.72), (0.72, 0.72)],
    5: [(0.26, 0.26), (0.74, 0.26), (0.5, 0.5), (0.26, 0.74), (0.74, 0.74)],
    6: [(0.28, 0.24), (0.72, 0.24), (0.28, 0.5), (0.72, 0.5), (0.28, 0.76), (0.72, 0.76)],
}

QSS = Template("""
QWidget { font-family: 'Microsoft YaHei UI'; color: $ink; }
QWidget#Tea, QMainWindow, QDialog#RootDialog, QMessageBox { background: $canvas; }
QFrame#Card { background: $surface; border: 1px solid $line; border-radius: 16px; }
QFrame#HistoryRow { background: $surface; border: 1px solid $line; border-radius: 8px; }
QFrame#StreakRow { background: $panel; border: 1px solid $line; border-radius: 8px; }
QFrame#StreakHot { background: #FFF1F1; border: 1px solid $tint_line; border-radius: 8px; }
QFrame#OnlineBar { background: $surface; border: 1px solid $line; border-radius: 16px; }
QFrame#ScoreRow { background: $panel; border: 1px solid $line; border-radius: 10px; }
QFrame#ScoreTurn { background: $turn; border: 1px solid $turn_edge; border-radius: 10px; }
QWidget#RoundStripInner { background: $surface; }
QFrame#FlowPrev { background: $panel; border: 1px solid $line; border-radius: 12px; }
QFrame#FlowNow { background: $tint; border: 2px solid $focus; border-radius: 12px; }
QFrame#FlowNext { background: $success_bg; border: 1px dashed $tint_line; border-radius: 12px; }
QFrame#FlowIdle { background: $panel; border: 1px dashed $line; border-radius: 12px; }
QFrame#BadgeDone { background: $success_bg; border: 1px solid $success_line; border-radius: 10px; }
QFrame#BadgeWait { background: $panel; border: 1px dashed $line; border-radius: 10px; }
QFrame#BadgeOpen { background: #FBF0DC; border: 1px solid #E0BE8A; border-radius: 10px; }
QFrame#DetailPanel { background: $panel; border: 1px solid $line; border-radius: 12px; }
QLabel#Title { font-size: 21px; font-weight: 600; color: $ink; }
QLabel#SubTitle { font-size: 10px; color: $muted; }
QLabel#OnlineStatus { font-size: 11px; font-weight: 600; color: $secondary; }
QLabel#TableDice { font-size: 10px; color: $muted; }
QLabel#CardTitle { font-size: 13px; font-weight: 600; color: $ink; }
QLabel#StageLabel { font-size: 11px; color: $stage_text; }
QLabel#BigDice { font-size: 21px; font-weight: 600; color: white; letter-spacing: 4px; }
QLabel#Small { font-size: 10px; color: $muted; }
QLabel#Outcome { font-size: 11px; color: $secondary; font-weight: 600; }
QLabel#ScoreName { font-size: 12px; font-weight: 600; color: $ink; }
QLabel#ScoreVal { font-size: 12px; font-weight: 600; color: $accent; }
QLabel#ScoreOut { font-size: 10px; color: $disabled_text; }
QLabel#FlowCap { font-size: 10px; color: $muted; }
QLabel#FlowCapNow { font-size: 10px; color: $accent; font-weight: 600; }
QLabel#FlowMain { font-size: 14px; font-weight: 600; color: $ink; }
QLabel#FlowMainNow { font-size: 16px; font-weight: 700; color: $accent; }
QLabel#FlowSub { font-size: 10px; color: $muted; }
QLabel#BadgeDoneText { font-size: 11px; font-weight: 600; color: $secondary; }
QLabel#BadgeWaitText { font-size: 11px; color: $muted; }
QLabel#BadgeOpenText { font-size: 11px; font-weight: 600; color: #714F12; }
QLabel#TurnBanner { background: $disabled; color: $muted; border: 1px solid $line; border-radius: 10px; padding: 9px 12px; font-size: 14px; font-weight: 600; }
QLabel#TurnBannerOther { background: $tint; color: $accent; border: 1px solid $tint_line; border-radius: 10px; padding: 9px 12px; font-size: 14px; font-weight: 600; }
QLabel#TurnBannerMe { background: $turn; color: $turn_text; border: 1px solid $turn_edge; border-radius: 10px; padding: 9px 12px; font-size: 15px; font-weight: 700; }
QLabel#TurnBannerResult { background: $tint; color: $accent_dark; border: 1px solid $tint_line; border-radius: 12px; padding: 11px 12px; font-size: 16px; font-weight: 700; }
QLabel#TurnBannerStuck { background: #FFF1F1; color: #B83952; border: 2px solid $focus; border-radius: 10px; padding: 9px 12px; font-size: 13px; font-weight: 700; }
QLabel#VerifyResult { background: $success_bg; border: 1px solid $success_line; border-radius: 10px; padding: 8px 10px; font-size: 12px; font-weight: 600; color: $secondary; }
QLabel#StraightTag { background: $nav; border: 1px solid $nav_hover; border-radius: 8px; padding: 6px 10px; font-size: 12px; font-weight: 700; color: #FFE3A7; }
QLabel#StraightNo { background: $panel; border: 1px solid $line; border-radius: 8px; padding: 5px 10px; font-size: 11px; color: $muted; }
QPushButton#RoundBox {
    background: $surface; border: 1px solid $line; border-radius: 10px;
    padding: 4px 2px; font-size: 10px; text-align: center; color: $ink;
}
QPushButton#RoundBox:hover { background: $tint; border-color: $accent; color: $accent; }
QPushButton#RoundBoxLast { background: $tint; border: 1px solid $turn_edge; border-radius: 10px; }
QPushButton#RoundBoxSel { background: $tint_hover; border: 2px solid $accent; border-radius: 10px; color: $accent; font-weight: 600; }
QPushButton#RoundBoxLive { background: $success_bg; border: 1px dashed $tint_line; border-radius: 10px; color: $secondary; }
QTextBrowser#CallSteps { background: $panel; border: 1px solid $line; border-radius: 8px; font-size: 11px; padding: 6px; }
QLabel#StreakName { font-size: 12px; font-weight: 600; color: $ink; }
QLabel#StreakVal { font-size: 11px; color: $muted; }
QLabel#StreakHotVal { font-size: 11px; color: $accent; font-weight: 600; }
QPushButton {
    background: $surface; color: $ink; border: 1px solid $line;
    border-radius: 9px; padding: 7px 14px; font-size: 11px;
}
QPushButton:hover { background: $tint; border-color: $accent; color: $accent; }
QPushButton:pressed { background: $tint_pressed; }
QPushButton:disabled { color: $disabled_text; background: $disabled; border-color: $line; }
QPushButton#Primary { background: $accent; color: white; border: 1px solid $accent; font-size: 12px; font-weight: 600; padding: 9px 18px; }
QPushButton#Primary:hover { background: $accent_dark; border-color: $accent_dark; color: white; }
QPushButton#Primary:disabled { background: $disabled; border-color: $disabled_line; color: $disabled_text; }
QPushButton#Primary:disabled:hover { background: $disabled; border-color: $disabled_line; color: $disabled_text; }
QPushButton#Ghost { background: transparent; border: 1px solid $line; padding: 5px 12px; font-size: 10px; }
QPushButton#Tiny { background: transparent; border: 1px solid $line; padding: 3px 8px; font-size: 10px; border-radius: 6px; }
QPushButton#SoundOption { text-align: left; padding: 8px 14px; }
QPushButton#SoundOption:checked { background: $accent; color: white; border-color: $accent; }
QPushButton#SoundOption:checked:hover { background: $accent_dark; color: white; }
QCheckBox#SoundMute { color: $ink; font-size: 13px; }
QCheckBox#SoundMute:hover { color: $accent; }
QPushButton#DayBtn { background: transparent; border: 1px solid transparent; padding: 7px 2px; font-size: 11px; border-radius: 8px; }
QPushButton#DayBtn:hover { background: $disabled; border-color: $line; color: $accent; }
QPushButton#DaySelected { background: $accent; color: white; border: 1px solid $accent; font-size: 11px; font-weight: 600; padding: 7px 2px; border-radius: 8px; }
QPushButton#DayMarked { background: $panel; color: $secondary; border: 1px solid $line; font-size: 11px; font-weight: 600; padding: 7px 2px; border-radius: 8px; }
QPushButton#DayBtn[today="true"], QPushButton#DayMarked[today="true"] { border: 1px solid $focus; }
QComboBox {
    background: $surface; border: 1px solid $line; border-radius: 9px;
    padding: 6px 10px; font-size: 11px; min-width: 130px;
}
QComboBox:focus { border-color: $accent; }
QComboBox::drop-down { border: none; width: 20px; }
QLineEdit {
    background: $surface; border: 1px solid $line; border-radius: 9px;
    padding: 6px 10px; font-size: 11px;
}
QLineEdit, QTextBrowser, QSpinBox { selection-background-color: $accent; selection-color: white; }
QSpinBox { background: $surface; border: 1px solid $line; border-radius: 7px; padding: 5px; }
QLineEdit:focus, QSpinBox:focus { border-color: $accent; }
QCheckBox { font-size: 10px; color: $stage_text; spacing: 6px; }
QCheckBox::indicator { width: 28px; height: 16px; background: transparent; }
QCheckBox:hover { color: white; }
QScrollArea { border: none; background: transparent; }
QWidget#HistoryInner, QWidget#HistoryViewport { background: $surface; }
QTextBrowser { background: $panel; border: 1px solid $line; border-radius: 8px; font-size: 11px; padding: 6px; }
QScrollBar:vertical { width: 6px; background: transparent; margin: 0; }
QScrollBar::handle:vertical { background: $scroll; border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { height: 7px; background: transparent; margin: 0; }
QScrollBar::handle:horizontal { background: $scroll; border-radius: 3px; min-width: 24px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QPushButton, QLineEdit, QComboBox, QTextBrowser, QLabel#Small, QLabel#OnlineStatus,
QLabel#Outcome, QLabel#StageLabel, QCheckBox, QPushButton#Tiny { font-size: 13px; }
QPushButton#Primary, QLabel#ScoreName, QLabel#ScoreVal { font-size: 15px; }
QLabel#Small { color: $muted; }
QLabel#CardTitle { font-size: 16px; color: $ink; }
QLabel#StageLabel { color: #FFEDC5; font-size: 15px; font-weight: 600; }
QLabel#Hero { font-size: 30px; color: $ink; font-weight: bold; }
QLabel#HeroLight { font-size: 27px; color: #FFE8B1; font-weight: bold; letter-spacing: 4px; }
QPushButton#SkinPicker { background: $surface; border: 1px solid $line; border-radius: 12px; padding: 5px 12px; font-size: 14px; font-weight: 600; }
QPushButton#SkinPicker:hover { background: $tint; border-color: $turn_edge; }
QToolButton#SkinCard { background: $surface; border: 2px solid $line; border-radius: 15px; padding: 9px; font-size: 15px; font-weight: 600; }
QToolButton#SkinCard:hover, QToolButton#SkinCard:focus { border-color: #E2AE5C; }
QToolButton#SkinCard:checked { color: $accent; background: $tint; border-color: $focus; }
QPushButton#Nav { background: transparent; border: none; border-radius: 12px; padding: 10px 17px; font-size: 14px; color: $muted; }
QPushButton#Nav:checked { background: $nav; color: white; font-weight: bold; }
QPushButton#Nav:hover:!checked { background: $tint; color: $nav; }
QPushButton#Roll { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 $roll_top,stop:1 $roll_bottom); border: none; border-bottom: 3px solid $roll_edge; border-radius: 13px; color: $roll_text; font-size: 16px; font-weight: bold; }
QPushButton#Roll:hover { background: #FFE3A6; }
QPushButton#Roll:pressed { background: #F7BB62; border-bottom: 1px solid #D69A43; }
QPushButton#Roll:disabled { background: $roll_off; color: $roll_off_text; border: 1px solid $roll_off_edge; }
QPushButton#Open { border: none; border-radius: 11px; background: $nav; color: white; font-size: 15px; font-weight: bold; }
QPushButton#Open:hover { background: $nav_hover; }
QPushButton#Open:disabled { background: $disabled; color: $disabled_text; }
QFrame#ScoreRow { background: $panel; border: 1px solid $line; }
QLabel#ScoreVal { color: $accent; }
QTextBrowser, QTextBrowser#CallSteps { background: $panel; font-size: 13px; border: none; padding: 8px; }
QLabel#Countdown, QLabel#Overdue { font-size: 14px; font-weight: bold; padding: 4px 10px;
    border-radius: 9px; color: $accent; background: $tint; }
QLabel#Overdue { color: #A72B47; background: #FFE5EC; }
QLabel#CurrentBid { font-size: 17px; font-weight: bold; color: $accent; }
QComboBox#Bid { font-size: 15px; padding-right: 26px; }
QComboBox#Bid::down-arrow { image: none; }
QLabel#Mark { background: $accent; border-radius: 12px; }
QPushButton#Primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 $primary_start,stop:1 $primary_end); border: none; border-bottom: 2px solid $primary_edge; border-radius: 11px; padding: 9px 18px; }
QPushButton#Primary:pressed, QPushButton#Open:pressed { background: $primary_edge; border: none; }
QPushButton#Join { background: $tint; color: $accent; border: 1px solid $tint_line; font-size: 15px; font-weight: bold; border-radius: 12px; }
QPushButton#Join:hover { background: $tint_hover; }
QPushButton#Join:pressed { background: $tint_pressed; }
QPushButton#Send { background: $tint; color: $accent; border: none; font-size: 14px; font-weight: bold; padding: 9px 15px; }
QPushButton#Send:hover { background: $tint_hover; }
QPushButton:focus, QComboBox:focus, QLineEdit:focus { border: 1px solid $focus; }
QComboBox QAbstractItemView { background: $surface; selection-background-color: $tint_hover; selection-color: $accent_dark; border: 1px solid $line; padding: 4px; }
QLabel#Seat { font-size: 13px; font-weight: bold; border-radius: 13px; }
QLabel#Seat[seat="0"] { color: $seat0; background: $seat0_bg; }
QLabel#Seat[seat="1"] { color: $seat1; background: $seat1_bg; }
QLabel#Seat[seat="2"] { color: $seat2; background: $seat2_bg; }
QLabel#Ready { color: $ready; font-size: 12px; }
QLabel#Waiting { color: $muted; font-size: 12px; }
QLabel#StageNote { color: $stage_text; font-size: 12px; }
QLabel#Caption { color: $stage_text; font-size: 14px; }
QLabel#LobbyHint { color: $muted; font-size: 14px; }
QPushButton#Danger { color: #B03755; background: #FFF2F5; border: 1px solid #FADAE1; }
QPushButton#Danger:hover { background: #FFE2EA; }

QPushButton#DayBtn, QPushButton#DayMarked, QPushButton#DaySelected { font-size: 14px; padding: 10px 2px; }
QPushButton#RoundBox, QPushButton#RoundBoxSel, QPushButton#RoundBoxLast, QPushButton#RoundBoxLive { font-size: 12px; padding: 4px; }
QLabel#FlowSub, QLabel#FlowCap, QLabel#FlowCapNow, QLabel#TableDice { font-size: 12px; }
QLabel#StreakName, QLabel#StreakVal, QLabel#StreakHotVal { font-size: 13px; }
QFrame#StreakHot { border-color: #FADCE5; background: #FFF5F7; }
QPushButton#Primary:disabled, QPushButton#Primary:disabled:hover, QPushButton#Open:disabled { background: $disabled; color: $disabled_text; border: 1px solid $disabled_line; }

""")


def app_dir():
    if getattr(sys, "frozen", False):
        base = os.path.dirname(os.path.abspath(sys.executable))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    data_dir = os.path.join(base, "data")
    try:
        os.makedirs(data_dir, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=data_dir) as probe:
            probe.write(b"1")
        return base
    except OSError:
        fallback = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_NAME)
        os.makedirs(os.path.join(fallback, "data"), exist_ok=True)
        return fallback


BASE_DIR = app_dir()
DATA_DIR = os.path.join(BASE_DIR, "data")
RECORDS_FILE = os.path.join(DATA_DIR, "records.json")
CONFIG_FILE = os.path.join(DATA_DIR, "config.json")


def empty_records():
    return {"rolls": {}, "outcomes": {}, "manual_streaks": {}, "manual_win_streaks": {}}


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            return data
    except (OSError, ValueError):
        pass
    return default


def atomic_write_json(path, data):
    tmp = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path),
                                      delete=False)
    try:
        with tmp as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp.name, path)
    finally:
        if os.path.exists(tmp.name):
            os.remove(tmp.name)


def load_config():
    cfg = load_json(CONFIG_FILE, {})
    names = cfg.get("names")
    if not (isinstance(names, list) and len(names) == 3 and all(isinstance(n, str) and n.strip() for n in names)):
        names = list(DEFAULT_NAMES)
    slot = cfg.get("my_slot", 0)
    if not isinstance(slot, int) or slot not in (0, 1, 2):
        slot = 0
    token = cfg.get("cpolar_token", "")
    if not isinstance(token, str):
        token = ""
    own = cfg.get("my_name")
    skin = cfg.get("skin")
    if not isinstance(skin, str) or skin not in SKINS:
        skin = DEFAULT_SKIN
    return {"names": [n.strip() for n in names], "my_slot": slot, "cpolar_token": token.strip(),
            "skin": skin, "my_name": own if isinstance(own, str) else "",
            "dice_sound": normalize_key(cfg.get("dice_sound", DEFAULT_KEY)),
            "dice_sound_muted": bool(cfg.get("dice_sound_muted", False))}


def save_config(cfg):
    atomic_write_json(CONFIG_FILE, cfg)


def load_records():
    rec = load_json(RECORDS_FILE, empty_records())
    for key in ("rolls", "outcomes", "manual_streaks", "manual_win_streaks"):
        if not isinstance(rec.get(key), dict):
            rec[key] = {}
    return rec


def save_records(rec):
    atomic_write_json(RECORDS_FILE, rec)


def valid_outcome(winner, first_lose, second_lose):
    vals = [winner, first_lose, second_lose]
    return all(isinstance(v, int) and 0 <= v <= 2 for v in vals) and len(set(vals)) == 3


def outcome_text(outcome, names):
    if not outcome:
        return ""
    names = outcome.get("names", names)
    if outcome.get("best_of") in (3, 5):
        a, b = outcome["result"]
        return "%s · %s %d : %d %s · %s 获胜" % (
            rules.series_label(outcome["best_of"]), names[outcome["winner"]], a, b,
            names[outcome["loser"]], names[outcome["winner"]])
    if not valid_outcome(outcome.get("winner"), outcome.get("first_lose"), outcome.get("second_lose")):
        return ""
    return "赢 %s · 先输 %s · 后输 %s" % (
        names[outcome["winner"]],
        names[outcome["first_lose"]],
        names[outcome["second_lose"]],
    )


def score_change(result, names):
    if result.get("checks"):
        losers = [c["loser_slot"] for c in result["checks"]]
        return "、".join("%s +%d 分" % (names[s], losers.count(s)) for s in dict.fromkeys(losers))
    if result.get("winner_slot") is not None:
        return "%s 赢得本局" % names[result["winner_slot"]]
    return "%s +1 分" % names[result["loser_slot"]]


def active_days(rec):
    return set(rec["outcomes"].keys()) | set(rec["rolls"].keys())


def compute_streaks(rec, today=None):
    """按日期顺序计算连败与连胜（按一整把算）：赢清零连败、连胜 +1；输则相反。

    手动基线之后的局继续自动累加；旧存档没有 manual_win_streaks 时连胜从记录推算。
    """
    manual = rec.get("manual_streaks", {})
    manual_win = rec.get("manual_win_streaks", {})
    days = sorted(rec.get("outcomes", {}).keys())
    today = today or date.today().strftime("%Y-%m-%d")
    result = []
    for i in range(3):
        m = manual.get(str(i)) or {}
        manual_current = m.get("current")
        since = m.get("since")
        has_manual_current = isinstance(manual_current, int) and manual_current >= 0 and isinstance(since, str)
        cur = manual_current if has_manual_current else 0
        auto_best = 0

        mw = manual_win.get(str(i)) or {}
        w_manual_current = mw.get("current")
        w_since = mw.get("since")
        has_w_manual = isinstance(w_manual_current, int) and w_manual_current >= 0 and isinstance(w_since, str)
        win_cur = w_manual_current if has_w_manual else 0
        win_auto_best = 0

        for d in days:
            o = rec["outcomes"][d]
            if o.get("best_of") in (3, 5):
                if i not in (o.get("winner"), o.get("loser")):
                    continue
            elif not valid_outcome(o.get("winner"), o.get("first_lose"), o.get("second_lose")):
                continue
            won = (o["winner"] == i)
            if (not has_manual_current) or d > since:
                if won:
                    cur = 0
                else:
                    cur += 1
                auto_best = max(auto_best, cur)
            if (not has_w_manual) or d > w_since:
                if won:
                    win_cur += 1
                else:
                    win_cur = 0
                win_auto_best = max(win_auto_best, win_cur)
        manual_best = m.get("best", 0) if isinstance(m.get("best"), int) else 0
        w_manual_best = mw.get("best", 0) if isinstance(mw.get("best"), int) else 0
        result.append({
            "current": cur,
            "best": max(auto_best, manual_best, cur),
            "auto_best": auto_best,
            "manual_best": manual_best,
            "win_current": win_cur,
            "win_best": max(win_auto_best, w_manual_best, win_cur),
            "win_auto_best": win_auto_best,
            "win_manual_best": w_manual_best,
        })
    return result


def set_manual_streak(rec, idx, current=None, best=None, today=None, win=False):
    today = today or date.today().strftime("%Y-%m-%d")
    key = "manual_win_streaks" if win else "manual_streaks"
    m = rec.setdefault(key, {}).setdefault(str(idx), {})
    if current is not None:
        m["current"] = max(0, int(current))
        m["since"] = today
    if best is not None:
        m["best"] = max(0, int(best))
    return rec


def clear_manual_streaks(rec):
    rec["manual_streaks"] = {}
    rec["manual_win_streaks"] = {}
    return rec


def draw_die(painter, cx, cy, size, value, angle=0.0, shadow=True):
    """带柔影、圆角高光与凹点的立体骰子。"""
    painter.save()
    painter.translate(cx, cy)
    painter.rotate(angle)
    half = size / 2.0
    rad = max(5.0, size * 0.18)

    if shadow:
        for off, alpha in ((4.0, 26), (2.0, 42)):
            s = QColor("#0D1A17")
            s.setAlpha(alpha)
            painter.setPen(Qt.NoPen)
            painter.setBrush(s)
            painter.drawRoundedRect(-half + 1, -half + off, size, size, rad, rad)

    grad = QLinearGradient(-half, -half, half, half)
    grad.setColorAt(0.0, QColor("#FFFDF8"))
    grad.setColorAt(0.55, QColor("#F7F2E8"))
    grad.setColorAt(1.0, QColor("#E7DFD0"))
    painter.setPen(QPen(QColor("#C9BFAE"), 1.0))
    painter.setBrush(grad)
    painter.drawRoundedRect(-half, -half, size, size, rad, rad)

    # 内缘高光，制造微微凸起的打磨感
    inner = QColor(WHITE)
    inner.setAlpha(130)
    painter.setPen(QPen(inner, 1.0))
    painter.setBrush(Qt.NoBrush)
    painter.drawRoundedRect(-half + 2, -half + 2, size - 4, size - 4, rad - 1, rad - 1)

    base = QColor(DICE_RED) if value in (1, 4) else QColor(DICE_DARK)
    edge = QColor("#8E3320") if value in (1, 4) else QColor("#0E1211")
    for fx, fy in PIP_LAYOUT[value]:
        px, py = -half + size * fx, -half + size * fy
        pr = size * (0.115 if value == 1 else 0.086)
        # 凹点边缘暗影
        painter.setPen(Qt.NoPen)
        sh = QColor("#B6AA96")
        sh.setAlpha(120)
        painter.setBrush(sh)
        painter.drawEllipse(QPointF(px + 0.5, py + 0.8), pr + 0.6, pr + 0.6)
        pg = QRadialGradient(QPointF(px - pr * 0.3, py - pr * 0.35), pr * 1.35)
        pg.setColorAt(0.0, base.lighter(135))
        pg.setColorAt(0.65, base)
        pg.setColorAt(1.0, edge)
        painter.setBrush(pg)
        painter.drawEllipse(QPointF(px, py), pr, pr)
        glint = QColor(WHITE)
        glint.setAlpha(95)
        painter.setBrush(glint)
        painter.drawEllipse(QPointF(px - pr * 0.32, py - pr * 0.34), pr * 0.24, pr * 0.24)
    painter.restore()


class DiceStrip(QWidget):
    """精致的 5 颗点数展示条（仅自己可见）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = None
        self.setMinimumHeight(44)

    def set_values(self, values):
        self.values = list(values) if values else None
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        if not self.values:
            painter.setPen(QColor("#D1E0E6"))
            f = QFont(FONT, 10)
            painter.setFont(f)
            painter.drawText(self.rect(), Qt.AlignCenter, "摇一摇后仅自己可见")
            return
        size = 30
        gap = 11
        total = len(self.values) * size + (len(self.values) - 1) * gap
        start = (self.width() - total) / 2.0 + size / 2.0
        y = self.height() / 2.0
        for i, v in enumerate(self.values):
            draw_die(painter, start + i * (size + gap), y, size, v)


class CenteredDialog(QDialog):
    def __init__(self, parent=None, title=""):
        super().__init__(parent)
        self.setObjectName("RootDialog")
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(320)
        # 有父窗口时由 Qt 继承该窗口的主题，避免弹窗锁定旧配色。
        if parent is None:
            self.setStyleSheet(QSS.substitute(THEMES[DEFAULT_SKIN]))

    def showEvent(self, event):
        super().showEvent(event)
        if self.parent():
            pg = self.parent().frameGeometry()
            sg = self.frameGeometry()
            self.move(pg.x() + (pg.width() - sg.width()) // 2, pg.y() + (pg.height() - sg.height()) // 2)

    @staticmethod
    def message(parent, title, text):
        from PySide6.QtWidgets import QMessageBox
        box = QMessageBox(QMessageBox.Warning, title, text, QMessageBox.Ok, parent)
        box.exec()


def restyle(w, name):
    """切换 objectName 后重新套用样式。"""
    if w.objectName() != name:
        w.setObjectName(name)
    w.style().unpolish(w)
    w.style().polish(w)


def dispose(w):
    """立刻把控件从界面上摘掉再销毁。

    只用 deleteLater() 的话，控件在被真正删除前仍挂在父节点下继续绘制，
    重建时旧控件会叠在新控件上（日历、方框条尤其明显）。
    """
    if w is None:
        return
    w.setParent(None)
    w.hide()
    w.deleteLater()


def add_shadow(w, blur=18, dy=3, alpha=15):
    """给卡片加一层柔和投影，让界面有层次感。"""
    eff = QGraphicsDropShadowEffect(w)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    c = QColor(THEMES[DEFAULT_SKIN]["shadow"])
    c.setAlpha(alpha)
    eff.setColor(c)
    w.setGraphicsEffect(eff)


def clear_layout(lay, keep_last=False):
    """清空布局里的控件；keep_last=True 时保留末尾的弹性占位。"""
    limit = 1 if keep_last else 0
    while lay.count() > limit:
        item = lay.takeAt(0)
        w = item.widget()
        if w is not None:
            dispose(w)
        else:
            sub = item.layout()
            if sub is not None:
                clear_layout(sub)
                sub.deleteLater()


class FlowBox(QFrame):
    """轮次流程里的一格：上面小标题，下面主文字 + 补充说明。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("FlowIdle")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 6, 10, 6)
        lay.setSpacing(1)
        self.cap = QLabel("")
        self.cap.setObjectName("FlowCap")
        self.main = QLabel("")
        self.main.setObjectName("FlowMain")
        self.main.setWordWrap(True)
        self.sub = QLabel("")
        self.sub.setObjectName("FlowSub")
        self.sub.setWordWrap(True)
        lay.addWidget(self.cap)
        lay.addWidget(self.main)
        lay.addWidget(self.sub)
        self.setMinimumHeight(58)

    def set_content(self, cap, main, sub, kind="idle"):
        """kind: prev / now / next / idle"""
        self.cap.setText(cap)
        self.main.setText(main)
        self.sub.setText(sub)
        self.sub.setVisible(bool(sub))
        restyle(self, {"prev": "FlowPrev", "now": "FlowNow",
                       "next": "FlowNext"}.get(kind, "FlowIdle"))
        restyle(self.cap, "FlowCapNow" if kind == "now" else "FlowCap")
        restyle(self.main, "FlowMainNow" if kind == "now" else "FlowMain")


class RoundDetailPanel(QFrame):
    """单小局完整记录，页内展开用（不弹窗）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("DetailPanel")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(6)
        head = QHBoxLayout()
        self.title = QLabel("")
        self.title.setObjectName("CardTitle")
        head.addWidget(self.title)
        head.addStretch()
        self.btn_close = QPushButton("收起")
        self.btn_close.setObjectName("Tiny")
        head.addWidget(self.btn_close)
        lay.addLayout(head)
        self.info = QLabel("")
        self.info.setObjectName("Small")
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        self.steps = QTextBrowser()
        self.steps.setObjectName("CallSteps")
        self.steps.setMinimumHeight(70)
        self.steps.setMaximumHeight(120)
        lay.addWidget(self.steps)
        self.dice_box = QVBoxLayout()
        self.dice_box.setSpacing(4)
        lay.addLayout(self.dice_box)
        self.verdict = QLabel("")
        self.verdict.setObjectName("Outcome")
        self.verdict.setWordWrap(True)
        lay.addWidget(self.verdict)
        self.score = QLabel("")
        self.score.setObjectName("Small")
        self.score.setWordWrap(True)
        lay.addWidget(self.score)
        self.nxt = QLabel("")
        self.nxt.setObjectName("Small")
        self.nxt.setWordWrap(True)
        lay.addWidget(self.nxt)
        self.setVisible(False)

    def clear_dice(self):
        clear_layout(self.dice_box)

    def load(self, entry, names, order):
        self.title.setText("第 %s 局 · %s" % (entry.get("no", "?"), entry.get("phase", "")))
        opener = entry.get("opener_slot")
        opener_name = names[opener] if isinstance(opener, int) and 0 <= opener < 3 else "?"
        fc = entry.get("final_call") or {}
        self.info.setText("%s · %s" % (opener_name, entry["summary"]) if entry.get("checks") else
                          "开骰：%s　·　最终叫法：%s" % (opener_name, rules.call_text(fc) if fc else "—"))

        lines = []
        for i, c in enumerate(entry.get("calls", []), 1):
            s = c.get("slot", 0)
            nm = names[s] if isinstance(s, int) and 0 <= s < 3 else "?"
            mark = "（1 点不再万能）" if c.get("face") == 1 else ""
            lines.append("%d. %s 喊 %d 个 %d%s" % (i, nm, c.get("count", 0), c.get("face", 0), mark))
        lines.append("· %s 开骰" % opener_name)
        self.steps.setPlainText("\n".join(lines) if lines else "暂无叫法记录")

        self.clear_dice()
        straights = entry.get("straights") or []
        baozi_faces = entry.get("baozi_faces") or {}
        for s in order:
            d = (entry.get("dice") or {}).get(str(s))
            if isinstance(d, list):
                bz = baozi_faces.get(str(s))
                tag = " · 顺子" if s in straights else (" · 豹子%s" % bz if bz is not None else "")
                is_tag = bool(tag)
                row = QHBoxLayout()
                nm = QLabel(names[s] + tag)
                nm.setObjectName("StraightTag" if is_tag else "ScoreName")
                nm.setFixedWidth(104 if is_tag else 52)
                row.addWidget(nm)
                strip = DiceStrip()
                strip.set_values(d)
                strip.setMinimumHeight(34)
                row.addWidget(strip, 1)
                self.dice_box.addLayout(row)

        self.verdict.setText("判定：%s（%s）" % (entry.get("detail", ""), entry.get("summary", "")))
        sb, sa = entry.get("scores_before", {}), entry.get("scores_after", {})
        score_txt = "　".join(
            "%s %s→%s" % (names[s], sb.get(str(s), "?"), sa.get(str(s), "?"))
            for s in order
        )
        self.score.setText("%s　｜　比分变化：%s" % (score_change(entry, names), score_txt))
        nxt = entry.get("next_first")
        if isinstance(nxt, int) and 0 <= nxt < 3:
            reason = "先输淘汰，下局由顺序后一位先喊" if entry.get("event") == "eliminated" else "下局由本局输家先喊"
            self.nxt.setText("下局先喊：%s（%s）" % (names[nxt], reason))
            self.nxt.setVisible(True)
        else:
            self.nxt.setVisible(False)
        self.setVisible(True)


class RollBadge(QFrame):
    """某个人的摇骰状态徽章：未摇 / 已摇 / 已亮。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("BadgeWait")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(9, 4, 9, 4)
        lay.setSpacing(6)
        self.dot = QLabel("○")
        self.dot.setObjectName("BadgeWaitText")
        self.name = QLabel("")
        self.name.setObjectName("BadgeWaitText")
        self.state = QLabel("")
        self.state.setObjectName("BadgeWaitText")
        lay.addWidget(self.dot)
        lay.addWidget(self.name)
        lay.addWidget(self.state)

    def set_content(self, name, state, me=False):
        """state: wait / done / open"""
        if state == "done":
            mark, txt, frame, tname = "●", "已摇", "BadgeDone", "BadgeDoneText"
        elif state == "open":
            mark, txt, frame, tname = "◆", "已亮牌", "BadgeOpen", "BadgeOpenText"
        else:
            mark, txt, frame, tname = "○", "未摇", "BadgeWait", "BadgeWaitText"
        self.dot.setText(mark)
        self.name.setText(name + ("（我）" if me else ""))
        self.state.setText(txt)
        restyle(self, frame)
        for w in (self.dot, self.name, self.state):
            restyle(w, tname)


def line_icon(kind, color):
    """使用同一组矢量描边，按两倍分辨率绘制小图标。"""
    pix = QPixmap(48, 48)
    pix.fill(Qt.transparent)
    pix.setDevicePixelRatio(2)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(color), 1.9, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    if kind == "dice":
        p.translate(12, 12)
        p.rotate(-14)
        p.drawRoundedRect(-9, -9, 18, 18, 5, 5)
        p.setBrush(QColor(color))
        p.setPen(Qt.NoPen)
        for x, y in PIP_LAYOUT[5]:
            p.drawEllipse(QPointF(18*x-9, 18*y-9), 1.4, 1.4)
    elif kind == "history":
        p.drawEllipse(QPointF(12, 12), 9, 9)
        p.drawLine(12, 7, 12, 12)
        p.drawLine(12, 12, 16, 14)
    elif kind == "stats":
        for x, y in ((5,13),(12,5),(19,9)):
            p.drawRoundedRect(x-2, y, 4, 20-y, 1, 1)
    elif kind == "settings":
        for y, x in ((6,9),(12,16),(18,7)):
            p.drawLine(3, y, x-2, y)
            p.drawLine(x+2, y, 21, y)
            p.drawEllipse(QPointF(x,y), 2.1, 2.1)
    elif kind == "plus":
        p.drawLine(5,12,19,12)
        p.drawLine(12,5,12,19)
    elif kind == "enter":
        p.drawLine(3,12,15,12)
        p.drawLine(10,7,15,12)
        p.drawLine(10,17,15,12)
        p.drawLine(19,5,19,19)
    elif kind == "copy":
        p.drawRoundedRect(8,8,12,13,3,3)
        p.drawLine(4,15,4,4)
        p.drawLine(4,4,14,4)
    p.end()
    return pix


class SkinDialog(CenteredDialog):
    def __init__(self, parent, current):
        super().__init__(parent, "切换骰盅皮肤")
        self.selected = current
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(12)
        title = QLabel("骰盅皮肤")
        title.setObjectName("Title")
        layout.addWidget(title)
        cards = QHBoxLayout()
        cards.setSpacing(12)
        for key, name in SKINS.items():
            card = QToolButton()
            card.setObjectName("SkinCard")
            card.setCursor(Qt.PointingHandCursor)
            card.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
            card.setIcon(QIcon(skin_preview(key)))
            card.setIconSize(QSize(224, 192))
            card.setText(name + ("  ✓ 当前" if current == key else ""))
            card.setAccessibleName(name)
            card.setCheckable(True)
            card.setChecked(current == key)
            card.clicked.connect(lambda checked, k=key: self.choose(k))
            cards.addWidget(card)
        layout.addLayout(cards)
        hint = QLabel("点击皮肤即可切换，大厅和对局同步生效，仅自己可见。")
        hint.setObjectName("Small")
        layout.addWidget(hint)

    def choose(self, key):
        self.selected = key
        self.accept()


class SoundDialog(CenteredDialog):
    def __init__(self, parent, sound):
        super().__init__(parent, "摇骰音效")
        self.sound = sound
        self.selected = sound.mode
        self.muted = sound.muted
        self.options = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 22)
        layout.setSpacing(8)
        title = QLabel("摇骰音效")
        title.setObjectName("Title")
        layout.addWidget(title)
        hint = QLabel("每次摇骰播放一段完整实录骰子声；选「随机」则每次从 6 段里换着播，不会连续重复。")
        hint.setObjectName("Small")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        rows = [(RANDOM_KEY, "随机（每次摇骰换一段）")] + [
            (str(i), "%d 号 · %s" % (i, name)) for i, name in enumerate(SOUND_NAMES, 1)
        ]
        for key, label in rows:
            row = QHBoxLayout()
            row.setSpacing(8)
            opt = QPushButton(label)
            opt.setObjectName("SoundOption")
            opt.setCheckable(True)
            opt.setChecked(key == self.selected)
            opt.clicked.connect(lambda checked, k=key: self.choose(k))
            self.options[key] = opt
            row.addWidget(opt, 1)
            if key != RANDOM_KEY:
                preview = QPushButton("▶")
                preview.setObjectName("Tiny")
                preview.setFixedWidth(40)
                preview.clicked.connect(lambda _, k=key: self.sound.preview(int(k)))
                row.addWidget(preview)
            layout.addLayout(row)
        mute = QCheckBox("静音（摇骰时不播放）")
        mute.setObjectName("SoundMute")
        mute.setChecked(self.muted)
        mute.toggled.connect(self.set_muted)
        layout.addWidget(mute)
        tip = QLabel("点「▶」可随时试听任意一段，不受静音开关影响。关闭窗口即保存。")
        tip.setObjectName("Small")
        layout.addWidget(tip)

    def choose(self, key):
        self.selected = key
        for k, btn in self.options.items():
            btn.setChecked(k == key)

    def set_muted(self, checked):
        self.muted = checked


class CupSwitch(QCheckBox):
    colors = THEMES[DEFAULT_SKIN]

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(self.colors["switch_on" if self.isChecked() else "switch_off"]))
        y = self.height() // 2
        p.drawRoundedRect(0, y - 8, 28, 16, 8, 8)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QPointF(20 if self.isChecked() else 8, y), 6, 6)


class BidCombo(QComboBox):
    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(QPen(self.palette().text().color(), 1.8))
        x, y = self.width() - 18, self.height() // 2
        painter.drawLine(x - 5, y - 2, x, y + 3)
        painter.drawLine(x, y + 3, x + 5, y - 2)


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.skin = SkinArt(self.cfg.get("skin", DEFAULT_SKIN))
        self.records = load_records()
        self.names = self.cfg["names"]
        self.my_slot = self.cfg["my_slot"]
        self.selected_day = date.today().strftime("%Y-%m-%d")
        self.cal_year = date.today().year
        self.cal_month = date.today().month
        self.sound = DiceSound(self.cfg["dice_sound"], self.cfg["dice_sound_muted"])

        self.host = None
        self.guest = None
        self.invite_text = ""
        self.suppress_sync = False
        self.claimed = set()  # 已提交昵称的在线座位
        self._pending_name = ""
        self._result_dialog = None
        self._result_key = None

        self.game = rules.new_game()
        self.round = rules.new_round(self.game)
        self.call_log = []
        self.round_log = []
        self.chat_log = []
        self.my_dice = None
        self.my_salt = None
        self._reveal_sent = False
        self._last_reveal_at = 0.0
        self.round_id = 0
        self._last_round_id = -1
        self._order_seen = False
        self._reveal_started_at = 0.0
        self._reveal_nudge_at = 0.0
        self._reveal_warn = ""
        self._version_warn = False
        self._sync_notice = ""
        self.turn_timer = QTimer(self)
        self.turn_timer.setInterval(200)
        self.turn_timer.timeout.connect(self._tick_turn)
        self._turn_key = None
        self._turn_deadline = 0.0
        self._turn_notified = False
        self.reveal_timer = QTimer(self)
        self.reveal_timer.setInterval(1500)
        self.reveal_timer.timeout.connect(self._poll_reveal)
        # 房主心跳同步：公网丢包后，所有窗口最多 2.5 秒自动对齐，绝不出现「别人喊完了我这还灰着」
        self.heartbeat_timer = QTimer(self)
        self.heartbeat_timer.setInterval(2500)
        self.heartbeat_timer.timeout.connect(self._heartbeat)

        self.setWindowTitle(APP_NAME)
        self.setObjectName("Tea")
        self.resize(1040, 680)
        self.setMinimumSize(900, 600)
        self.build_ui()
        self._style_skin()
        for button in self.findChildren(QPushButton):
            button.setCursor(Qt.PointingHandCursor)
        self.select_day(self.selected_day)
        self.update_online_bar()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 14, 22, 20)
        root.setSpacing(14)
        header = QHBoxLayout()
        mark = QLabel()
        mark.setPixmap(line_icon("dice", "#FFFFFF"))
        mark.setObjectName("Mark")
        mark.setFixedSize(40, 40)
        mark.setAlignment(Qt.AlignCenter)
        header.addWidget(mark)
        title = QLabel(APP_NAME)
        title.setObjectName("Title")
        header.addWidget(title)
        header.addStretch()
        self.skin_button = QPushButton("换肤")
        self.skin_button.setObjectName("SkinPicker")
        self.skin_button.setIconSize(QSize(24, 24))
        self.skin_button.setFocusPolicy(Qt.TabFocus)
        self.skin_button.clicked.connect(self.open_skin_dialog)
        header.addWidget(self.skin_button)
        header.addSpacing(8)
        self.pages = QStackedWidget()
        self.nav = []
        for i, label in enumerate(("牌桌", "本把回看", "战绩", "设置")):
            btn = QPushButton(label)
            btn.setObjectName("Nav")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.clicked.connect(lambda checked, idx=i: self.pages.setCurrentIndex(idx))
            header.addWidget(btn)
            self.nav.append(btn)
        self.nav[0].setChecked(True)
        self.nav[1].setToolTip("查看喊骰顺序和每局亮牌")
        root.addLayout(header)
        root.addWidget(self.pages, 1)

        self.table_pages = QStackedWidget()
        self.pages.addWidget(self.table_pages)
        table = QWidget()
        layout = QVBoxLayout(table)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        layout.addWidget(self.build_online_bar())
        body = QHBoxLayout()
        body.setSpacing(14)
        body.addLayout(self.build_left(), 11)
        right = QVBoxLayout()
        right.setSpacing(12)
        right.addWidget(self.build_call_card())
        right.addWidget(self.build_chat_card(), 1)
        body.addLayout(right, 10)
        layout.addLayout(body, 1)
        self.table_pages.addWidget(self.build_lobby())
        self.table_pages.addWidget(table)

        review = self.secondary_page()
        review.addLayout(self.flow_row)
        card, lay, _ = self.card("本局喊骰")
        lay.addWidget(self.call_steps)
        review.addWidget(card)
        review.addWidget(self.build_round_strip_card())
        review.addStretch()

        history = self.secondary_page()
        columns = QHBoxLayout()
        columns.setSpacing(14)
        columns.addWidget(self.build_history_card(), 3)
        side = QVBoxLayout()
        side.addWidget(self.build_streak_card())
        side.addStretch()
        columns.addLayout(side, 2)
        history.addLayout(columns, 1)

        settings = self.secondary_page()
        card, lay, _ = self.card("个人偏好")
        for name, text, action in (
                ("玩家昵称", "修改名字", self.open_rename),
                ("连胜与连败", "调整记录", self.open_streak_dialog),
                ("摇骰音效", self.sound.label(), self.open_sound_dialog),
                ("房主联机配置", "设置 cpolar 令牌", self.open_token_dialog)):
            row = QHBoxLayout()
            row.addWidget(QLabel(name))
            row.addStretch()
            button = QPushButton(text)
            button.clicked.connect(action)
            if name == "摇骰音效":
                self.sound_btn = button
            row.addWidget(button)
            lay.addLayout(row)
        settings.addWidget(card)
        card, lay, _ = self.card("房间管理")
        lay.addWidget(self.online_status)
        lay.addWidget(self.claim_label)
        lay.addWidget(self.table_label)
        lay.addWidget(self.badge_row_widget)
        row = QHBoxLayout()
        row.addWidget(self.btn_scores)
        row.addStretch()
        row.addWidget(self.btn_close_room)
        self.btn_leave = QPushButton("退出房间")
        self.btn_leave.setObjectName("Danger")
        self.btn_leave.clicked.connect(self.leave_room)
        row.addWidget(self.btn_leave)
        lay.addLayout(row)
        settings.addWidget(card)
        settings.addStretch()

    def secondary_page(self):
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        page = QWidget()
        scroll.setWidget(page)
        page.setAutoFillBackground(False)
        col = QVBoxLayout(page)
        col.setContentsMargins(1, 1, 6, 8)
        col.setSpacing(14)
        self.pages.addWidget(scroll)
        return col

    def _style_skin(self):
        self.skin_button.setIcon(QIcon(self.skin.cup))
        self.skin_button.setToolTip("切换骰盅皮肤 · 当前为" + SKINS[self.skin.key])
        colors = THEMES[self.skin.key]
        self.setStyleSheet(QSS.substitute(colors))
        self.opaque_cb.colors = colors
        self.opaque_cb.update()
        for btn, kind in zip(self.nav, ("dice", "history", "stats", "settings")):
            icon = QIcon(line_icon(kind, colors["muted"]))
            icon.addPixmap(line_icon(kind, WHITE), QIcon.Normal, QIcon.On)
            btn.setIcon(icon)
        self.btn_join.setIcon(QIcon(line_icon("enter", colors["accent"])))
        self.btn_copy_invite.setIcon(QIcon(line_icon("copy", colors["accent"])))
        for effect in self.findChildren(QGraphicsDropShadowEffect):
            shadow = QColor(colors["shadow"])
            shadow.setAlpha(effect.color().alpha())
            effect.setColor(shadow)
        # 聊天昵称是富文本，换色时保留正在阅读的位置。
        bar = self.chat_browser.verticalScrollBar()
        position = bar.value()
        self.render_chat()
        bar.setValue(position)

    def open_skin_dialog(self):
        try:
            dialog = SkinDialog(self, self.skin.key)
        except RuntimeError:
            CenteredDialog.message(self, "未加载皮肤", "无法读取皮肤预览，请检查素材文件。")
            return
        accepted = dialog.exec()
        key = dialog.selected
        dialog.deleteLater()
        if not accepted or key == self.skin.key:
            return
        # 新素材与本机配置都就绪后再一起替换，失败时保留原画面。
        try:
            art = SkinArt(key)
            save_config(dict(self.cfg, skin=key))
        except (OSError, RuntimeError):
            CenteredDialog.message(self, "未切换皮肤", "请检查皮肤文件和配置目录的写入权限。")
            return
        self.cfg["skin"] = key
        self._apply_skin(art)

    def open_sound_dialog(self):
        dlg = SoundDialog(self, self.sound)
        dlg.exec()
        key, muted = dlg.selected, dlg.muted
        dlg.deleteLater()
        self.sound.set_mode(key)
        self.sound.muted = muted
        save_config(dict(self.cfg, dice_sound=key, dice_sound_muted=muted))
        self.cfg["dice_sound"] = key
        self.cfg["dice_sound_muted"] = muted
        self.sound_btn.setText(self.sound.label())

    def _apply_skin(self, art):
        self.skin = art
        for widget in (self.lobby_panel, self.table_panel, self.demo_stage, self.dice_stage):
            widget.set_skin(art)
        self._style_skin()

    def build_lobby(self):
        page = QWidget()
        row = QHBoxLayout(page)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(16)
        self.lobby_panel = felt = LakePanel(self.skin)
        art = QVBoxLayout(felt)
        art.setContentsMargins(18, 36, 18, 36)
        title = QLabel("好友摇骰")
        title.setObjectName("HeroLight")
        art.addWidget(title, 0, Qt.AlignCenter)
        self.demo_stage = demo = DiceStage(self.sound, art=self.skin)
        demo.has_rolled = True
        demo.dice_values = [4, 2, 1, 6, 5]
        demo.setMaximumHeight(390)
        art.addWidget(demo, 1)
        caption = QLabel("双人对战   ·   三人淘汰赛   ·   每人 5 颗骰子")
        caption.setObjectName("Caption")
        art.addWidget(caption, 0, Qt.AlignCenter)
        row.addWidget(felt, 11)
        card = QFrame()
        card.setObjectName("Card")
        actions = QVBoxLayout(card)
        actions.setContentsMargins(42, 32, 42, 32)
        actions.setSpacing(14)
        actions.addStretch()
        title = QLabel("一起摇一把")
        title.setObjectName("Hero")
        actions.addWidget(title)
        hint = QLabel("创建房间邀请一到两位好友，或粘贴邀请加入。")
        hint.setObjectName("LobbyHint")
        hint.setWordWrap(True)
        actions.addWidget(hint)
        actions.addSpacing(16)
        for button in (self.btn_create, self.btn_join):
            button.setMinimumHeight(48)
            actions.addWidget(button)
        actions.addSpacing(14)
        note = QLabel("首次建房需要设置 cpolar 令牌。加入房间无需设置。")
        note.setWordWrap(True)
        note.setObjectName("Small")
        actions.addWidget(note)
        actions.addStretch()
        row.addWidget(card, 10)
        return page

    def build_online_bar(self):
        bar = QFrame()
        bar.setObjectName("OnlineBar")
        lay = QVBoxLayout(bar)
        lay.setContentsMargins(14, 10, 14, 10)
        lay.setSpacing(7)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.online_status = QLabel("未创建或加入房间")
        self.online_status.setObjectName("OnlineStatus")
        self.phase_label = QLabel()
        self.phase_label.setObjectName("CardTitle")
        row.addWidget(self.phase_label)
        row.addStretch()
        self.btn_create = QPushButton("创建房间")
        self.btn_create.setObjectName("Primary")
        self.btn_create.setIcon(QIcon(line_icon("plus", "#FFFFFF")))
        self.btn_create.clicked.connect(self.create_room)
        self.btn_join = QPushButton("加入房间")
        self.btn_join.setObjectName("Join")
        self.btn_join.clicked.connect(self.join_room)

        self.btn_scores = QPushButton("设置比分")
        self.btn_scores.setObjectName("Join")
        self.btn_scores.clicked.connect(self.open_scores_dialog)
        self.btn_copy_invite = QPushButton("复制邀请")
        self.btn_copy_invite.clicked.connect(self.copy_invite)
        self.btn_close_room = QPushButton("关闭房间")
        self.btn_close_room.setObjectName("Danger")
        self.btn_close_room.clicked.connect(self.close_room)

        row.addWidget(self.btn_copy_invite)
        lay.addLayout(row)

        self.claim_label = QLabel("")
        self.claim_label.setObjectName("Small")

        self.turn_banner = QLabel("请每人摇骰一次定顺序")
        self.turn_banner.setObjectName("TurnBanner")
        self.turn_banner.setAlignment(Qt.AlignCenter)

        # 轮次流程条：上一手 / 现在轮到 / 再下一位
        flow_row = QHBoxLayout()
        flow_row.setSpacing(8)
        self.flow_prev = FlowBox()
        self.flow_now = FlowBox()
        self.flow_next = FlowBox()
        flow_row.addWidget(self.flow_prev, 1)
        arrow1 = QLabel("→")
        arrow1.setObjectName("FlowCap")
        flow_row.addWidget(arrow1)
        flow_row.addWidget(self.flow_now, 1)
        arrow2 = QLabel("→")
        arrow2.setObjectName("FlowCap")
        flow_row.addWidget(arrow2)
        flow_row.addWidget(self.flow_next, 1)
        self.flow_row = flow_row

        # 摇骰状态徽章行
        self.table_label = QLabel("")
        self.table_label.setObjectName("TableDice")
        badge_row = QHBoxLayout()
        badge_row.setSpacing(8)
        self.roll_badges = []
        for _ in range(3):
            b = RollBadge()
            self.roll_badges.append(b)
            badge_row.addWidget(b)
        badge_row.addStretch()
        self.badge_row_widget = QWidget()
        self.badge_row_widget.setLayout(badge_row)

        score_row = QHBoxLayout()
        score_row.setSpacing(8)
        self.score_labels = []
        self.seat_labels = []
        for i in range(3):
            box = QFrame()
            box.setObjectName("ScoreRow")
            h = QHBoxLayout(box)
            h.setContentsMargins(10, 8, 12, 8)
            h.setSpacing(6)
            nm = QLabel()
            nm.setObjectName("ScoreName")
            vl = QLabel("0")
            vl.setObjectName("ScoreVal")
            avatar = QLabel()
            avatar.setObjectName("Seat")
            avatar.setProperty("seat", str(i))
            avatar.setFixedSize(26, 26)
            avatar.setAlignment(Qt.AlignCenter)
            status = QLabel()
            self.seat_labels.append((avatar, status))
            h.addWidget(avatar)
            h.addWidget(nm)
            h.addWidget(status)
            h.addStretch()
            h.addWidget(vl)
            score_row.addWidget(box, 1)
            self.score_labels.append((nm, vl))
        lay.addLayout(score_row)
        add_shadow(bar)
        self.online_bar = bar
        return bar

    def build_left(self):
        col = QVBoxLayout()
        col.setSpacing(12)
        self.table_panel = stage = LakePanel(self.skin)
        stage.setMinimumHeight(250)
        s = QVBoxLayout(stage)
        s.setContentsMargins(18, 14, 18, 14)
        s.setSpacing(6)
        top = QHBoxLayout()
        lab = QLabel("我的骰盅")
        lab.setObjectName("StageLabel")
        top.addWidget(lab)
        note = QLabel("仅自己可见 · 以顶面为准")
        note.setObjectName("StageNote")
        top.addWidget(note)
        top.addStretch()
        self.opaque_cb = CupSwitch("不透明盅")
        self.opaque_cb.setCursor(Qt.PointingHandCursor)
        self.opaque_cb.setChecked(True)
        self.opaque_cb.stateChanged.connect(self.on_opaque_changed)
        top.addWidget(self.opaque_cb)
        s.addLayout(top)

        self.dice_stage = DiceStage(self.sound, art=self.skin)
        self.dice_stage.setMinimumHeight(200)
        s.addWidget(self.dice_stage, 1)

        self.straight_label = QLabel("")
        self.straight_label.setObjectName("StraightTag")
        self.straight_label.setWordWrap(True)
        self.straight_label.setVisible(False)
        s.addWidget(self.straight_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)
        self.roll_btn = QPushButton("摇一摇（空格）")
        self.roll_btn.clicked.connect(self.start_roll)
        btn_row.addWidget(self.roll_btn, 1)
        s.addLayout(btn_row)
        add_shadow(stage, blur=26, dy=6, alpha=40)
        self.roll_btn.setObjectName("Roll")
        self.roll_btn.setMinimumHeight(44)
        self.straight_label.setAlignment(Qt.AlignCenter)
        col.addWidget(stage, 1)
        return col

    def build_call_card(self):
        card, lay, head = self.card("本局操作")
        self.bid_title = head.itemAt(0).widget()
        self.call_state = QLabel("当前：尚未开喊")
        self.call_state.setObjectName("CurrentBid")
        self.countdown = QLabel()
        self.countdown.setObjectName("Countdown")
        head.addWidget(self.countdown)
        head.addWidget(self.call_state)
        self.turn_banner.setWordWrap(True)
        lay.addWidget(self.turn_banner)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.call_combo = BidCombo()
        self.call_combo.setObjectName("Bid")
        self.call_combo.setMinimumWidth(145)
        self.call_combo.setMaxVisibleItems(10)
        self.call_combo.setMinimumHeight(40)
        self.call_combo.setToolTip("展开选择点数和数量")
        row.addWidget(self.call_combo, 1)
        self.btn_call = QPushButton("喊骰")
        self.btn_call.setMinimumHeight(40)
        self.btn_call.setObjectName("Primary")
        self.btn_call.clicked.connect(lambda: self.send_call())
        self.btn_open = QPushButton("开骰")
        self.btn_open.setObjectName("Open")
        self.btn_open.setMinimumHeight(40)
        self.btn_open.clicked.connect(lambda: self.open_dice())
        self.btn_jump = QPushButton("跳开")
        self.btn_double = QPushButton("双开")
        for button, mode in ((self.btn_jump, "jump"), (self.btn_double, "double")):
            button.setMinimumHeight(40)
            button.setObjectName("Open")
            button.clicked.connect(lambda checked=False, m=mode: self.open_dice(m))
        row.addWidget(self.btn_call)
        row.addWidget(self.btn_open)
        row.addWidget(self.btn_jump)
        row.addWidget(self.btn_double)
        lay.addLayout(row)
        self.verify_label = QLabel("")
        self.verify_label.setObjectName("Small")
        self.verify_label.setWordWrap(True)
        lay.addWidget(self.verify_label)
        self.reveal_label = QLabel("")
        self.reveal_label.setObjectName("Small")
        self.reveal_label.setWordWrap(True)
        lay.addWidget(self.reveal_label)
        self.call_steps = QTextBrowser()
        self.call_steps.setObjectName("CallSteps")
        self.call_steps.setMinimumHeight(54)
        self.call_steps.setMaximumHeight(120)
        self.call_steps.setOpenExternalLinks(False)
        btn_row = QHBoxLayout()
        self.btn_next_round = QPushButton("下一局")
        self.btn_next_round.setObjectName("Primary")
        self.btn_next_round.clicked.connect(lambda: self._update_result(reopen=True))
        self.btn_new_game = QPushButton("开始新的一把")
        self.btn_new_game.setObjectName("Primary")
        self.btn_new_game.clicked.connect(self.new_game)
        btn_row.addStretch()
        btn_row.addWidget(self.btn_next_round)
        btn_row.addWidget(self.btn_new_game)
        lay.addLayout(btn_row)
        self.call_card = card
        return card

    def build_round_strip_card(self):
        card, lay, head = self.card("小局记录")
        self.round_count_label = QLabel("点方框看这一局的完整记录")
        self.round_count_label.setObjectName("Small")
        head.addWidget(self.round_count_label)
        self.round_scroll = QScrollArea()
        self.round_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.round_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.round_scroll.setWidgetResizable(True)
        self.round_scroll.setFixedHeight(96)
        inner = QWidget()
        inner.setObjectName("RoundStripInner")
        self.round_strip_layout = QHBoxLayout(inner)
        self.round_strip_layout.setContentsMargins(6, 6, 6, 2)
        self.round_strip_layout.setSpacing(8)
        self.round_strip_layout.addStretch()
        self.round_scroll.setWidget(inner)
        lay.addWidget(self.round_scroll)

        # 页内详情面板：点方框后在这里展开，不再弹窗
        self.round_detail = RoundDetailPanel()
        self.round_detail.btn_close.clicked.connect(self.hide_round_detail)
        lay.addWidget(self.round_detail)
        self.selected_round_no = None
        return card

    def build_chat_card(self):
        card, lay, head = self.card("房间聊天")
        self.chat_browser = QTextBrowser()
        self.chat_browser.setMinimumHeight(60)
        self.chat_browser.setPlaceholderText("还没有消息，和大家打个招呼吧")
        self.chat_browser.setOpenExternalLinks(False)
        lay.addWidget(self.chat_browser, 1)
        row = QHBoxLayout()
        row.setSpacing(8)
        self.chat_input = QLineEdit()
        self.chat_input.setMinimumHeight(38)
        self.chat_input.setPlaceholderText("说点什么，回车发送")
        self.chat_input.returnPressed.connect(self.send_chat)
        b_send = QPushButton("发送")
        b_send.setObjectName("Send")
        b_send.clicked.connect(self.send_chat)
        row.addWidget(self.chat_input, 1)
        row.addWidget(b_send)
        lay.addLayout(row)
        self.chat_card = card
        return card

    def card(self, title):
        card = QFrame()
        card.setObjectName("Card")
        add_shadow(card)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(8)
        head = QHBoxLayout()
        lab = QLabel(title)
        lab.setObjectName("CardTitle")
        head.addWidget(lab)
        head.addStretch()
        lay.addLayout(head)
        return card, lay, head

    def build_streak_card(self):
        card, lay, head = self.card("连胜 / 连败榜")
        adjust = QPushButton("调整记录")
        adjust.setObjectName("Tiny")
        adjust.clicked.connect(self.open_streak_dialog)
        head.addWidget(adjust)
        body = QWidget()
        body.setObjectName("FoldBody")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(6)
        note = QLabel("每把结束后统计，括号内为最长纪录")
        note.setObjectName("Small")
        bl.addWidget(note)
        self.streak_box = QVBoxLayout()
        self.streak_box.setSpacing(6)
        bl.addLayout(self.streak_box)

        lay.addWidget(body)
        self.render_streaks()
        self.streak_card = card
        return card

    def build_history_card(self):
        card, lay, head = self.card("按日期查看")
        self.cal_label = QLabel("")
        self.cal_label.setObjectName("Small")
        head.addWidget(self.cal_label)
        b_prev = QPushButton("‹")
        b_prev.setObjectName("Tiny")
        b_prev.clicked.connect(self.prev_month)
        b_next = QPushButton("›")
        b_next.setObjectName("Tiny")
        b_next.clicked.connect(self.next_month)
        b_today = QPushButton("今天")
        b_today.setObjectName("Tiny")
        b_today.clicked.connect(self.goto_today)
        head.addWidget(b_prev)
        head.addWidget(b_next)
        head.addWidget(b_today)
        body = QWidget()
        body.setObjectName("FoldBody")
        bl = QVBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(8)

        self.cal_grid = QGridLayout()
        self.cal_grid.setSpacing(4)
        self.cal_grid.setHorizontalSpacing(4)
        bl.addLayout(self.cal_grid)

        self.outcome_summary = QLabel("")
        self.outcome_summary.setObjectName("Outcome")
        self.outcome_summary.setWordWrap(True)
        bl.addWidget(self.outcome_summary)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.viewport().setObjectName("HistoryViewport")
        self.history_inner = QWidget()
        self.history_inner.setObjectName("HistoryInner")
        self.history_layout = QVBoxLayout(self.history_inner)
        self.history_layout.setContentsMargins(0, 0, 4, 0)
        self.history_layout.setSpacing(5)
        self.history_layout.addStretch()
        self.scroll.setWidget(self.history_inner)
        bl.addWidget(self.scroll, 1)

        # 历史小局：页内展开，不弹窗
        self.hist_detail = RoundDetailPanel()
        self.hist_detail.btn_close.clicked.connect(self.hide_hist_rounds)
        self.hist_detail.setVisible(False)
        bl.addWidget(self.hist_detail)
        self.scroll.setMinimumHeight(130)
        lay.addWidget(body)
        self.hist_day = None
        self.hist_round_no = None
        return card

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.pages.currentIndex():
            self.nav[0].click()
            return
        if event.key() == Qt.Key_Space and self.pages.currentIndex() == 0 and self.is_online():
            w = QApplication.focusWidget()
            if isinstance(w, (QComboBox, QLineEdit)):
                return
            self.start_roll()
            return
        super().keyPressEvent(event)

    def on_opaque_changed(self, state):
        self.dice_stage.opaque = bool(state)
        self.dice_stage.update()

    def is_online(self):
        return self.host is not None or (self.guest is not None and self.guest.link is not None)

    def is_my_turn(self):
        return self.is_online() and self.cur_turn() == self.my_slot and self.my_slot in self.game["active"]

    def cur_turn(self):
        """当前该谁行动；轮次指向已不在场的人时按顺序兜底，避免在场的人全都点不了。"""
        if self.game["phase"] == "done":
            return None
        turn = self.round.get("turn_slot")
        if turn is not None and turn in self.game["active"]:
            return turn
        return rules.effective_turn(self.game)

    # ---------- 摇骰与本地承诺 ----------

    def start_roll(self):
        if self.dice_stage.phase != "idle" or self.round["verify"] is not None:
            return
        if not set(self.game["active"]) <= self.claimed:
            return
        # 一局只摇一次：已提交承诺后绝不重摇，否则会换掉点数/盐，导致别人开骰时校验失败
        if self.my_dice is not None or self.round["commits"].get(self.my_slot) is not None:
            return
        if not self.is_online():
            CenteredDialog.message(self, "尚未连接", "请先创建房间或加入房主房间。")
            return
        if not self.game.get("order_set"):
            if self.my_slot not in self.game["order_rolls"]:
                self.sound.play()
                if self.host:
                    self._roll_order(self.my_slot)
                else:
                    self.guest.send({"t": "order_roll", "round_id": self.round_id})
            return
        if self.my_slot not in self.game["active"]:
            CenteredDialog.message(self, "已淘汰", "你已先输淘汰，正在等另外两人单挑。")
            return
        if self.round["awaiting_reveal"]:
            return
        if self.game["phase"] == "done":
            CenteredDialog.message(self, "本把已结束", "请房主开新的一把。")
            return
        started_round_id = self.round_id
        started_verify = self.round["verify"]
        self.roll_btn.setEnabled(False)
        self.roll_btn.setText("摇动中…")
        final = rules.roll_dice()

        def done(dice):
            # 动画期间状态可能已被开骰/结算/下一局推进，落到旧回调时必须整段放弃
            if (self.round_id != started_round_id
                    or self.round["verify"] != started_verify
                    or self.round["awaiting_reveal"]
                    or self.game["phase"] == "done"
                    or self.round["commits"].get(self.my_slot) is not None):
                self.refresh_all()
                return
            self.my_dice = list(dice)
            self.my_salt = secrets.token_hex(16)
            commit = rules.make_commit(self.my_slot, self.my_dice, self.my_salt)
            if self.host is not None:
                self.round["commits"][self.my_slot] = commit
                self.send_sync()
                self.refresh_all()
            elif self.guest is not None:
                if not self.guest.send({"t": "commit", "commit": commit, "round_id": started_round_id}):
                    self.reset_my_dice()
            self.update_table_label()
            self.refresh_all()

        self.dice_stage.start(final, done)

    def local_reveal(self, force=False):
        """客人亮牌：允许按节流重发，避免公网偶发丢包或断线重连后永久卡在开骰中。"""
        if self.my_dice is None or self.my_salt is None:
            return
        if self.guest is None or not self.round.get("awaiting_reveal"):
            return
        now = time.monotonic()
        if not force and self._reveal_sent and now - self._last_reveal_at < 1.0:
            return
        self._reveal_sent = True
        self._last_reveal_at = now
        self.guest.send({"t": "reveal", "dice": self.my_dice, "salt": self.my_salt})

    def copy_to_clipboard(self, text):
        QApplication.clipboard().setText(text)

    # ---------- 房间管理 ----------

    def open_token_dialog(self):
        dlg = CenteredDialog(self, "cpolar 首次配置")
        dlg.setMinimumWidth(430)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        title = QLabel("首次建房需要 cpolar 免费 token")
        title.setObjectName("CardTitle")
        lay.addWidget(title)
        note = QLabel("到 cpolar.com 免费注册 → 控制台「验证」页复制 token → 粘贴到下面，只需填一次。舍友不用注册。")
        note.setObjectName("Small")
        note.setWordWrap(True)
        lay.addWidget(note)
        edit = QLineEdit(self.cfg.get("cpolar_token", ""))
        edit.setPlaceholderText("粘贴 cpolar token")
        lay.addWidget(edit)
        btn_row = QHBoxLayout()
        b_web = QPushButton("打开 cpolar 官网")
        b_web.setObjectName("Tiny")
        b_web.clicked.connect(lambda: self.open_url("https://dashboard.cpolar.com/auth"))
        btn_row.addWidget(b_web)
        btn_row.addStretch()
        b_cancel = QPushButton("取消")
        b_cancel.clicked.connect(dlg.reject)
        b_ok = QPushButton("保存")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(dlg.accept)
        btn_row.addWidget(b_cancel)
        btn_row.addWidget(b_ok)
        lay.addLayout(btn_row)
        if dlg.exec() != QDialog.Accepted:
            return False
        token = edit.text().strip()
        if not token:
            CenteredDialog.message(self, "token 不能为空", "请先到 cpolar 官网复制你的 token。")
            return False
        self.cfg["cpolar_token"] = token
        save_config(self.cfg)
        return True

    @staticmethod
    def open_url(url):
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtCore import QUrl
        QDesktopServices.openUrl(QUrl(url))

    def create_room(self):
        token = self.cfg.get("cpolar_token", "")
        if not token and not self.open_token_dialog():
            return
        token = self.cfg.get("cpolar_token", "")
        name, best_of = self._room_options()
        if not name:
            return
        self.close_room()
        self.invite_text = ""
        self.claimed = set()
        self.game = rules.new_game(best_of=best_of, host_slot=self.my_slot)
        self._order_seen = False
        self.round = rules.new_round(self.game)
        self.round_id += 1
        self.round_log = []
        self.call_log = []
        self.chat_log = []
        self._version_warn = False
        self.reset_my_dice()
        self.host = net.RoomHost(host_slot=self.my_slot, seats=self.game["order"])
        self.host.invite_ready.connect(self.on_invite_ready)
        self.host.status.connect(self.on_host_status)
        self.host.failed.connect(self.on_host_failed)
        self.host.tunnel_lost.connect(self.on_host_lost)
        self.host.peer_joined.connect(self.on_peer_joined)
        self.host.peer_left.connect(self.on_peer_left)
        self.host.peer_event.connect(self.handle_peer_event)
        if self.host.start(token, DATA_DIR):
            self.heartbeat_timer.start()
            self._apply_claim(self.my_slot, name)

    def on_invite_ready(self, text):
        self.invite_text = text
        self.send_sync()
        self.update_online_bar()

    def on_host_status(self, text):
        self.online_status.setText(text)

    def on_host_failed(self, text):
        self.online_status.setText("房间启动失败")
        CenteredDialog.message(self, "房间启动失败", text)
        self.close_room()

    def on_host_lost(self, text):
        self.invite_text = ""
        self.update_online_bar()
        CenteredDialog.message(self, "隧道已断开", text)

    def on_peer_joined(self, slot):
        self.heartbeat_timer.start()
        self.send_sync()
        self.update_online_bar()

    def on_peer_left(self, slot):
        self.claimed.discard(slot)
        if "confirmed" in self.round:
            self.round["confirmed"].discard(slot)
        self.round["commits"].pop(slot, None)
        if slot in self.game["active"] and self.round["awaiting_reveal"]:
            self.reveal_timer.stop()
            self.round["awaiting_reveal"] = False
            self.round["pending_reveals"] = {}
            self._reveal_warn = "玩家断开，本局未结算，等重新连接并摇骰后再开。"
        self.send_sync()
        self.update_online_bar()

    def close_room(self):
        self.reveal_timer.stop()
        self.heartbeat_timer.stop()
        if self.host is not None:
            self.host.stop()
            self.host = None
        self.invite_text = ""
        self.update_online_bar()

    def copy_invite(self):
        if not self.invite_text:
            return
        msg = "【下午茶小程序】点开程序 → 加入房间，输入昵称，粘贴这条：\n" + self.invite_text
        self.copy_to_clipboard(msg)
        if self.host is not None and self.host.public_addr:
            self.online_status.setText("已复制最新邀请：" + self.host.public_addr)
        self.btn_copy_invite.setText("已复制")
        QTimer.singleShot(1200, lambda: self.btn_copy_invite.setText("复制邀请"))

    def join_room(self):
        dlg = CenteredDialog(self, "加入房间")
        dlg.setMinimumWidth(400)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        lab = QLabel("粘贴群里那条 TEA: 开头的邀请消息")
        lab.setObjectName("CardTitle")
        lay.addWidget(lab)
        edit = QLineEdit()
        edit.setPlaceholderText("TEA:...")
        lay.addWidget(edit)
        nickname = self._name_input(lay)
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        b_cancel = QPushButton("取消")
        b_cancel.clicked.connect(dlg.reject)
        b_ok = QPushButton("加入")
        b_ok.setEnabled(bool(nickname.text().strip()))
        nickname.textChanged.connect(lambda s: b_ok.setEnabled(bool(s.strip())))
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(dlg.accept)
        btn_row.addWidget(b_cancel)
        btn_row.addWidget(b_ok)
        lay.addLayout(btn_row)
        if dlg.exec() != QDialog.Accepted:
            return
        text = edit.text().strip()
        if not text:
            return
        try:
            net.parse_invite(text)
        except ValueError as e:
            CenteredDialog.message(self, "邀请码不对", str(e))
            return
        self.leave_room()
        self._pending_name = nickname.text().strip()
        self._version_warn = False
        self.claimed = set()
        self._last_round_id = -1
        self._order_seen = False
        self.guest = net.RoomGuest()
        self.guest.connected_to_host.connect(self.on_guest_connected)
        self.guest.slot_assigned.connect(self.on_slot_assigned)
        self.guest.message_from_host.connect(self.apply_sync)
        self.guest.notice.connect(self.on_host_notice)
        self.guest.failed.connect(self.on_guest_failed)
        self.guest.lost.connect(self.on_guest_lost)
        self.online_status.setText("正在连接房主…")
        self.guest.join(text, self.my_slot)

    def on_guest_connected(self):
        self.update_online_bar()

    def on_slot_assigned(self, slot):
        if slot not in (0, 1, 2):
            return
        self.my_slot = slot
        self.cfg["my_slot"] = slot
        save_config(self.cfg)
        self._reveal_sent = False
        self.update_online_bar()
        self.guest.send({"t": "claim", "name": self._pending_name})

    def on_guest_failed(self, text):
        CenteredDialog.message(self, "加入失败", text)
        self.leave_room()

    def on_guest_lost(self):
        self.online_status.setText("与房主断开连接，可重新加入")
        self.leave_room()

    def leave_room(self):
        if self.guest is not None:
            guest = self.guest
            self.guest = None
            self.reset_my_dice()
            guest.close()
        self.update_online_bar()

    # ---------- 昵称只绑定到发送者自己的座位 ----------

    def _name_input(self, layout):
        layout.addWidget(QLabel("我的昵称（1～10 个字符）"))
        edit = QLineEdit()
        edit.setMaxLength(10)
        edit.setPlaceholderText("输入你在房间里显示的名字")
        edit.setText(self.cfg.get("my_name", ""))
        edit.selectAll()
        layout.addWidget(edit)
        return edit

    def _room_options(self):
        dlg = CenteredDialog(self, "创建房间")
        dlg.setFixedWidth(400)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(12)
        title = QLabel("创建房间")
        title.setObjectName("Title")
        lay.addWidget(title)
        edit = self._name_input(lay)
        lay.addWidget(QLabel("房间人数"))
        size = BidCombo()
        size.setObjectName("Bid")
        size.addItem("3 人局 · 淘汰赛", 3)
        size.addItem("2 人局 · 双人对战", 2)
        lay.addWidget(size)
        label = QLabel("双人赛制")
        lay.addWidget(label)
        series = BidCombo()
        series.setObjectName("Bid")
        for count in (5, 3):
            series.addItem(rules.series_label(count), count)
        lay.addWidget(series)
        hint = QLabel()
        hint.setObjectName("Small")
        hint.setWordWrap(True)
        lay.addWidget(hint)

        def update_options():
            two = size.currentData() == 2
            series.setVisible(two)
            label.setVisible(two)
            hint.setText("先赢 %d 局获胜。每局结束后，输家先喊。" % (series.currentData() // 2 + 1)
                         if two else "输一局加 1 分，满 5 分淘汰，剩下两人继承比分单挑。")
            dlg.adjustSize()

        size.currentIndexChanged.connect(update_options)
        series.currentIndexChanged.connect(update_options)
        ok = QPushButton("创建房间")
        ok.setObjectName("Primary")
        ok.setEnabled(bool(edit.text().strip()))
        edit.textChanged.connect(lambda s: ok.setEnabled(bool(s.strip())))
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok)
        update_options()
        if dlg.exec() != QDialog.Accepted:
            return "", 0
        return edit.text().strip(), series.currentData() if size.currentData() == 2 else 0

    def _ask_name(self, title):
        dlg = CenteredDialog(self, title)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 20)
        lay.setSpacing(14)
        edit = self._name_input(lay)
        ok = QPushButton("保存昵称")
        ok.setObjectName("Primary")
        ok.setEnabled(bool(edit.text().strip()))
        edit.textChanged.connect(lambda s: ok.setEnabled(bool(s.strip())))
        ok.clicked.connect(dlg.accept)
        lay.addWidget(ok)
        return edit.text().strip() if dlg.exec() == QDialog.Accepted else ""

    def _apply_claim(self, slot, name):
        name = name.strip() if isinstance(name, str) else ""
        if not name or len(name) > 10 or not name.isprintable() or "<" in name or ">" in name:
            reason = "昵称需为 1～10 个可显示字符，不能包含尖括号"
        elif any(s != slot and self.names[s] == name for s in self.claimed):
            reason = "昵称已被使用，请换一个名字"
        else:
            reason = ""
        if reason:
            if slot == self.my_slot:
                CenteredDialog.message(self, "无法保存昵称", reason)
            else:
                self._reject_peer(slot, reason)
            return False

        self.names[slot] = name
        self.claimed.add(slot)
        self.cfg["names"] = list(self.names)
        if slot == self.my_slot:
            self.cfg["my_name"] = name
        save_config(self.cfg)
        self.send_sync()
        self.refresh_all()
        return True

    def _roll_order(self, slot):
        if set(self.game["order"]) <= self.claimed and rules.roll_order(self.game, slot):
            self.round["turn_slot"] = self.game["turn_slot"]
            self.send_sync()
            self.refresh_all()
        else:
            self.send_sync()

    def _show_order(self):
        rolls = self.game["order_rolls"]
        if not rolls or not self.game["order_set"] or self.game["round_no"] or self._order_seen:
            return
        self._order_seen = True
        seq = " → ".join("%s（%d点）" % (self.names[s], rolls[s]) for s in self.game["order"])
        box = QMessageBox(self)
        box.setWindowTitle("确认出牌顺序")
        box.setTextFormat(Qt.PlainText)
        box.setText(seq + "\n大点先喊，同点随机排序。请重新摇骰开始第一局。")
        box.addButton("确认", QMessageBox.AcceptRole)
        box.setAttribute(Qt.WA_DeleteOnClose)
        box.open()

    def open_scores_dialog(self):
        """房主手动修正每个人的比分（中途有人退出/异常时校准）。"""
        if self.host is None:
            CenteredDialog.message(self, "只有房主能改比分", "请让房主在房间里点「设置比分」。")
            return
        if self.round.get("awaiting_reveal"):
            CenteredDialog.message(self, "正在开骰", "等本局开完再修正比分。")
            return
        if not self.game["order_set"] or self.game["phase"] == "done":
            CenteredDialog.message(self, "无法改分", "请在确认顺序后、本把结束前设置比分。")
            return
        before = (self.round_id, self.game["round_no"])
        dlg = CenteredDialog(self, "房主设置比分")
        dlg.setMinimumWidth(360)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(10)
        title = QLabel("手动校准比分")
        title.setObjectName("CardTitle")
        lay.addWidget(title)
        best_of = self.game.get("best_of")
        limit = best_of // 2 + 1 if best_of else rules.LOSE_LIMIT
        note = QLabel("填写双方已赢的局数，先赢 %d 局获胜。" % limit if best_of else
                      "每输一小局 +1 分，先到 %d 分淘汰。修改后会同步给所有人；已淘汰者不再参与。" % limit)
        note.setObjectName("Small")
        note.setWordWrap(True)
        lay.addWidget(note)
        spins = {}
        for s in sorted(self.game["order"]):
            row = QHBoxLayout()
            tag = "（已淘汰）" if s not in self.game["active"] else ""
            lb = QLabel("%s%s" % (self.names[s], tag))
            lb.setFixedWidth(130)
            sp = QSpinBox()
            sp.setRange(0, max(limit, self.game["scores"][s]))
            sp.setValue(int(self.game["scores"].get(s, 0)))
            if s not in self.game["active"]:
                sp.setEnabled(False)
            row.addWidget(lb)
            row.addWidget(sp, 1)
            lay.addLayout(row)
            spins[s] = sp
        btn_row = QHBoxLayout()
        btn_row.addStretch()
        b_cancel = QPushButton("取消")
        b_cancel.clicked.connect(dlg.reject)
        b_ok = QPushButton("保存比分")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(dlg.accept)
        btn_row.addWidget(b_cancel)
        btn_row.addWidget(b_ok)
        lay.addLayout(btn_row)
        if dlg.exec() != QDialog.Accepted:
            return
        if (self.host is None or self.round["awaiting_reveal"] or self.round["verify"] is not None
                or before != (self.round_id, self.game["round_no"])):
            CenteredDialog.message(self, "对局已变化", "请按最新比分重新设置。")
            return
        self._apply_scores({s: sp.value() for s, sp in spins.items()})

    def _apply_scores(self, scores):
        phase = self.game["phase"]
        ok, err = rules.set_scores(self.game, scores)
        if not ok:
            CenteredDialog.message(self, "比分无法保存", err)
            return
        self.call_log.append("房主修正比分：" + " / ".join(
            "%s %d" % (self.names[s], self.game["scores"][s]) for s in self.game["order"]
        ))
        if phase != self.game["phase"]:
            # 淘汰改变了参与人数，旧叫法和骰子不能用于单挑。
            self.round = rules.new_round(self.game)
            self.round["turn_slot"] = self.game["turn_slot"]
            self.round["manual_out"] = True
            self.round_id += 1
            self.reset_my_dice()
            if self.game["phase"] == "done":
                self._record_game_over()
        self.send_sync()
        self.refresh_all()

    # ---------- 房主权威同步 ----------

    def sync_payload(self):
        r = self.round
        g = dict(self.game)
        g["scores"] = {str(k): val for k, val in self.game["scores"].items()}
        return {
            "t": "sync",
            "app_ver": APP_VER,
            "records": self.records,
            "names": self.names,
            "claimed": sorted(self.claimed),
            "game": g,
            "round_id": self.round_id,
            "warn": self._reveal_warn,
            "round_state": {
                "commits": r["commits"],
                "confirmed": sorted(r.get("confirmed", ())),
                "manual_out": r.get("manual_out", False),
                "current_call": r["current_call"],
                "caller_slot": r["caller_slot"],
                "turn_slot": r["turn_slot"],
                "verify": r["verify"],
                "awaiting_reveal": r["awaiting_reveal"],
                "revealed_slots": sorted(r["pending_reveals"]),
                "opener_slot": r.get("opener_slot"),
                "call_history": r.get("call_history", []),
            },
            "call_log": self.call_log,
            "round_log": self.round_log,
            "chat_log": self.chat_log,
        }

    def send_sync(self):
        if self.host is None:
            return
        self.host.broadcast(self.sync_payload())

    def _heartbeat(self):
        """房主定期广播权威状态，修复公网丢包造成的单窗口状态落后。"""
        if self.host is not None and self.host.peer_count() > 0:
            self.send_sync()

    def _request_sync(self):
        """客人发现状态不对或操作被拒时，主动向房主请求权威状态。"""
        if self.guest is not None:
            self.guest.send({"t": "sync_req"})

    def on_host_notice(self, text):
        if not text:
            return
        if text.startswith("昵称"):
            if self.guest and self.my_slot not in self.claimed:
                QTimer.singleShot(0, lambda: self.guest and self._retry_nickname(text))
            else:
                CenteredDialog.message(self, "无法修改昵称", text)
            return
        self._sync_notice = text
        self.refresh_all()
        QTimer.singleShot(4000, self._clear_sync_notice)

    def _retry_nickname(self, reason):
        CenteredDialog.message(self, "请重新输入昵称", reason)
        if self.guest and self.my_slot not in self.claimed:
            self.open_rename()

    def _clear_sync_notice(self):
        if self._sync_notice:
            self._sync_notice = ""
            self.update_call_card()

    def _reject_peer(self, slot, reason):
        """房主拒绝客人操作时：回推权威同步并给该客人明确提示，避免静默卡住。"""
        self.send_sync()
        if self.host is not None:
            self.host.send_to(slot, {"t": "notice", "text": reason})

    def apply_sync(self, obj):
        self.suppress_sync = True
        was_awaiting = bool(self.round.get("awaiting_reveal"))
        had_commit = self.my_slot in self.round["commits"]
        try:
            ver = obj.get("app_ver")
            if self.guest and str(ver) != APP_VER:
                self.leave_room()
                CenteredDialog.message(self, "版本不一致", "请房主和所有玩家使用同一版程序。")
                return
            rec = obj.get("records")
            if isinstance(rec, dict) and isinstance(rec.get("outcomes"), dict) and rec != self.records:
                self.records = rec
                save_records(self.records)
            names = obj.get("names")
            if (isinstance(names, list) and len(names) == 3
                    and all(isinstance(n, str) and n.strip() for n in names)
                    and [n.strip() for n in names] != self.names):
                self.names = [n.strip() for n in names]
                self.cfg["names"] = self.names
                save_config(self.cfg)
            cl = obj.get("claimed")
            if isinstance(cl, list):
                self.claimed = {int(x) for x in cl if str(x).isdigit()}
                if self.my_slot in self.claimed and self.cfg.get("my_name") != self.names[self.my_slot]:
                    self.cfg["my_name"] = self.names[self.my_slot]
                    save_config(self.cfg)
            game = obj.get("game")
            if isinstance(game, dict) and isinstance(game.get("scores"), dict) and isinstance(game.get("active"), list):
                # JSON 会把字典键转成字符串，统一归一成 int，否则客户端分数永远读不到
                game = dict(game)
                game["scores"] = {int(k): val for k, val in game["scores"].items() if str(k).isdigit()}
                game["order_rolls"] = {int(k): v for k, v in game.get("order_rolls", {}).items()}
                if not game.get("order_set"):
                    self._order_seen = False
                for key in ("order", "active"):
                    if isinstance(game.get(key), list):
                        game[key] = [int(x) for x in game[key] if str(x).isdigit()]
                self.game = game
            if "warn" in obj:
                self._reveal_warn = str(obj.get("warn") or "")
            rid = obj.get("round_id")
            r = obj.get("round_state")
            if isinstance(rid, int) and rid != self._last_round_id:
                self._last_round_id = rid
                self.round_id = rid
                self._reveal_sent = False
                if isinstance(r, dict) and not r.get("commits"):
                    self.reset_my_dice()
                if isinstance(r, dict):
                    self.round = dict(r)
            elif isinstance(r, dict):
                self.round.update(r)
            # 重开一次开骰（超时后重试）：立刻重发亮牌，不再受上一轮节流限制
            if not was_awaiting and self.round.get("awaiting_reveal"):
                self._reveal_sent = False
                self._last_reveal_at = 0.0
            cm = self.round.get("commits")
            if isinstance(cm, dict):
                self.round["commits"] = {int(k): v for k, v in cm.items() if str(k).isdigit()}
            self.round.setdefault("pending_reveals", {})
            self.round.setdefault("call_history", [])
            # 开骰结算后房主清空了承诺：客人也复位骰子，准备为下一局摇一次
            if had_commit and self.my_slot not in self.round["commits"]:
                self.reset_my_dice()
            chat = obj.get("chat_log")
            if isinstance(chat, list):
                self.chat_log = chat
            calls = obj.get("call_log")
            if isinstance(calls, list):
                self.call_log = calls
            rl = obj.get("round_log")
            if isinstance(rl, list):
                self.round_log = rl
            self.refresh_all()
            self.local_reveal()
        finally:
            self.suppress_sync = False

    def emit_event(self, obj):
        if self.suppress_sync or not self.is_online():
            return
        if self.host is not None:
            self.send_sync()
        elif self.guest is not None:
            self.guest.send(obj)

    def _can_act(self, slot):
        return self._ready_to_act(slot) and self.cur_turn() == slot

    def _open_modes(self, slot):
        if not self._ready_to_act(slot):
            return ()
        return rules.open_modes(self.game, self.round.get("call_history", []), slot)

    def _ready_to_act(self, slot):
        return (bool(self.game.get("order_set"))
                and self.is_online() and set(self.game["active"]) <= self.claimed
                and self._all_committed()
                and self.cur_turn() is not None
                and slot in self.game["active"]
                and self.round["verify"] is None
                and not self.round["awaiting_reveal"])

    def _all_committed(self):
        return all(self.round["commits"].get(s) for s in self.game["active"])

    def handle_peer_event(self, obj, slot):
        if not isinstance(obj, dict):
            return
        t = obj.get("t")
        active = self.game["active"]
        if t == "version":
            self._version_warn = True
            self.refresh_all()
            CenteredDialog.message(self, "发现旧版程序",
                                   "位置%d 还在使用旧版 exe，请让所有人都换成最新版，否则开骰会校验失败或超时。" % (slot + 1))
            return
        if "app_ver" in obj and str(obj["app_ver"]) != APP_VER:
            self._version_warn = True
        if t == "order_roll":
            if obj.get("round_id") == self.round_id:
                self._roll_order(slot)
            else:
                self.send_sync()
        elif t == "commit":
            commit = obj.get("commit")
            old_commit = self.round["commits"].get(slot)
            if (self.game["order_set"] and slot in active and slot in self.claimed and not self.round["awaiting_reveal"]
                    and self.round["verify"] is None and obj.get("round_id") == self.round_id
                    and self.game["phase"] != "done"
                    and isinstance(commit, str) and len(commit) == 64
                    and all(ch in "0123456789abcdef" for ch in commit)
                    and not old_commit):
                self.round["commits"][slot] = commit
                self.send_sync()
                self.refresh_all()
            elif isinstance(commit, str) and commit != old_commit:
                # 开骰中或已提交后收到的迟到/重复摇骰：绝不覆盖权威承诺，回推同步让对方对齐
                self.send_sync()
                if self.round["awaiting_reveal"]:
                    self.host.send_to(slot, {"t": "notice", "text": "本局正在开骰，请勿再摇骰"})
        elif t == "call":
            c, f = obj.get("count"), obj.get("face")
            if (self._can_act(slot) and isinstance(c, int) and isinstance(f, int)
                    and rules.is_legal_call(self.round["current_call"], c, f, active)):
                self._apply_call(slot, (c, f))
                self.send_sync()
                self.refresh_all()
            else:
                who = self.names[self.cur_turn()] if self.cur_turn() is not None else "—"
                self._reject_peer(slot, "轮次或叫法已变化：现在轮到 %s，请按最新状态喊" % who)
        elif t == "open":
            mode = obj.get("mode")
            if (mode in self._open_modes(slot) and obj.get("round_id") == self.round_id
                    and obj.get("step") == len(self.round["call_history"])):
                self._begin_reveal(slot, mode)
                self.send_sync()
                self.refresh_all()
            else:
                self._reject_peer(slot, "现在还不能开骰，请按最新轮次操作")
        elif t == "sync_req":
            self.send_sync()
        elif t == "reveal":
            self._accept_reveal(slot, obj.get("dice"), obj.get("salt"))
        elif t == "next_round":
            self._confirm_next(slot, obj.get("round_id"))
        elif t == "new_game":
            if self.game["phase"] == "done":
                self._reject_peer(slot, "请房主开始新的一把")
        elif t == "chat":
            msg = obj.get("msg")
            if isinstance(msg, dict) and isinstance(msg.get("text"), str) and msg["text"].strip():
                self.chat_log.append({
                    "slot": slot,
                    "time": str(msg.get("time", ""))[:5],
                    "text": msg["text"].strip()[:200],
                })
                self.send_sync()
                self.refresh_all()
        elif t == "claim":
            name = obj.get("name")
            if isinstance(name, str):
                self._apply_claim(slot, name)
        elif t == "manual_streaks":
            m = obj.get("manual")
            if isinstance(m, dict):
                self.records["manual_streaks"] = m
            mw = obj.get("manual_win")
            if isinstance(mw, dict):
                self.records["manual_win_streaks"] = mw
            save_records(self.records)
            self.send_sync()
            self.refresh_all()

    def _apply_call(self, slot, call):
        rules.apply_call(self.game, call, slot)
        self.round["current_call"] = self.game["current_call"]
        self.round["caller_slot"] = slot
        self.round["turn_slot"] = self.game["turn_slot"]
        self.round.setdefault("call_history", []).append({
            "slot": slot,
            "count": call[0],
            "face": call[1],
            "no_wild": bool(self.game["current_call"].get("no_wild")),
        })
        self.call_log.append("%s 喊 %s" % (self.names[slot], rules.call_text({"count": call[0], "face": call[1]})))

    def _begin_reveal(self, opener_slot, mode="normal"):
        self.round["open_mode"] = mode
        # 房主自洽：若本地骰子与承诺不一致，先修正自己的承诺，避免房主自己一直亮不了牌
        if (self.host is not None and self.my_dice is not None and self.my_salt is not None
                and not rules.verify_commit(self.round["commits"].get(self.my_slot),
                                            self.my_slot, self.my_dice, self.my_salt)):
            self.round["commits"][self.my_slot] = rules.make_commit(
                self.my_slot, self.my_dice, self.my_salt)
        self.round["awaiting_reveal"] = True
        self.round["opener_slot"] = opener_slot
        self.round["pending_reveals"] = {}
        self._reveal_warn = ""
        self._reveal_started_at = time.monotonic()
        self._reveal_nudge_at = self._reveal_started_at
        if self.host is not None:
            self.reveal_timer.start()
        self._accept_reveal(self.my_slot, self.my_dice, self.my_salt)

    def _poll_reveal(self):
        """房主开骰看护：定期催客人重发亮牌，超时自动重置，绝不静默卡住。"""
        r = self.round
        if not r.get("awaiting_reveal"):
            self.reveal_timer.stop()
            return
        now = time.monotonic()
        if now - self._reveal_started_at >= 25:
            self._reveal_timeout()
            return
        self.update_call_card()
        if now - self._reveal_nudge_at >= 1.2:
            self._reveal_nudge_at = now
            self.send_sync()

    def _reveal_timeout(self):
        self.reveal_timer.stop()
        r = self.round
        missing = [self.names[s] for s in self.game["active"]
                   if s not in r.get("pending_reveals", {})]
        r["awaiting_reveal"] = False
        r["pending_reveals"] = {}
        r["verify"] = None
        self._reveal_warn = "开骰超时（%s 未亮牌），本局未结算，可直接再次点「开」重试；若反复超时请确认所有玩家都用最新版 exe" % (
            "、".join(missing) if missing else "有人")
        self.send_sync()
        self.refresh_all()

    def _accept_reveal(self, slot, dice, salt):
        r = self.round
        if not r["awaiting_reveal"] or slot not in self.game["active"] or slot in r["pending_reveals"]:
            return
        commit = r["commits"].get(slot)
        if not rules.verify_commit(commit, slot, dice, salt):
            self._reveal_warn = "%s 的点数与摇骰承诺不符，请确认所有玩家都用最新版 exe 后重新点「开」" % self.names[slot]
            if self.host is not None:
                self.send_sync()
            self.refresh_all()
            return
        r["pending_reveals"][slot] = list(dice)
        if len(r["pending_reveals"]) < len(self.game["active"]):
            self.update_call_card()
            return
        self.reveal_timer.stop()
        all_dice = {str(s): r["pending_reveals"][s] for s in self.game["active"]}
        call = dict(r["current_call"])
        call["caller_slot"] = r["caller_slot"]
        phase_before = self.game["phase"]
        mode = r.get("open_mode", "normal")
        previous = None
        if mode == "double":
            previous = dict(r["call_history"][-2])
            previous["caller_slot"] = previous.pop("slot")
        v, event = rules.settle_round(self.game, call, all_dice, r["opener_slot"], previous)
        if previous:
            v["detail"] = "\n".join(
                "%s 喊 %s · %s · %s，%s +1 分" % (
                    self.names[c["caller_slot"]], rules.call_text(c["call"]), c["detail"],
                    c["summary"], self.names[c["loser_slot"]]) for c in v["checks"])
        elif mode == "jump":
            v["summary"] = "跳开 · " + v["summary"]
        v["event"] = event
        entry = {
            "no": self.game["round_no"],
            "phase": {"three": "三人局", "series": "双人局", "duel": "单挑"}[phase_before],
            "winner_slot": v.get("winner_slot"),
            "calls": list(r.get("call_history", [])),
            "final_call": dict(call),
            "opener_slot": r["opener_slot"],
            "dice": v["dice"],
            "checks": v.get("checks"),
            "detail": v["detail"],
            "summary": v["summary"],
            "straights": v.get("straights", []),
            "straight_duel": v.get("straight_duel", False),
            "baozis": v.get("baozis", []),
            "baozi_faces": v.get("baozi_faces", {}),
            "loser_slot": v["loser_slot"],
            "scores_before": v["scores_before"],
            "scores_after": v["scores_after"],
            "event": event,
            "next_first": v.get("next_first"),
        }
        self.round_log.append(entry)
        self.round["verify"] = v
        self.round["current_call"] = self.game["current_call"]
        self.round["turn_slot"] = self.game["turn_slot"]
        self.call_log.append("%s 开 → %s · %s" % (
            self.names[r["opener_slot"]], v["summary"], score_change(v, self.names)
        ))
        if v.get("straight_duel"):
            self.call_log.append("顺开顺死！开骰方 %s 与叫骰方 %s 都是顺子，%s 输" % (
                self.names[v["opener_slot"]], self.names[v["caller_slot"]], self.names[v["loser_slot"]]
            ))
        elif v.get("straights"):
            self.call_log.append("顺子：%s（所有牌计 0）" % "、".join(
                self.names[s] for s in v["straights"]))
        if v.get("baozis"):
            self.call_log.append("豹子：%s（按 6 个计）" % "、".join(
                "%s 豹子%s" % (self.names[s], v["baozi_faces"].get(str(s), "?"))
                for s in v["baozis"]))
        if event == "eliminated":
            self.call_log.append("%s 到 %d 分，先输淘汰！剩下两人继承比分单挑" % (
                self.names[v["loser_slot"]], rules.LOSE_LIMIT
            ))
        elif event == "game_over":
            self._record_game_over()
        r["awaiting_reveal"] = False
        r["pending_reveals"] = {}
        self._reveal_warn = ""
        # 亮牌后暂停，所有仍在场的人确认后才允许新一局摇骰。
        r["confirmed"] = set()
        r["commits"] = {}
        self.reset_my_dice()
        self.send_sync()
        self.refresh_all()

    def _record_game_over(self):
        o = self.game["outcome"]
        self.records["outcomes"][date.today().isoformat()] = {
            **o,
            "order": list(self.game["order"]),
            "names": list(self.names),
            "scores": {str(k): val for k, val in self.game["scores"].items()},
            "rounds": self.game["round_no"],
            "round_log": list(self.round_log),
        }
        save_records(self.records)
        self.call_log.append("本把结束：%s" % outcome_text(o, self.names))

    def reset_my_dice(self):
        self.my_dice = None
        self.my_salt = None
        self._reveal_sent = False
        self._last_reveal_at = 0.0
        self._reveal_warn = ""
        self.dice_stage.cancel()
        self.dice_stage.has_rolled = False
        self.dice_stage.dice_values = [1, 1, 1, 1, 1]
        self.dice_stage.update()
        self.straight_label.setVisible(False)

    def _confirm_next(self, slot, round_id):
        active = set(self.game["active"])
        if (self.host is None or self.game["phase"] == "done" or round_id != self.round_id
                or self.round["verify"] is None or slot not in active or slot not in self.claimed):
            return
        confirmed = self.round.setdefault("confirmed", set())
        confirmed.add(slot)
        if active <= confirmed and active <= self.claimed:
            self.round = rules.new_round(self.game)
            self.round_id += 1
            self.reset_my_dice()
        self.send_sync()
        self.refresh_all()

    def _apply_new_game(self, order=None):
        self._order_seen = False
        self.game = rules.new_game(order, self.game.get("best_of", 0), self.my_slot)
        self.round = rules.new_round(self.game)
        self.round["call_history"] = []
        self.round_id += 1
        self.call_log = []
        self.round_log = []
        self.reset_my_dice()

    # ---------- 玩家操作 ----------

    def send_call(self, count=None, face=None):
        if not self._can_act(self.my_slot):
            self._request_sync()
            self.on_host_notice("当前还没轮到你，已同步最新轮次，请稍等")
            return
        if count is None or face is None:
            data = self.call_combo.currentData()
            if not data:
                return
            count, face = data
        if not rules.is_legal_call(self.round["current_call"], count, face, self.game["active"]):
            self._request_sync()
            CenteredDialog.message(self, "叫法不合法", "轮次或上家叫法已变化，已同步最新状态，请重新选。")
            return
        self._sync_notice = ""
        if self.host is not None:
            self._apply_call(self.my_slot, (count, face))
            self.send_sync()
            self.refresh_all()
        elif self.guest is not None:
            self.guest.send({"t": "call", "count": count, "face": face})

    def open_dice(self, mode="normal"):
        if mode not in self._open_modes(self.my_slot):
            self._request_sync()
            return
        history = list(self.round["call_history"])
        rid, step = self.round_id, len(history)
        if mode == "double":
            box = QMessageBox(self)
            box.setWindowTitle("确认双开")
            box.setTextFormat(Qt.PlainText)
            box.setText("\n".join("%s 喊 %s" % (self.names[c["slot"]], rules.call_text(c))
                                  for c in history[-2:]) + "\n两手分别计分，你最多会加 2 分。")
            confirm = box.addButton("确认双开", QMessageBox.AcceptRole)
            cancel = box.addButton("取消", QMessageBox.RejectRole)
            box.setDefaultButton(cancel)
            box.exec()
            if box.clickedButton() != confirm:
                return
            if (self.round_id != rid or mode not in self._open_modes(self.my_slot)
                    or self.round["call_history"] != history):
                self.on_host_notice("叫法已变化，请重新选择")
                return
        if self.host is not None:
            self._begin_reveal(self.my_slot, mode)
            self.send_sync()
            self.refresh_all()
        elif self.guest is not None:
            self.guest.send({"t": "open", "mode": mode, "round_id": rid, "step": step})

    def next_round(self):
        if (self.round["verify"] is None or self.game["phase"] == "done"
                or self.my_slot not in self.game["active"] or self.my_slot not in self.claimed):
            return
        if self.host:
            self._confirm_next(self.my_slot, self.round_id)
        elif self.guest:
            self.guest.send({"t": "next_round", "round_id": self.round_id})

    def _update_result(self, reopen=False):
        """用非阻塞对话框展示结算。心跳只刷新等待名单，不会反复弹窗。"""
        v = self.round.get("verify")
        done = self.game["phase"] == "done"
        active = self.game["active"]
        watching = self.my_slot not in active
        eliminated = watching and v and v.get("event") == "eliminated"
        show = self.is_online() and self.my_slot in self.claimed and (
            done or (v and (not watching or eliminated)) or
            (watching and self.game["phase"] == "duel" and not v and self.round.get("manual_out")))
        key = (self.round_id, self.game["phase"], self.game["round_no"]) if show else None
        opening = key != self._result_key or reopen
        if opening:
            if self._result_dialog:
                self._result_dialog.close()
                self._result_dialog.deleteLater()
                self._result_dialog = None
            self._result_key = key
            if key is None:
                return
            title = "本把结束" if done else ("你已出局" if watching else "第 %d 局结算" % self.game["round_no"])
            dlg = CenteredDialog(self, title)
            self._result_dialog = dlg
            dlg.setFixedWidth(486)
            lay = QVBoxLayout(dlg)
            lay.setContentsMargins(22, 20, 22, 20)
            lay.setSpacing(12)
            def label(text, style="Small"):
                line = QLabel(text)
                line.setTextFormat(Qt.PlainText)
                line.setWordWrap(True)
                line.setObjectName(style)
                lay.addWidget(line)
                return line

            label(title, "Title")
            if done:
                label(outcome_text(self.game["outcome"], self.names), "TurnBannerResult")
            elif watching:
                label("你已达到 %d 分，接下来可以观战，无需确认下一局。" % rules.LOSE_LIMIT,
                      "TurnBannerResult")
            elif v.get("event") == "eliminated":
                label("%s 已出局，进入单挑 · %s 先喊" %
                      (self.names[v["loser_slot"]], self.names[v["next_first"]]), "TurnBannerResult")
            else:
                label("%s · 下局由 %s 先喊" % (score_change(v, self.names), self.names[v["next_first"]]), "TurnBannerResult")
            if v:
                if v.get("checks"):
                    label("%s 双开 · %s" % (self.names[v["opener_slot"]], score_change(v, self.names)), "Outcome")
                else:
                    label("%s 喊 %s，%s 开骰 · %s" % (
                        self.names[v["caller_slot"]], rules.call_text(self.round["current_call"]),
                        self.names[v["opener_slot"]], v["summary"]), "Outcome")
                label(v["detail"])
                for slot in self.game["order"]:
                    dice = v["dice"].get(str(slot))
                    if not dice:
                        continue
                    line = QHBoxLayout()
                    name = QLabel(self.names[slot] + ("（我）" if slot == self.my_slot else ""))
                    name.setTextFormat(Qt.PlainText)
                    name.setWordWrap(True)
                    name.setObjectName("ScoreName")
                    line.addWidget(name, 1)
                    strip = DiceStrip()
                    strip.setFixedWidth(212)
                    strip.set_values(dice)
                    line.addWidget(strip)
                    unit = "胜" if self.game.get("best_of") else "分"
                    score = QLabel("%d → %d %s" % (v["scores_before"][str(slot)], v["scores_after"][str(slot)], unit))
                    scored = v["scores_before"][str(slot)] != v["scores_after"][str(slot)]
                    score.setObjectName("ScoreVal" if scored else "Small")
                    score.setMinimumWidth(76)
                    line.addWidget(score)
                    lay.addLayout(line)
            dlg.progress = label("")
            dlg.action = QPushButton()
            dlg.action.setObjectName("Primary")
            dlg.action.setCursor(Qt.PointingHandCursor)
            lay.addWidget(dlg.action)
            if done or watching:
                dlg.progress.hide()
                dlg.action.setText("知道了" if done else "继续观战")
                dlg.action.clicked.connect(dlg.accept)
            else:
                dlg.action.clicked.connect(self.next_round)
        dlg = self._result_dialog
        if not dlg:
            return
        if not done and not watching:
            confirmed = set(self.round.get("confirmed", ()))
            waiting = [self.names[s] + ("（离线）" if s not in self.claimed else "")
                       for s in active if s not in confirmed]
            dlg.progress.setText("已确认 %d/%d  ·  等待 %s" %
                                 (len(confirmed), len(active), "、".join(waiting)))
            dlg.action.setEnabled(self.my_slot not in confirmed)
            dlg.action.setText("已确认，等待其他玩家" if self.my_slot in confirmed else "下一局")
        if opening:
            dlg.open()

    def new_game(self):
        if self.game["phase"] != "done":
            return
        if self.host is not None:
            self._apply_new_game()
            self.send_sync()
            self.refresh_all()
        elif self.guest is not None:
            self.guest.send({"t": "new_game"})

    def send_chat(self):
        txt = self.chat_input.text().strip()[:200]
        if not txt:
            return
        self.chat_input.clear()
        if not self.is_online():
            CenteredDialog.message(self, "尚未连接", "请先创建房间并等舍友加入，或先加入房主的房间。")
            return
        msg = {"slot": self.my_slot, "time": datetime.now().strftime("%H:%M"), "text": txt}
        if self.host is not None:
            self.chat_log.append(msg)
            self.render_chat()
            self.send_sync()
        elif self.guest is not None:
            self.guest.send({"t": "chat", "msg": msg})

    # ---------- 界面渲染 ----------

    def update_online_bar(self):
        is_host = self.host is not None
        is_guest = self.guest is not None and self.guest.link is not None
        online = is_host or is_guest
        if not online and self.table_pages.currentIndex() == 1:
            self.nav[0].click()
        self.table_pages.setCurrentIndex(int(online))
        self.nav[1].setVisible(online)
        self.btn_leave.setVisible(is_guest)
        self.btn_create.setVisible(not is_host and not is_guest)
        self.btn_join.setVisible(not is_host and not is_guest)
        self.btn_scores.setVisible(is_host)
        self.btn_scores.setEnabled(is_host and self.game["order_set"] and self.game["phase"] != "done"
                                   and self.round["verify"] is None)
        if is_host or is_guest:
            self.claim_label.setText("身份：" + " ｜ ".join(
                ("%s ✓" % self.names[s]) if s in self.claimed else ("位置%d 待加入" % (s + 1))
                for s in sorted(self.game["order"])))
        else:
            self.claim_label.setText("")
        self.btn_copy_invite.setVisible(is_host and bool(self.invite_text))
        self.btn_close_room.setVisible(is_host)
        self.claim_label.setVisible(online)
        self.table_label.setVisible(online)
        if is_host:
            addr = self.host.public_addr or "隧道启动中"
            self.online_status.setText("房主 · %s · 码%s · 已连 %d/%d 人" % (
                addr, self.host.code[-4:], self.host.peer_count(), len(self.game["order"]) - 1))
        elif is_guest:
            self.online_status.setText("已连接房主 · 我是 %s" % self.names[self.my_slot])
        else:
            self.online_status.setText("谁建谁当主机，舍友粘贴邀请加入")
        self.update_table_label()
        self.update_flow()
        self.update_score_bar()
        self.update_call_card()
        self.render_round_strip()
        self.render_chat()
        self._update_result()

    def update_table_label(self):
        """全桌摇骰状态：每人一个徽章（未摇 / 已摇 / 已亮牌）。"""
        online = self.is_online()
        self.badge_row_widget.setVisible(online)
        if not online:
            self.table_label.setText("")
            for b in self.roll_badges:
                b.setVisible(False)
            return
        active = list(self.game["active"])
        pending = self.round.get("revealed_slots", self.round.get("pending_reveals", {}))
        showing = bool(self.round["awaiting_reveal"])
        done = self.game["phase"] == "done"
        if done:
            self.table_label.setText("本把已结束 · 点「开始新的一把」再来")
        elif not self.game["order_set"]:
            self.table_label.setText("摇骰定顺序 · 大点先喊，同点随机排序")
        elif showing:
            self.table_label.setText("正在开骰 · 依次亮出每个人的点数")
        else:
            self.table_label.setText("本局摇骰进度（开骰前点数只有自己看得到）")
        for i, b in enumerate(self.roll_badges):
            if i not in active:
                b.setVisible(False)
                continue
            b.setVisible(True)
            if showing:
                state = "open" if i in pending else "wait"
            elif self.round["commits"].get(i):
                state = "done"
            else:
                state = "wait"
            b.set_content(self.names[i], state, me=(i == self.my_slot))
            if not self.game["order_set"] and i in self.game["order_rolls"]:
                b.state.setText("%d 点" % self.game["order_rolls"][i])

    def update_flow(self):
        """轮次流程条：上一手 / 现在轮到 / 再下一位。"""
        r = self.round
        active = self.game["active"]
        order = self.game.get("order") or list(rules.ALL_SLOTS)
        turn = r.get("turn_slot")
        if turn is not None and turn not in active:
            turn = rules.effective_turn(self.game)
        cur = r.get("current_call")

        if self.game["phase"] == "done":
            self.flow_prev.set_content("上一手", "本把已结束", "", "idle")
            self.flow_now.set_content("现在", "—", "点「开始新的一把」", "idle")
            self.flow_next.set_content("下一位", "—", "", "idle")
            return
        if not self.game.get("order_set"):
            self.flow_prev.set_content("上一手", "—", "顺序还没定", "idle")
            self.flow_now.set_content("现在", "每人摇骰一次", "大点先喊，同点随机", "idle")
            self.flow_next.set_content("下一位", "—", "", "idle")
            return
        if r["verify"] is not None:
            v = r["verify"]
            loser = v.get("loser_slot")
            self.flow_prev.set_content("上一手", "%s 开骰" % self.names[v["opener_slot"]],
                                       "%s · %s" % (v["summary"], score_change(v, self.names)), "prev")
            self.flow_now.set_content("现在", "本局已结算", "等待在场玩家确认", "idle")
            nxt = v.get("next_first")
            if isinstance(nxt, int) and 0 <= nxt < 3:
                why = "淘汰后轮到顺序后一位" if self.game["phase"] == "duel" and \
                    nxt != loser else "输家先喊"
                self.flow_next.set_content("下一局先喊", self.names[nxt], why, "next")
            else:
                self.flow_next.set_content("下一位", "—", "", "idle")
            return

        # 上一手
        caller = r.get("caller_slot")
        if cur and isinstance(caller, int) and 0 <= caller < 3:
            self.flow_prev.set_content(
                "上一手 · %s" % self.names[caller],
                rules.call_text(cur),
                "1 已喊，1 只算 1" if cur.get("no_wild") else "1 还能当万能",
                "prev")
        else:
            self.flow_prev.set_content("上一手", "尚未开喊", "本局还没人喊", "idle")

        # 现在
        if turn is None:
            self.flow_now.set_content("现在", "—", "", "idle")
        else:
            who = self.names[turn]
            act = "开骰，或继续往上喊" if cur else "先喊第一手"
            if turn == self.my_slot:
                act = "轮到你了 · " + act
            self.flow_now.set_content("现在轮到", who, act, "now")

        # 下一位
        if turn is None:
            self.flow_next.set_content("下一位", "—", "", "idle")
        else:
            nxt = rules.next_in_order(self.game, turn)
            if nxt is None or nxt == turn:
                self.flow_next.set_content("下一位", "—", "", "idle")
            else:
                self.flow_next.set_content("下一位", self.names[nxt],
                                           "等 %s 喊完" % self.names[turn], "next")

    def update_score_bar(self):
        turn = self.cur_turn()
        for i, (nm, vl) in enumerate(self.score_labels):
            nm.parentWidget().setVisible(i in self.game["order"])
            if i not in self.game["order"]:
                continue
            out = i not in self.game["active"] and self.game["phase"] != "three"
            is_turn = (not out and self.game.get("order_set") and turn == i
                       and self.round["verify"] is None)
            name = self.names[i] + ("（我）" if i == self.my_slot else "")
            status = self.roll_badges[i].state.text() if i in self.claimed else "待加入"
            if self.round["verify"] and i in self.claimed:
                status = "已确认" if i in self.round.get("confirmed", ()) else "待确认"
            avatar, state = self.seat_labels[i]
            if i not in self.claimed and not self.game["order_set"]:
                name = "玩家 %d" % (i + 1)
            avatar.setText(self.names[i][:1] if i in self.claimed else "·")
            state.setText("" if out or self.game["phase"] == "done" else status)
            restyle(state, "Ready" if status in ("已摇", "已亮牌", "已确认") else "Waiting")
            nm.setText(name)
            box = nm.parentWidget()
            if box is not None:
                restyle(box, "ScoreTurn" if is_turn else "ScoreRow")
            if out:
                restyle(nm, "ScoreOut")
                restyle(vl, "ScoreOut")
                vl.setText("%d 分 · 先输" % self.game["scores"].get(i, 0))
            else:
                restyle(nm, "ScoreName")
                restyle(vl, "ScoreVal")
                vl.setText(("%d 胜" if self.game.get("best_of") else "%d 分") % self.game["scores"].get(i, 0))
        phase = self.game["phase"]
        seq = " → ".join(self.names[s] for s in self.game.get("order", []))
        if not self.game.get("order_set"):
            rolls = self.game["order_rolls"]
            txt = "大点先喊，同点随机 · " + "　".join(
                "%s %s" % (self.names[s], "%d 点" % rolls[s] if s in rolls else "待摇")
                for s in self.game["order"])
        elif phase == "series":
            txt = "顺序：%s · %s" % (seq, rules.series_label(self.game["best_of"]))
        elif phase == "three":
            txt = "顺序：%s  ·  三人局，每小局输家 +1，先到 %d 分先输淘汰" % (seq, rules.LOSE_LIMIT)
        elif phase == "duel":
            txt = "单挑（比分继承）· 顺序：%s  ·  先到 %d 分后输，另一人赢" % (seq, rules.LOSE_LIMIT)
        else:
            txt = "本把结束：" + outcome_text(self.game["outcome"], self.names)
        self.phase_label.setToolTip(txt)
        number = self.game["round_no"] + int(self.round["verify"] is None)
        caption = "单挑" if phase == "duel" else "三人局"
        if self.game.get("best_of"):
            caption = "双人局 · " + rules.series_label(self.game["best_of"])
        if phase == "done":
            caption = "本把结束"
        elif not self.game["order_set"]:
            caption += " · 已加入 %d / %d" % (len(self.claimed), len(self.game["order"]))
        else:
            caption += "   ·   第 %d 局" % number
        self.phase_label.setText(caption)

    def update_straight_label(self, wild_off):
        """自己牌区下方实时提示顺子/豹子；1 被喊掉后也明确标注非顺子、非豹子。"""
        if self.my_dice is None or self.dice_stage.phase != "idle":
            self.straight_label.setVisible(False)
            return
        face = int((self.round.get("current_call") or {}).get("face") or 0)
        v = self.round.get("verify")
        if v is not None:
            straight = self.my_slot in (v.get("straights") or [])
            bz = (v.get("baozi_faces") or {}).get(str(self.my_slot))
            no_wild = bool(v.get("no_wild"))
        else:
            no_wild = bool(wild_off)
            straight = rules.is_straight(self.my_dice, no_wild)
            bz = None if straight else rules.is_baozi(self.my_dice, no_wild, face or None)
        if straight:
            txt = ("✦ 顺子（1 已喊，只算 1）· 你的 5 颗牌全部计 0" if no_wild
                   else "✦ 顺子（1 当万能补位）· 你的 5 颗牌全部计 0")
            restyle(self.straight_label, "StraightTag")
            self.straight_label.setText(txt)
            self.straight_label.setVisible(True)
        elif bz is not None:
            if not no_wild and bz == face and all(d == 1 for d in self.my_dice):
                txt = "✦ 豹子（1 未喊，可当任意点数）· 按 6 个 %d 计" % face
            else:
                txt = "✦ 豹子 %d · 按 6 个 %d 计" % (bz, bz)
            if not no_wild and any(d == 1 for d in self.my_dice):
                txt += "；1 未喊，牌里的 1 还给其他点数当万能"
            restyle(self.straight_label, "StraightTag")
            self.straight_label.setText(txt)
            self.straight_label.setVisible(True)
        elif no_wild:
            restyle(self.straight_label, "StraightNo")
            self.straight_label.setText("非顺子、非豹子（1 已喊掉，只算 1、不是万能）· 按正常点数计入")
            self.straight_label.setVisible(True)
        else:
            self.straight_label.setVisible(False)

    def _sync_turn_timer(self):
        # 同步心跳、聊天和改名都不改变当前手，不能重置倒计时。
        slot = self.cur_turn()
        key = (self.round_id, len(self.round.get("call_history", [])), slot) if self._can_act(slot) else None
        if key != self._turn_key:
            self._turn_key = key
            self._turn_notified = False
            self.turn_timer.stop()
            if key:
                self._turn_deadline = time.monotonic() + 10
                self.turn_timer.start()
        self.countdown.setVisible(key is not None)
        if key:
            self._tick_turn()

    def _tick_turn(self):
        if not self._turn_key or not self._can_act(self._turn_key[2]):
            self.turn_timer.stop()
            self._turn_key = None
            self.countdown.hide()
            return
        left = max(0, math.ceil(self._turn_deadline - time.monotonic()))
        style = "Overdue" if left <= 3 else "Countdown"
        if self.countdown.objectName() != style:
            restyle(self.countdown, style)
        self.countdown.setText("%d 秒" % left if left else "已超时")
        if left:
            return
        self.turn_timer.stop()
        if self.my_slot == self._turn_key[2] and not self._turn_notified:
            self._turn_notified = True
            self._remind_turn()

    def _remind_turn(self):
        self.turn_banner.setText("轮到你了，请喊骰或开骰" if self.round["current_call"] else "轮到你了，请先喊骰")
        restyle(self.turn_banner, "TurnBannerStuck")
        self.nav[0].click()
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        QApplication.alert(self, 5000)
        QApplication.beep()

    def update_call_card(self):
        active = self.game["active"]
        r = self.round
        cur = r["current_call"]
        caller = r["caller_slot"]
        caller_name = self.names[caller] if isinstance(caller, int) and 0 <= caller < 3 else "—"
        self.bid_title.setText("本局结算" if r["verify"] else "本局操作")
        self.call_state.setText("%s 喊了 %s" % (caller_name, rules.call_text(cur)) if cur else "尚未开喊")
        wild_off = bool(cur and cur.get("no_wild"))
        self.update_straight_label(wild_off)
        choices = rules.all_calls(cur, active)
        # 同步刷新时保留用户已选的叫法，避免刚选好就被重置成第一项
        old_pick = self.call_combo.currentData()
        self.call_combo.blockSignals(True)
        self.call_combo.clear()
        for c, f in choices:
            if f == 1:
                suffix = "（只算 1）" if wild_off else "（压 1）"
            elif wild_off:
                suffix = "（纯点数）"
            else:
                suffix = ""
            self.call_combo.addItem("%d 个 %d%s" % (c, f, suffix), (c, f))
        if old_pick in choices:
            for i in range(self.call_combo.count()):
                if self.call_combo.itemData(i) == old_pick:
                    self.call_combo.setCurrentIndex(i)
                    break
        self.call_combo.blockSignals(False)
        can_act = self._can_act(self.my_slot)

        ready = self._all_committed()
        self.btn_call.setEnabled(can_act and ready and bool(choices))
        modes = self._open_modes(self.my_slot)
        self.btn_open.setEnabled("normal" in modes)
        self.btn_jump.setVisible("jump" in modes)
        self.btn_double.setVisible("double" in modes)
        if "jump" in modes:
            self.btn_jump.setToolTip("跳过 %s，开 %s 的 %s" % (
                self.names[self.cur_turn()], self.names[r["caller_slot"]], rules.call_text(cur)))

        # 醒目显示「轮到谁 + 下一个是谁」
        turn = self.cur_turn()
        nxt = rules.next_in_order(self.game, turn) if turn is not None else None
        nxt_name = self.names[nxt] if isinstance(nxt, int) and 0 <= nxt < 3 else None
        banner, b_style = "请每人摇骰一次定顺序", "TurnBanner"
        if self.game["phase"] == "done":
            banner = "本把结束 · " + outcome_text(self.game["outcome"], self.names)
            b_style = "TurnBannerResult"
        elif r["verify"] is not None:
            v = r["verify"]
            loser = self.names[v["loser_slot"]]
            banner = "%s  ·  %s" % (score_change(v, self.names), v["summary"])
            if v.get("event") == "eliminated":
                banner = "%s 淘汰  ·  下局 %s 先喊" % (loser, self.names[v["next_first"]])
            b_style = "TurnBannerResult"
        elif r["awaiting_reveal"]:
            got = len(r.get("revealed_slots", r.get("pending_reveals", {})))
            banner, b_style = "正在开骰，已亮牌 %d/%d 人…" % (got, len(active)), "TurnBannerOther"
        elif self._version_warn:
            banner, b_style = "⚠ 房间里有旧版程序，请所有玩家都换成最新版 exe，否则开骰会失败", "TurnBannerStuck"
        elif self._sync_notice:
            banner, b_style = self._sync_notice, "TurnBannerStuck"
        elif self._reveal_warn:
            banner, b_style = self._reveal_warn, "TurnBannerStuck"
        elif self.is_online() and not set(active) <= self.claimed:
            banner = "等待玩家加入（%d/%d）" % (len(self.claimed), len(self.game["order"]))
        elif self.game.get("order_set") and turn is not None:
            who = self.names[turn]
            action = "开骰或继续喊" if cur else "先喊"
            tail = ("　·　下一个：%s" % nxt_name) if nxt_name else ""
            if turn == self.my_slot:
                banner, b_style = "▶ 轮到你（%s）%s%s" % (who, action, tail), "TurnBannerMe"
            else:
                banner, b_style = "轮到 %s %s%s" % (who, action, tail), "TurnBannerOther"
        if (self.game["phase"] != "done" and self.game["order_set"] and not ready
                and not r["verify"] and not self._reveal_warn and not self._version_warn
                and set(active) <= self.claimed):
            banner = "等待其他玩家摇骰" if self.my_slot not in active or self.my_slot in r["commits"] else "请先摇骰"
            b_style = "TurnBanner"
        self._sync_turn_timer()
        if not self._turn_notified:
            self.turn_banner.setText(banner)
            restyle(self.turn_banner, b_style)

        if r["verify"]:
            v = r["verify"]
            detail = []
            for slot in v.get("straights", []):
                detail.append("%s 顺子计 0" % self.names[slot])
            for slot, face in v.get("baozi_faces", {}).items():
                detail.append("%s 豹子计 6 个 %s" % (self.names[int(slot)], face))
            if cur:
                detail.append("实际共 %d 个 %d" % (v["actual"], cur["face"]))
            self.verify_label.setText(v["detail"] if v.get("checks") else "  ·  ".join(detail))
            restyle(self.verify_label, "Outcome")
        else:
            if self._reveal_warn:
                self.verify_label.setText(self._reveal_warn)
                restyle(self.verify_label, "Outcome")
            elif wild_off:
                self.verify_label.setText("本局 1 点已喊，1 只算 1、不再当万能")
                restyle(self.verify_label, "Small")
            elif cur:
                self.verify_label.setText("本局 1 点未喊，1 可当万能；喊 1 的数量 = 上家数量 - 1")
                restyle(self.verify_label, "Small")
            else:
                self.verify_label.setText("起手最少 %d 个 2~6，也可喊 %d 个 1" % (
                    rules.start_count(active), rules.start_count(active) - 1))
                restyle(self.verify_label, "Small")

        if r["verify"] and r["verify"].get("dice"):
            parts = []
            for s in self.game["order"]:
                d = r["verify"]["dice"].get(str(s))
                if isinstance(d, list):
                    parts.append("%s：%s" % (self.names[s], " ".join(str(x) for x in d)))
            self.reveal_label.setText("   /   ".join(parts))
        else:
            self.reveal_label.setText("")

        self.reveal_label.setVisible(bool(self.reveal_label.text()))
        for widget in (self.btn_call, self.btn_open, self.call_combo):
            widget.setVisible(not r["verify"] and self.game["phase"] != "done")
        steps = r.get("call_history", [])
        lines = []
        for i, c in enumerate(steps, 1):
            s = c.get("slot", 0)
            nm = self.names[s] if isinstance(s, int) and 0 <= s < 3 else "?"
            mark = "  · 1 点不再万能" if c.get("face") == 1 else ""
            lines.append("%d. %s 喊 %d 个 %d%s" % (i, nm, c.get("count", 0), c.get("face", 0), mark))
        if r["verify"]:
            lines.append("· %s 开骰，%s" % (self.names[v["opener_slot"]], score_change(v, self.names)))
        self.call_steps.setPlainText("\n".join(lines) if lines else "本局尚未开喊")

        pending = r["verify"] is not None and self.game["phase"] != "done"
        self.btn_next_round.setVisible(pending and self.my_slot in active and self.my_slot in self.claimed)
        self.btn_next_round.setText("查看结算 · 已确认 %d/%d" % (len(r.get("confirmed", ())), len(active)))
        self.roll_btn.setToolTip("按空格键摇骰，或点击此按钮")
        self.btn_new_game.setVisible(self.game["phase"] == "done" and self.host is not None)

        my_committed = r["commits"].get(self.my_slot) is not None
        can_roll = (self.is_online() and self.game.get("order_set") and not pending
                    and set(active) <= self.claimed and self.my_dice is None
                    and self.my_slot in active
                    and not r["awaiting_reveal"]
                    and self.game["phase"] != "done"
                    and not my_committed)
        if not self.game["order_set"]:
            rolled = self.my_slot in self.game["order_rolls"]
            self.roll_btn.setEnabled(self.is_online() and set(active) <= self.claimed and not rolled)
            self.roll_btn.setText("已摇 %d 点 · 等待其他人" % self.game["order_rolls"][self.my_slot]
                                  if rolled else "摇骰定顺序（空格）")
            return
        self.roll_btn.setEnabled(can_roll)
        if self.dice_stage.phase == "idle":
            if self.game["phase"] == "done":
                label = "本把已结束"
            elif self.my_slot not in active:
                label = "已淘汰 · 观战中"
            elif my_committed:
                label = "已摇好 ✓"
            elif self.my_dice is not None:
                label = "正在提交…"
            elif r["verify"]:
                label = "等待在场玩家确认下一局"
            else:
                label = "摇一摇（空格）"
            self.roll_btn.setText(label)

    def render_round_strip(self):
        """喊骰区下方一排小方框，每个方框对应一小局，点击在下方页内展开完整记录。"""
        while self.round_strip_layout.count() > 1:
            item = self.round_strip_layout.takeAt(0)
            if item.widget():
                dispose(item.widget())
        self.round_count_label.setText(
            "共 %d 小局 · 点方框在下方看详情" % len(self.round_log) if self.round_log
            else "点方框看这一局的完整记录"
        )
        entries = list(self.round_log)
        nos = [e.get("no", i + 1) for i, e in enumerate(entries)]
        if self.selected_round_no not in nos:
            self.selected_round_no = None
            self.round_detail.setVisible(False)
        for idx, e in enumerate(entries):
            no = e.get("no", idx + 1)
            loser = e.get("loser_slot", 0)
            nm = self.names[loser] if isinstance(loser, int) and 0 <= loser < 3 else "?"
            tag = "淘汰" if e.get("event") == "eliminated" else ("结束" if e.get("event") == "game_over" else "")
            txt = "第 %d 局\n输 %s +1"
            if e.get("checks"):
                txt, nm = "第 %d 局\n%s", "双开"
            elif e.get("winner_slot") is not None:
                nm = self.names[e["winner_slot"]]
                txt = "第 %d 局\n赢 %s"
            if tag:
                txt += "\n%s" % tag
            b = QPushButton(txt % (no, nm))
            if no == self.selected_round_no:
                b.setObjectName("RoundBoxSel")
            else:
                b.setObjectName("RoundBoxLast" if idx == len(entries) - 1 else "RoundBox")
            b.setFixedSize(90, 62)
            b.setToolTip("第 %d 局：%s" % (no, e.get("summary", "")))
            b.clicked.connect(lambda checked=False, ent=e, n=no: self.show_round_detail(ent, n))
            self.round_strip_layout.insertWidget(idx, b)
        if self.round["verify"] is None and self.game.get("order_set") and self.is_online():
            b = QPushButton("第 %d 局\n进行中" % (len(entries) + 1))
            b.setObjectName("RoundBoxLive")
            b.setFixedSize(90, 62)
            self.round_strip_layout.insertWidget(len(entries), b)
        if self.selected_round_no is not None:
            for e in entries:
                if e.get("no") == self.selected_round_no:
                    self.fill_round_detail(e)
                    break

    def hide_round_detail(self):
        self.selected_round_no = None
        self.round_detail.setVisible(False)
        self.render_round_strip()

    def show_round_detail(self, entry, no=None):
        """在「小局记录」卡片下方页内展开这一局的完整记录（不再弹窗）。"""
        no = entry.get("no", 0) if no is None else no
        if self.selected_round_no == no and not self.round_detail.isHidden():
            self.hide_round_detail()
            return
        self.selected_round_no = no
        self.fill_round_detail(entry)
        self.render_round_strip()

    def fill_round_detail(self, entry):
        """把一条小局记录填进页内详情面板。"""
        self.round_detail.load(entry, self.names,
                               self.game.get("order", list(rules.ALL_SLOTS)))

    def render_chat(self):
        colors = THEMES[self.skin.key]
        lines = []
        for m in self.chat_log[-100:]:
            slot = m.get("slot", 0)
            name = self.names[slot] if isinstance(slot, int) and 0 <= slot < 3 else "?"
            color = colors[f"seat{slot}"] if type(slot) is int and 0 <= slot < 3 else colors["ink"]
            lines.append('<p style="margin: 4px 0 11px"><span style="color:%s">%s</span>'
                         '&nbsp;&nbsp; <b style="color:%s">%s</b>&nbsp;&nbsp; %s</p>' %
                         (colors["muted"], escape(str(m.get("time", ""))), color, escape(name),
                          escape(str(m.get("text", "")))))
        content = "".join(lines)
        if content != getattr(self, "_chat_html", None):
            self._chat_html = content
            self.chat_browser.setHtml(content)
            bar = self.chat_browser.verticalScrollBar()
            bar.setValue(bar.maximum())

    def refresh_all(self):
        self.render_calendar()
        self.render_history()
        self.render_streaks()
        self.update_online_bar()
        if self.is_online() and self.my_slot in self.claimed:
            self._show_order()

    def select_day(self, day_str):
        self.selected_day = day_str
        y, m, _ = (int(x) for x in day_str.split("-"))
        self.cal_year, self.cal_month = y, m
        self.render_calendar()
        self.render_history()

    def goto_today(self):
        self.select_day(date.today().strftime("%Y-%m-%d"))

    def prev_month(self):
        self.cal_month -= 1
        if self.cal_month == 0:
            self.cal_month, self.cal_year = 12, self.cal_year - 1
        self.render_calendar()

    def next_month(self):
        self.cal_month += 1
        if self.cal_month == 13:
            self.cal_month, self.cal_year = 1, self.cal_year + 1
        self.render_calendar()

    def render_calendar(self):
        clear_layout(self.cal_grid)
        self.cal_label.setText("%d 年 %d 月" % (self.cal_year, self.cal_month))
        for col, name in enumerate(["一", "二", "三", "四", "五", "六", "日"]):
            lb = QLabel(name)
            lb.setObjectName("Small")
            lb.setAlignment(Qt.AlignCenter)
            self.cal_grid.addWidget(lb, 0, col)

        first = date(self.cal_year, self.cal_month, 1)
        offset = first.weekday()
        next_first = date(self.cal_year + (self.cal_month == 12), (self.cal_month % 12) + 1, 1)
        days = (next_first - first).days
        today_str = date.today().strftime("%Y-%m-%d")
        marked = active_days(self.records)
        for idx in range(offset + days):
            row, col = 1 + idx // 7, idx % 7
            if idx < offset:
                continue
            num = idx - offset + 1
            day_str = "%04d-%02d-%02d" % (self.cal_year, self.cal_month, num)
            b = QPushButton(("%d·" % num) if day_str in marked else str(num))
            if day_str == self.selected_day:
                b.setObjectName("DaySelected")
            elif day_str in marked:
                b.setObjectName("DayMarked")
            else:
                b.setObjectName("DayBtn")
            if day_str == today_str and day_str != self.selected_day:
                b.setProperty("today", True)
            b.clicked.connect(lambda checked=False, d=day_str: self.select_day(d))
            self.cal_grid.addWidget(b, row, col)

    def render_history(self):
        clear_layout(self.history_layout, keep_last=True)
        outcome = self.records["outcomes"].get(self.selected_day)
        self.outcome_summary.setText(
            ("本把结果：" + outcome_text(outcome, self.names)) if outcome else "本把结果：尚未记录"
        )
        days = sorted(self.records["outcomes"].keys(), reverse=True)
        if not days:
            lb = QLabel("还没有整把的输赢记录")
            lb.setObjectName("Small")
            self.history_layout.insertWidget(0, lb)
            return
        count_lb = QLabel("历史整把结果（共 %d 把）" % len(days))
        count_lb.setObjectName("Small")
        self.history_layout.insertWidget(0, count_lb)
        for idx, d in enumerate(days):
            o = self.records["outcomes"][d]
            row = QFrame()
            row.setObjectName("HistoryRow")
            h = QHBoxLayout(row)
            h.setContentsMargins(10, 4, 8, 4)
            h.setSpacing(8)
            dl = QLabel(d)
            dl.setObjectName("Small")
            dl.setFixedWidth(76)
            txt = outcome_text(o, self.names)
            val = QLabel(txt)
            val.setStyleSheet("font-size: 11px; font-weight: 600;")
            h.addWidget(dl)
            h.addWidget(val, 1)
            if o.get("rounds"):
                rn = QLabel("%d 小局" % o["rounds"])
                rn.setObjectName("Small")
                h.addWidget(rn)
            logs = o.get("round_log")
            if isinstance(logs, list) and logs:
                opened = (self.hist_day == d)
                b = QPushButton("收起小局" if opened else "看小局")
                b.setObjectName("Tiny")
                b.clicked.connect(lambda checked=False, dd=d, ll=logs: self.show_game_rounds(dd, ll))
                h.addWidget(b)
            self.history_layout.insertWidget(idx + 1, row)
        if self.hist_day is not None:
            logs = self.records["outcomes"].get(self.hist_day, {}).get("round_log")
            if isinstance(logs, list) and logs:
                self.render_hist_rounds(self.hist_day, logs)
            else:
                self.hide_hist_rounds()

    def hide_hist_rounds(self):
        self.hist_day = None
        self.hist_round_no = None
        self.hist_detail.setVisible(False)
        self.render_history()

    def render_hist_rounds(self, day_str, logs):
        """把某一天的小局按钮插到历史列表里，并在下方页内展示选中的那一局。"""
        # 清掉上一次插入的小局条
        for i in range(self.history_layout.count() - 1, -1, -1):
            item = self.history_layout.itemAt(i)
            w = item.widget()
            if w is not None and w.property("hist_round_bar"):
                self.history_layout.takeAt(i)
                dispose(w)
        days = sorted(self.records["outcomes"].keys(), reverse=True)
        if day_str not in days:
            self.hist_detail.setVisible(False)
            return
        pos = days.index(day_str) + 2  # 顶部有标题行
        bar = QWidget()
        bar.setProperty("hist_round_bar", True)
        bar.setStyleSheet("background: transparent;")
        v = QVBoxLayout(bar)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(4)
        tip = QLabel("%s 的小局 · 点方框在下方看详情" % day_str)
        tip.setObjectName("Small")
        v.addWidget(tip)
        strip = QHBoxLayout()
        strip.setSpacing(6)
        strip.addStretch()
        record = self.records["outcomes"][day_str]
        names = record.get("names", self.names)
        for e in logs:
            no = e.get("no", "?")
            loser = e.get("loser_slot")
            nm = names[loser] if isinstance(loser, int) and 0 <= loser < 3 else "?"
            b = QPushButton("第 %s 局\n%s" % (no, "双开" if e.get("checks") else "输 " + nm))
            b.setObjectName("RoundBoxSel" if no == self.hist_round_no else "RoundBox")
            b.setFixedSize(76, 50)
            b.clicked.connect(lambda checked=False, ent=e, n=no, dd=day_str, ll=logs:
                              self.pick_hist_round(dd, ll, ent, n))
            strip.addWidget(b)
        v.addLayout(strip)
        self.history_layout.insertWidget(pos, bar)
        cur = None
        for e in logs:
            if e.get("no") == self.hist_round_no:
                cur = e
                break
        if cur is None and logs:
            cur = logs[0]
            self.hist_round_no = cur.get("no")
        if cur is not None:
            self.hist_detail.load(cur, names, record.get("order", rules.ALL_SLOTS))
        else:
            self.hist_detail.setVisible(False)

    def pick_hist_round(self, day_str, logs, entry, no):
        if self.hist_round_no == no:
            self.hist_round_no = None
            self.hist_detail.setVisible(False)
        else:
            self.hist_round_no = no
        self.render_hist_rounds(day_str, logs)

    def show_game_rounds(self, day_str, logs):
        """点「看小局」：在历史列表里页内展开这一天的小局（不再弹窗）。"""
        if self.hist_day == day_str:
            self.hide_hist_rounds()
            return
        self.hist_day = day_str
        self.hist_round_no = logs[0].get("no") if logs else None
        self.render_history()

    def render_streaks(self):
        clear_layout(self.streak_box)
        streaks = compute_streaks(self.records)
        max_cur = max((s["current"] for s in streaks), default=0)
        max_win = max((s["win_current"] for s in streaks), default=0)
        for i, s in enumerate(streaks):
            hot = max_cur > 0 and s["current"] == max_cur
            row = QFrame()
            row.setObjectName("StreakHot" if hot else "StreakRow")
            h = QHBoxLayout(row)
            h.setContentsMargins(12, 12, 12, 12)
            h.setSpacing(8)
            nm = QLabel(self.names[i])
            nm.setObjectName("StreakName")
            win_hot = max_win > 0 and s["win_current"] == max_win
            vl = QLabel("连胜 %d（%d）　｜　连败 %d（%d）" % (
                s["win_current"], s["win_best"], s["current"], s["best"]))
            vl.setObjectName("StreakHotVal" if (hot or win_hot) else "StreakVal")
            h.addWidget(nm)
            h.addWidget(vl)
            h.addStretch()
            self.streak_box.addWidget(row)

    def open_rename(self):
        name = self._ask_name("修改我的昵称")
        if not name:
            if self.guest and self.my_slot not in self.claimed:
                self.leave_room()
            return
        if self.host:
            self._apply_claim(self.my_slot, name)
        elif self.guest:
            self.guest.send({"t": "claim", "name": name})
        else:
            self.cfg["my_name"] = name
            save_config(self.cfg)

    def open_streak_dialog(self):
        dlg = CenteredDialog(self, "连胜 / 连败设置")
        dlg.setMinimumWidth(430)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)
        title = QLabel("手动修改连胜与连败")
        title.setObjectName("CardTitle")
        lay.addWidget(title)
        note = QLabel("留空表示沿用自动记录；填写「当前」后，从今天起继续自动累加。")
        note.setObjectName("Small")
        note.setWordWrap(True)
        lay.addWidget(note)

        streaks = compute_streaks(self.records)
        edits = {}
        for kind, label, key, cur_key, best_key in (
            ("win", "连胜", "manual_win_streaks", "win_current", "win_best"),
            ("lose", "连败", "manual_streaks", "current", "best"),
        ):
            sec = QLabel(label)
            sec.setObjectName("StreakName")
            lay.addWidget(sec)
            manual = self.records.get(key, {})
            for i in range(3):
                m = manual.get(str(i)) or {}
                row = QHBoxLayout()
                nm = QLabel(self.names[i])
                nm.setFixedWidth(52)
                nm.setObjectName("StreakName")
                row.addWidget(nm)
                row.addWidget(QLabel("当前"))
                ec = QLineEdit()
                ec.setPlaceholderText(str(streaks[i][cur_key]))
                ec.setFixedWidth(56)
                if "current" in m:
                    ec.setText(str(m["current"]))
                row.addWidget(ec)
                row.addWidget(QLabel("最长"))
                eb = QLineEdit()
                eb.setPlaceholderText(str(streaks[i][best_key]))
                eb.setFixedWidth(56)
                if "best" in m:
                    eb.setText(str(m["best"]))
                row.addWidget(eb)
                row.addStretch()
                lay.addLayout(row)
                edits[(kind, i)] = (ec, eb)

        btn_row = QHBoxLayout()
        b_clear = QPushButton("清除手动设置")
        b_clear.setObjectName("Tiny")
        b_clear.clicked.connect(lambda: self.clear_manual_from_dialog(dlg))
        btn_row.addWidget(b_clear)
        btn_row.addStretch()
        b_cancel = QPushButton("取消")
        b_cancel.clicked.connect(dlg.reject)
        b_ok = QPushButton("保存")
        b_ok.setObjectName("Primary")
        b_ok.clicked.connect(dlg.accept)
        btn_row.addWidget(b_cancel)
        btn_row.addWidget(b_ok)
        lay.addLayout(btn_row)

        if dlg.exec() == QDialog.Accepted:
            for kind in ("win", "lose"):
                for i in range(3):
                    ec, eb = edits[(kind, i)]
                    c_txt, b_txt = ec.text().strip(), eb.text().strip()
                    c_val = int(c_txt) if c_txt.isdigit() else None
                    b_val = int(b_txt) if b_txt.isdigit() else None
                    if c_val is not None or b_val is not None:
                        set_manual_streak(self.records, i, c_val, b_val, win=(kind == "win"))
            save_records(self.records)
            self.emit_event({"t": "manual_streaks",
                             "manual": self.records["manual_streaks"],
                             "manual_win": self.records["manual_win_streaks"]})
            self.render_streaks()

    def clear_manual_from_dialog(self, dlg):
        clear_manual_streaks(self.records)
        save_records(self.records)
        self.emit_event({"t": "manual_streaks",
                         "manual": self.records["manual_streaks"],
                         "manual_win": self.records["manual_win_streaks"]})
        self.render_streaks()
        dlg.accept()

    def closeEvent(self, event):
        self.turn_timer.stop()
        self.close_room()
        self.leave_room()
        super().closeEvent(event)


def run_selftest():
    from itertools import permutations
    for best_of in (0, 3, 5):
        g = rules.new_game(best_of=best_of, host_slot=2)
        for slot in list(g["order"]):
            assert not g["order_set"] and rules.roll_order(g, slot)
            assert not rules.roll_order(g, slot)
        rolls = g["order_rolls"]
        assert g["order_set"] and g["turn_slot"] == g["order"][0]
        assert [rolls[s] for s in g["order"]] == sorted(rolls.values(), reverse=True)

    # 第二手喊 1 时，第一手仍按当时的万能规则判定。
    first_call = dict(count=4, face=2, caller_slot=0, no_wild=False)
    last_call = dict(count=3, face=1, caller_slot=1, no_wild=True)
    g = rules.new_game([0, 1, 2])
    dice = {0: [1, 2, 2, 3, 3], 1: [1, 4, 4, 5, 5], 2: [6]*5}
    v, event = rules.settle_round(g, last_call, dice, 2, first_call)
    assert [c["actual"] for c in v["checks"]] == [4, 2]
    assert g["scores"] == {0: 0, 1: 1, 2: 1} and g["round_no"] == 1 and not event
    g = rules.new_game([0, 1, 2])
    g["scores"][2] = 4
    v, event = rules.settle_round(g, last_call, {s: [1]*5 for s in range(3)}, 2, first_call)
    assert event == "eliminated" and g["scores"][2] == 6 and g["turn_slot"] == 0
    assert rules.set_scores(g, g["scores"])[0] and g["scores"][2] == 6
    g = rules.new_game([0, 1, 2])
    g["scores"].update({0: 4, 1: 4})
    v, event = rules.settle_round(g, last_call, {s: [6]*5 for s in range(3)}, 2, first_call)
    assert event == "game_over" and g["outcome"] == {"first_lose": 0, "second_lose": 1, "winner": 2}
    for order in permutations(rules.ALL_SLOTS):
        for i, loser in enumerate(order):
            first = order[(i + 1) % 3]
            g = rules.new_game(order)
            assert rules.set_scores(g, {s: 5 if s == loser else 0 for s in order})[0]
            assert g["turn_slot"] == first
            g = rules.new_game(order)
            g["scores"][loser] = 4
            rules.apply_call(g, (4, 5), loser)
            assert not rules.set_order(g, order)
            v, event = rules.settle_round(g, dict(g["current_call"], caller_slot=loser),
                                          {s: [2] * 5 for s in order}, first)
            assert event == "eliminated" and g["turn_slot"] == v["next_first"] == first
    # 双人直接开局按胜场计分，房主可能是上次联机分配的 2 号位。
    for best_of, target in ((3, 2), (5, 3)):
        g = rules.new_game(best_of=best_of, host_slot=2)
        assert not rules.set_order(g, [0, 1, 2])
        assert rules.set_order(g, [0, 2])
        assert not rules.set_scores(g, {0: target, 2: target})[0]
        for wins in range(1, target + 1):
            v, event = rules.settle_round(g, {"count": 3, "face": 5, "caller_slot": 0},
                                          {0: [2]*5, 2: [3]*5}, 2)
            assert g["scores"] == {0: 0, 2: wins} and v["winner_slot"] == 2
            if wins < target:
                assert event is None and g["turn_slot"] == 0
                rules.new_round(g)
        assert event == "game_over" and g["outcome"]["winner"] == 2
        assert g["outcome"]["result"] == [target, 0]
        stats = compute_streaks({"outcomes": {"2026-12-25": g["outcome"]}})
        assert stats[0]["current"] == stats[2]["win_current"] == 1
        assert stats[1]["current"] == stats[1]["win_current"] == 0
    three = (0, 1, 2)
    duel = (1, 2)
    assert rules.start_count(three) == 4 and rules.total_dice(three) == 15
    assert rules.start_count(duel) == 3 and rules.total_dice(duel) == 10
    assert rules.normal_calls(None, three)[0] == (4, 2)
    assert rules.normal_calls(None, duel)[0] == (3, 2)
    # 1 未喊：压 1 数量 = 上家数量 - 1（起手 3 个 1 / 单挑 2 个 1）
    assert rules.ones_call(None, three) == (3, 1)
    assert rules.ones_call({"count": 4, "face": 2}, three) == (3, 1)
    assert rules.ones_call({"count": 5, "face": 2}, three) == (4, 1)
    assert rules.ones_call({"count": 6, "face": 2}, three) == (5, 1)
    assert rules.ones_call(None, duel) == (2, 1)
    assert rules.ones_call({"count": 3, "face": 6}, duel) == (2, 1)
    assert rules.ones_call({"count": 4, "face": 2}, duel) == (3, 1)
    assert not rules.is_legal_call({"count": 5, "face": 4}, 3, 1, three)
    assert rules.is_legal_call({"count": 5, "face": 4}, 4, 1, three)
    assert not rules.is_legal_call({"count": 4, "face": 2}, 4, 1, three)
    assert rules.is_legal_call({"count": 4, "face": 2}, 3, 1, three)
    assert rules.is_legal_call({"count": 4, "face": 4}, 4, 5, three)
    assert not rules.is_legal_call({"count": 4, "face": 4}, 4, 3, three)
    # 喊了 5 个 2 之后仍有一大把合法下一手，不会「全部点不了」
    c5 = rules.all_calls({"count": 5, "face": 2}, three)
    assert (4, 1) in c5 and (5, 3) in c5 and len(c5) > 40
    # 1 已喊：1 只算 1；回喊 1 点最低 = 上家数量 + 1，可继续往上加
    assert rules.ones_options({"count": 3, "face": 1, "no_wild": True}, three)[:3] == [(4, 1), (5, 1), (6, 1)]
    assert rules.ones_options({"count": 4, "face": 2, "no_wild": True}, three)[:3] == [(5, 1), (6, 1), (7, 1)]
    assert (4, 1) not in rules.ones_options({"count": 4, "face": 2, "no_wild": True}, three)
    assert (4, 2) in rules.normal_calls({"count": 4, "face": 1, "no_wild": True}, three)
    assert (4, 3) in rules.normal_calls({"count": 4, "face": 2, "no_wild": True}, three)
    assert (5, 5) in rules.normal_calls({"count": 5, "face": 4, "no_wild": True}, three)
    assert (5, 2) not in rules.normal_calls({"count": 5, "face": 4, "no_wild": True}, three)

    # 第五版：按顺序轮转 + 每局输家先喊 + 淘汰后顺序后一位先喊
    g_order = rules.new_game([2, 0, 1])
    assert g_order["order"] == [2, 0, 1] and g_order["turn_slot"] == 2
    assert rules.set_order(g_order, [1, 2, 0]) and rules.normal_order([1, 1, 2]) is None
    assert rules.new_game()["order_set"] is False
    rules.apply_call(g_order, (4, 3), 1)
    assert g_order["turn_slot"] == 2
    # 第五版：4 个 2（1 万能）→ 3 个 1 → 4 个 2（纯 2）→ 5 个 1
    g_ones = rules.new_game([0, 1, 2])
    rules.apply_call(g_ones, (4, 2), 0)
    rules.apply_call(g_ones, (3, 1), 1)
    assert g_ones["current_call"]["no_wild"] is True
    assert (4, 2) in rules.normal_calls(g_ones["current_call"], three)
    assert (4, 1) in rules.ones_options(g_ones["current_call"], three)
    rules.apply_call(g_ones, (4, 1), 2)
    assert g_ones["current_call"]["no_wild"] is True
    assert (5, 1) in rules.ones_options(g_ones["current_call"], three)
    assert (4, 2) in rules.normal_calls(g_ones["current_call"], three)
    rules.apply_call(g_ones, (4, 2), 0)
    assert g_ones["current_call"]["no_wild"] is True
    assert rules.ones_options(g_ones["current_call"], three)[0] == (5, 1)
    # 顺子：1 未喊看「非 1 四颗不重复或 23456」，1 已喊只认 12345 / 23456
    assert rules.is_straight([1, 2, 3, 5, 6], False)
    assert rules.is_straight([2, 3, 4, 5, 6], False)
    assert rules.is_straight([1, 2, 3, 4, 5], False)
    assert not rules.is_straight([1, 1, 2, 3, 4], False)
    assert not rules.is_straight([1, 2, 3, 3, 5], False)
    assert rules.is_straight([1, 2, 3, 4, 5], True)
    assert rules.is_straight([2, 3, 4, 5, 6], True)
    assert not rules.is_straight([1, 2, 3, 5, 6], True)
    sd = {"0": [1, 2, 3, 4, 5], "1": [1, 2, 3, 4, 5], "2": [2, 2, 2, 2, 2]}
    v2, _ = rules.settle_round(rules.new_game(),
                               {"count": 9, "face": 5, "caller_slot": 0}, sd, 1)
    assert v2["straight_duel"] and v2["loser_slot"] == 1 and v2["actual"] == 0
    pure = {"0": [1, 1, 2, 3, 4], "1": [1, 2, 3, 4, 5], "2": [1, 2, 3, 4, 5]}
    # 1 已喊时后两人是顺子（12345），牌全计 0，只剩位置 0 的 1 个纯 2
    assert rules.verify_call({"count": 4, "face": 2, "no_wild": True}, pure)["actual"] == 1
    assert rules.verify_call({"count": 4, "face": 2, "no_wild": True}, pure)["straights"] == [1, 2]
    # 1 未喊时后两人同样顺子，只数位置 0 的 1 个 2 + 2 个万能 1
    assert rules.verify_call({"count": 4, "face": 2}, pure)["actual"] == 3
    assert rules.verify_call({"count": 3, "face": 1}, pure)["actual"] == 2
    # 豹子：5 颗全同或任意颗 1 补同点 → 按 6 个计；1 喊掉后转严格
    assert rules.is_baozi([2, 2, 2, 2, 2], False) == 2
    assert rules.is_baozi([1, 4, 4, 4, 4], False) == 4
    assert rules.is_baozi([1, 1, 1, 1, 4], False) == 4
    assert rules.is_baozi([1, 1, 1, 1, 1], False, 5) == 5
    assert rules.is_baozi([1, 4, 4, 4, 4], True) is None
    assert rules.is_baozi([4, 4, 4, 4, 4], True) == 4
    bz = {"0": [1, 4, 4, 4, 4], "1": [2, 2, 2, 2, 2], "2": [3, 3, 4, 5, 6]}
    assert rules.verify_call({"count": 7, "face": 4}, bz)["actual"] == 7
    assert rules.verify_call({"count": 2, "face": 5}, bz)["actual"] == 2
    assert rules.verify_call({"count": 5, "face": 4, "no_wild": True}, bz)["actual"] == 5

    dice = {"0": [1, 1, 3, 3, 5], "1": [2, 2, 4, 4, 6], "2": [3, 3, 3, 5, 6]}
    assert rules.verify_call({"count": 4, "face": 5}, dice)["actual"] == 4
    assert not rules.verify_call({"count": 5, "face": 5}, dice)["ok"]
    assert rules.verify_call({"count": 3, "face": 1}, dice)["actual"] == 2

    salt = "abc123"
    commit = rules.make_commit(1, [2, 3, 4, 5, 6], salt)
    assert rules.verify_commit(commit, 1, [2, 3, 4, 5, 6], salt)
    assert not rules.verify_commit(commit, 2, [2, 3, 4, 5, 6], salt)
    assert not rules.verify_commit(commit, 1, [1, 3, 4, 5, 6], salt)

    g = rules.new_game()
    rules.new_round(g)
    for _ in range(4):
        v, ev = rules.settle_round(g, {"count": 4, "face": 5, "caller_slot": 0}, dice, 2)
        assert ev is None and g["scores"][2] < rules.LOSE_LIMIT
    v, ev = rules.settle_round(g, {"count": 4, "face": 5, "caller_slot": 0}, dice, 2)
    assert ev == "eliminated" and g["phase"] == "duel" and g["active"] == [0, 1]
    assert g["outcome"]["first_lose"] == 2 and g["scores"][2] == rules.LOSE_LIMIT
    assert g["turn_slot"] == 0  # 被淘汰者 2 的顺序后面是 0
    duel_dice = {"0": [5, 5, 1, 2, 3], "1": [2, 2, 4, 4, 6]}
    for _ in range(4):
        v, ev = rules.settle_round(g, {"count": 3, "face": 5, "caller_slot": 0}, duel_dice, 1)
        assert ev is None
    v, ev = rules.settle_round(g, {"count": 3, "face": 5, "caller_slot": 0}, duel_dice, 1)
    assert ev == "game_over" and g["phase"] == "done"
    assert g["outcome"]["second_lose"] == 1 and g["outcome"]["winner"] == 0

    # 回归：淘汰后 turn_slot 为 0 时不能被当成假值回退到已淘汰的人
    import itertools
    for order in itertools.permutations([0, 1, 2]):
        for loser in range(3):
            gg = rules.new_game(list(order))
            gg["scores"][loser] = rules.LOSE_LIMIT - 1
            _, e2 = rules.settle_round(
                gg, {"count": 9, "face": 5, "caller_slot": loser},
                {str(s): [2, 2, 2, 2, 2] for s in range(3)}, 2)
            assert e2 == "eliminated", (order, loser, e2)
            assert loser not in gg["active"]
            rr = rules.new_round(gg)
            assert rr["turn_slot"] in gg["active"], (order, loser, rr["turn_slot"], gg["active"])
            assert rr["turn_slot"] != loser
            assert rr["turn_slot"] == gg["turn_slot"]
            # 兜底：轮次被写坏时也要落在在场的人身上
            gg["turn_slot"] = loser
            assert rules.new_round(gg)["turn_slot"] in gg["active"]
            assert rules.effective_turn(gg) in gg["active"]


    rec = empty_records()
    rec["outcomes"]["2026-12-23"] = {"winner": 0, "first_lose": 1, "second_lose": 2}
    rec["outcomes"]["2026-12-24"] = {"winner": 1, "first_lose": 0, "second_lose": 2}
    st = compute_streaks(rec, today="2026-12-24")
    assert [(s["current"], s["best"]) for s in st] == [(1, 1), (0, 1), (2, 2)], st
    assert [(s["win_current"], s["win_best"]) for s in st] == [(0, 1), (1, 1), (0, 0)], st
    set_manual_streak(rec, 2, best=22, today="2026-12-24")
    assert compute_streaks(rec, today="2026-12-24")[2]["best"] == 22
    set_manual_streak(rec, 0, current=3, best=5, today="2026-12-24", win=True)
    st2 = compute_streaks(rec, today="2026-12-24")
    assert (st2[0]["win_current"], st2[0]["win_best"]) == (3, 5), st2

    assert net.unseal(net.derive_key("ABCD2345"), net.seal(net.derive_key("ABCD2345"), {"a": 1})) == {"a": 1}
    inv = net.make_invite("1.tcp.vip.cpolar.cn:20779", "ABCD2345")
    assert net.parse_invite("【下午茶】" + inv) == ("1.tcp.vip.cpolar.cn:20779", "ABCD2345")
    assert net.CPOLAR_ADDR_RE.search('Tunnel established at tcp://39.tcp.cpolar.xyz:13324').group(1) == "39.tcp.cpolar.xyz:13324"
    atomic_write_json(os.path.join(DATA_DIR, ".selftest.json"), rec)
    assert load_json(os.path.join(DATA_DIR, ".selftest.json"), empty_records())["outcomes"]["2026-12-23"]["winner"] == 0
    os.remove(os.path.join(DATA_DIR, ".selftest.json"))
    print("SELFTEST OK", "DATA_DIR=" + DATA_DIR)


def _test_skin_animation(stage):
    # 骰盅遮挡与亮牌切换：按时间采样，检查点数和回调只交付一次。
    cup = stage.cup.toImage()
    assert not cup.isNull() and cup.width() == cup.height()
    assert stage.tray.width() == 2 * stage.tray.height()
    assert stage.tray.toImage().pixelColor(0, 0).alpha() == 0
    assert cup.pixelColor(0, 0).alpha() == 0
    assert cup.pixelColor(cup.width() // 2, cup.height() // 2).alpha() > 250
    assert stage.dice_atlas.width() == 800 and stage.dice_atlas.height() == 960
    stage.resize(405, 273)
    faces = [4, 1, 6, 3, 2]
    for opaque in (False, True):
        stage.opaque = opaque
        results = []
        stage.start(faces, results.append)
        stage.timer.stop()
        for elapsed in (.25, .68, stage.SHAKE + .21, stage.SHAKE + stage.REVEAL + .05):
            stage.started_at = time.monotonic() - elapsed
            stage.step()
            assert not stage.grab().isNull()
            if elapsed < stage.SHAKE:
                assert stage.phase == "shaking" and not results
        stage.step()
        assert results == [faces] and stage.dice_values == faces
        stage.start(faces, results.append)
        stage.cancel()
        stage.step()
        assert results == [faces]


def run_uitest():
    app = QApplication(sys.argv)
    w = MainWindow()
    # 两套皮肤都要在打包后可用。直接测试选择卡片，不改用户配置。
    original = w.skin
    picker = SkinDialog(w, w.skin.key)
    cards = picker.findChildren(QToolButton)
    assert len(cards) == len(SKINS)
    for key, card in zip(SKINS, cards):
        assert card.accessibleName() == SKINS[key] and not card.icon().isNull()
        card.click()
        assert picker.selected == key
        w._apply_skin(original if key == original.key else SkinArt(key))
        colors = THEMES[key]
        assert w.grab().toImage().pixelColor(0, 0) == QColor(colors["canvas"])
        assert picker.grab().toImage().pixelColor(0, 0) == QColor(colors["canvas"])
        assert w.btn_join.palette().buttonText().color() == QColor(colors["accent"])
        _test_skin_animation(w.dice_stage)
    picker.deleteLater()
    w._apply_skin(original)
    w.reset_my_dice()
    w.render_calendar()
    w.render_history()
    w.render_streaks()
    w.update_online_bar()
    w.render_round_strip()
    assert "连胜" in w.streak_box.itemAt(0).widget().findChildren(QLabel)[1].text()
    w.show()
    app.processEvents()
    assert w.btn_create.isVisible() and w.skin_button.isVisible() and not w.roll_btn.isVisible()
    for i in (2, 3, 0):
        w.nav[i].click()
        app.processEvents()
        assert w.pages.currentIndex() == i
    assert not w.streak_card.isVisible()

    # 模拟一局进行中：三人局、已摇两人、有人喊过
    class _StubHost:
        public_addr = "127.0.0.1:1234"
        code = "ABCD2345"

        def peer_count(self):
            return 2

        def broadcast(self, obj):
            pass

        def stop(self):
            pass

    w.host = _StubHost()
    w.claimed = {0, 1, 2}
    w.my_slot = 0
    w._apply_new_game()
    w._roll_order(0)
    for s in (1, 2):
        w.handle_peer_event({"t": "order_roll", "round_id": w.round_id}, s)
    w.refresh_all()
    boxes = [b for b in w.findChildren(QMessageBox) if b.isVisible()]
    assert len(boxes) == 1 and w.cur_turn() == w.game["order"][0]
    boxes[0].accept()
    w._apply_new_game([1, 2, 0])
    w.my_dice, w.my_salt = [6]*5, "test"
    w.round["commits"] = {s: rules.make_commit(s, [6]*5, "test") for s in range(3)}
    w._apply_call(1, (4, 2))
    w.update_online_bar()
    assert w.btn_jump.isVisible() and not w.btn_double.isVisible()
    assert w._open_modes(1) == () and w._open_modes(2) == ("normal",)
    w._apply_call(2, (4, 3))
    w.update_online_bar()
    assert w.btn_double.isVisible() and not w.btn_jump.isVisible()
    QTimer.singleShot(0, lambda: QApplication.activeModalWidget().defaultButton().click())
    w.btn_double.click()
    assert not w.round["awaiting_reveal"]
    QTimer.singleShot(0, lambda: next(b for b in QApplication.activeModalWidget().buttons()
                                     if b.text() == "确认双开").click())
    w.btn_double.click()
    for s in (1, 2):
        w._accept_reveal(s, [6]*5, "test")
    assert w.game["scores"] == {0: 0, 1: 1, 2: 1} and len(w.round_log[0]["checks"]) == 2
    w._apply_new_game([0, 1, 2])
    w.refresh_all()
    rules.set_order(w.game, [0, 1, 2])
    w.round = rules.new_round(w.game)
    w.round["call_history"] = []
    w.round["commits"] = {0: "a" * 64, 1: "b" * 64}
    w.my_slot = 0
    w._apply_call(0, (4, 5))
    assert not w._can_act(1)
    w.update_online_bar()
    app.processEvents()
    assert w.roll_btn.isVisible() and w.btn_call.isVisible()
    w.nav[1].click()
    assert w.call_steps.isVisible() and not w.chat_card.isVisible()
    w.nav[0].click()
    assert w.cur_turn() == 1, w.cur_turn()
    assert w.flow_now.main.text() == w.names[1]
    assert w.names[2] in w.flow_next.main.text()
    assert "4 个 5" in w.flow_prev.main.text()
    badges = {b.name.text(): b.state.text() for b in w.roll_badges if not b.isHidden()}
    assert badges.get(w.names[0] + "（我）") == "已摇", badges
    assert badges.get(w.names[2]) == "未摇", badges

    w.round_log = [{"no": 1, "phase": "三人局", "calls": [{"slot": 0, "count": 4, "face": 5}],
                    "final_call": {"count": 4, "face": 5}, "opener_slot": 1,
                    "dice": {"0": [4, 1, 6, 3, 2], "1": [2, 2, 4, 4, 6], "2": [3, 3, 3, 5, 6]},
                    "detail": "实际 4 个 5 + 1 个 1（万能）= 5 个", "summary": "成立，开骰方输",
                    "loser_slot": 1, "scores_before": {"0": 0, "1": 0, "2": 0},
                    "scores_after": {"0": 0, "1": 1, "2": 0}, "event": None, "next_first": 1}]
    w.render_round_strip()
    # 页内详情：点开 → 再点收起，全程不弹窗
    w.show_round_detail(w.round_log[0], 1)
    assert not w.round_detail.isHidden() and w.selected_round_no == 1
    assert "第 1 局" in w.round_detail.title.text()
    w.show_round_detail(w.round_log[0], 1)
    assert w.round_detail.isHidden() and w.selected_round_no is None

    # 淘汰场景：轮次不能指向已淘汰的人
    w.game["scores"][1] = rules.LOSE_LIMIT - 1
    v, ev = rules.settle_round(w.game, {"count": 9, "face": 5, "caller_slot": 1},
                               {"0": [2] * 5, "1": [3] * 5, "2": [4] * 5}, 2)
    assert ev == "eliminated"
    w.round = rules.new_round(w.game)
    w.round["call_history"] = []
    w.update_online_bar()
    assert w.cur_turn() in w.game["active"], (w.cur_turn(), w.game["active"])
    assert w.cur_turn() != 1
    for b in w.roll_badges:
        if not b.isHidden():
            assert "（我）" not in b.name.text() or b.name.text().startswith(w.names[w.my_slot])

    # 三人确认、重复点击、旧消息、出局观战、单挑两人确认。
    w._apply_new_game([2, 1, 0])
    w._apply_scores({0: 0, 1: 3, 2: 0})
    for count in (3, 2):
        w._apply_call(1, (4, 5))
        w.my_dice, w.my_salt = [2] * 5, "test"
        w.round["commits"] = {i: rules.make_commit(i, [2]*5, "test") for i in range(3)}
        old_id = w.round_id
        w._begin_reveal(0)
        w._accept_reveal(1, [2]*5, "test")
        w._accept_reveal(2, [2]*5, "test")
        assert w._result_dialog.isVisible() and not w.roll_btn.isEnabled()
        dialog = w._result_dialog
        w._update_result()
        assert dialog is w._result_dialog
        w.start_roll()
        assert w.dice_stage.phase == "idle"
        w.handle_peer_event({"t":"commit", "commit":"a"*64, "round_id":old_id}, 2)
        assert not w.round["commits"]
        dialog.action.click()
        w.next_round()
        assert w.round["confirmed"] == {0} and not dialog.action.isEnabled()
        w._confirm_next(2, old_id - 1)
        w._confirm_next(1, old_id)
        assert len(w.round["confirmed"]) == count - 1 and w.round_id == old_id
        if count == 2:
            w.my_slot = 1
            w._update_result(reopen=True)
            assert w._result_dialog.action.text() == "继续观战"
            w.my_slot = 0
        w.handle_peer_event({"t":"next_round", "round_id":old_id}, 2)
        assert w.round_id == old_id + 1 and w.roll_btn.isEnabled()
        assert not w._result_dialog and not w.round["commits"]
    assert w.cur_turn() == 0 and w.game["phase"] == "duel"
    w.on_peer_left(2)
    assert 2 not in w.claimed and not w._all_committed()

    w.game = rules.new_game([0, 1], best_of=3)
    w.round = rules.new_round(w.game)
    w.update_online_bar()
    assert not w.turn_timer.isActive() and w.score_labels[2][0].parentWidget().isHidden()
    w.round["commits"] = {0: "a"*64, 1: "b"*64}
    w.update_online_bar()
    deadline = w._turn_deadline
    w.update_online_bar()
    assert w.turn_timer.isActive() and w._turn_deadline == deadline
    reminders = []
    w._remind_turn = lambda: reminders.append(w.cur_turn())
    w._turn_deadline = time.monotonic() - 1
    w._tick_turn()
    w.update_online_bar()
    assert reminders == [0] and w.btn_call.isEnabled()
    w._apply_call(0, (3, 4))
    w.update_online_bar()
    assert w.turn_timer.isActive() and w.cur_turn() == 1
    w._turn_deadline = time.monotonic() - 1
    w._tick_turn()
    assert reminders == [0]
    dlg = CenteredDialog(w, "测试弹窗")
    dlg.show()
    app.processEvents()
    dlg.close()
    w.close()
    print("UI_TEST_OK")


def run_nettest():
    from PySide6.QtNetwork import QHostAddress
    app = QApplication(sys.argv)
    # 按实际网络事件等待，避免固定次数轮询在数据到达前结束。
    def wait_for(condition, label):
        deadline = time.monotonic() + 3
        while not condition():
            if time.monotonic() >= deadline:
                raise AssertionError(f"等待{label}超时")
            app.processEvents()
            time.sleep(.005)

    host = net.RoomHost(host_slot=0)
    assert host.server.listen(QHostAddress.LocalHost, 0)
    host.running = True
    invite = net.make_invite("127.0.0.1:%d" % host.server.serverPort(), host.code)
    assert net.parse_invite(invite)[1] == host.code
    events = []
    host.peer_event.connect(lambda obj, slot: events.append((obj, slot)))
    host.peer_joined.connect(lambda slot: events.append(({"t": "joined"}, slot)))
    g1, g2 = net.RoomGuest(), net.RoomGuest()
    syncs = []
    g1.message_from_host.connect(lambda obj: syncs.append(obj))
    g1.join(invite, 1)
    g2.join(invite, 2)
    wait_for(lambda: host.peer_count() == 2, "两名玩家加入")
    assert sorted(slot for o, slot in events if o.get("t") == "joined") == [1, 2], events
    assert host.peer_count() == 2
    bad = net.RoomGuest()
    disconnected = []
    bad.lost.connect(lambda: disconnected.append(True))
    bad.join(net.make_invite("127.0.0.1:%d" % host.server.serverPort(), "ZZZZZZZZ"), 1)
    wait_for(lambda: disconnected, "错误邀请码断开")
    assert host.peer_count() == 2
    host.broadcast({"t": "sync", "chat_log": [{"slot": 1, "time": "10:00", "text": "hi"}]})
    wait_for(lambda: syncs, "房主广播")
    assert syncs and syncs[0]["chat_log"][0]["text"] == "hi", syncs
    g2.send({"t": "chat", "msg": {"slot": 2, "time": "10:01", "text": "hello"}})
    wait_for(lambda: any(o.get("t") == "chat" for o, _ in events), "玩家聊天")
    assert any(o.get("t") == "chat" and o["msg"]["text"] == "hello" for o, _ in events), events
    host.stop()
    g1.close()
    g2.close()
    bad.close()
    print("NET_TEST_OK")


def main():
    if "--selftest" in sys.argv:
        run_selftest()
        return
    if "--uitest" in sys.argv:
        run_uitest()
        return
    if "--nettest" in sys.argv:
        run_nettest()
        return
    app = QApplication(sys.argv)
    app.setFont(QFont(FONT, 10))
    w = MainWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
