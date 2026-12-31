# -*- coding: utf-8 -*-
"""下午茶小程序 - 规则引擎与赛制（第五版定稿：1 点双轨数量增减）

出牌顺序：每把各摇一颗，大点先喊，同点随机排序。
叫法（1 点双轨）：
  三人阶段：每人 5 个骰子（共 15），起手最少「4 个 2~6」，1 当万能；
  单挑阶段：每人 5 个骰子（共 10），起手最少「3 个 2~6」，1 当万能；

  1 还没被喊过（1 当万能）：
    - 常规点数按数量→点数递增，如 4 个 2 → 4 个 3 → 5 个 2 …；
    - 要喊 1 点，数量 = 上家数量 - 1（起手为 起手数 - 1）：
      上家 4 个 2 → 3 个 1；上家 5 个 2 → 4 个 1；上家 6 个 2 → 5 个 1 …
  1 一旦被喊过（本局 1 只算 1，不再万能，此后所有点数都按纯点数计）：
    - 要回喊 1 点，数量 >= 上家数量 + 1（往上加一个，可继续往上加）：
      上家 4 个 2 → 5 个 1；上家 3 个 1 → 4 个 1 / 5 个 1 …
    - 常规点数按 (数量, 点数) 递增（1 视为最小点数），可同数量换更大纯点数：
      3 个 1 → 4 个 2（纯 2）；4 个 1 → 4 个 2（纯 2）；4 个 2 → 4 个 3 …
赛制：三人 0:0:0 起，每小局输家 +1 分；下一局由上一局输家先喊。
      先到 5 分者「先输」淘汰，下一局由被淘汰者顺序后面的人先喊；
      剩下两人继承比分单挑，先到 5 分者「后输」，另一人「赢」。
顺子（开骰亮牌后判定，喊骰阶段不提示）：
  1 未喊（1 当万能）：非 1 数字互不重复且为「4 个非 1 + 至少 1 个 1」或「5 个非 1（23456）」；
  1 已喊（1 只算 1）：只有 1,2,3,4,5 或 2,3,4,5,6。
  顺子玩家所有牌计 0，统计点数只数非顺子玩家的骰子；
  开骰者与叫骰者都是顺子时「顺开顺死」，主动点开的人输。
豹子（开骰亮牌后判定）：按 6 个豹子点数计；
  1 未喊：非 1 数字全相同即可，任意颗 1 都能补成豹子，五个 1 按当前喊的点数当任意豹子；
  1 已喊：只有 5 颗全同才算豹子。
  豹子里的 1 还会额外给其他点数当万能；豹开豹按点数正常判。
隐私：摇完只提交点数哈希承诺，开骰时才公开明文并校验。
"""

import hashlib
import secrets

DICE_PER_PLAYER = 5
LOSE_LIMIT = 5
ALL_SLOTS = (0, 1, 2)


def normal_order(order, seats=ALL_SLOTS):
    """顺序必须恰好覆盖本房间的座位。"""
    try:
        vals = [int(x) for x in order]
    except (TypeError, ValueError):
        return None
    if sorted(vals) == sorted(seats):
        return vals
    return None


def roll_dice(count=DICE_PER_PLAYER):
    return [secrets.randbelow(6) + 1 for _ in range(count)]


def start_count(active):
    """起手最少叫几个：三人 4 个，两人单挑 3 个。"""
    return 4 if len(active) >= 3 else 3


def total_dice(active):
    return DICE_PER_PLAYER * len(active)


def call_rank(call):
    """展示排序键：先按数量、再按点数（1 排在最前）。"""
    return (int(call.get("count", 0)), 0 if call.get("face") == 1 else int(call.get("face") or 0))


def normal_calls(current, active):
    """常规点数（2~6）叫法列表。1 已喊过时只按纯点数计。"""
    lo = start_count(active)
    hi = total_dice(active)
    cur = current or {}
    if cur.get("no_wild"):
        base = (int(cur.get("count", 0)), 0 if cur.get("face") == 1 else int(cur.get("face") or 0))
        return [(c, f) for c in range(lo, hi + 1) for f in range(2, 7)
                if (c, f) > base]
    base = (0, 1) if current is None else (int(cur["count"]), int(cur["face"]))
    return [(c, f) for c in range(lo, hi + 1) for f in range(2, 7) if (c, f) > base]


def ones_options(current, active):
    """可喊的 1 点叫法列表。

    1 未喊过：数量 = 上家数量 - 1（起手 lo - 1），只此一个档；
    1 已喊过：最低数量 = 上家数量 + 1，可继续往上加。
    """
    hi = total_dice(active)
    cur = current or {}
    if cur.get("no_wild"):
        c0 = int(cur.get("count", 0))
        return [(c, 1) for c in range(max(1, c0 + 1), hi + 1)]
    lo = start_count(active)
    c0 = int(cur.get("count", lo)) if current else lo
    c = c0 - 1
    return [(c, 1)] if 1 <= c <= hi else []


def all_calls(current, active):
    """当前所有合法下一手，按展示序排列（界面下拉框用）。"""
    items = normal_calls(current, active) + ones_options(current, active)
    return sorted(set(items), key=lambda cf: call_rank({"count": cf[0], "face": cf[1]}))


def ones_call(current, active):
    """取得最小可压的 1 点叫法（兼容旧接口）。"""
    opts = ones_options(current, active)
    return opts[0] if opts else None


def ones_label(active):
    """1 点提示文案。"""
    return "压 %d 个 1" % (start_count(active) - 1)


def is_legal_call(current, count, face, active):
    if face == 1:
        return (count, 1) in ones_options(current, active)
    return (count, face) in normal_calls(current, active)


def call_text(call):
    if not call:
        return "尚未开喊"
    txt = "%d 个 %d" % (call["count"], call["face"])
    if call["face"] == 1 and call.get("no_wild"):
        txt += "（只算 1）"
    elif call.get("no_wild") and call["face"] != 1:
        txt += "（纯点数）"
    return txt


def make_commit(slot, dice, salt):
    raw = "%s|%s|%s" % (salt, ",".join(str(x) for x in dice), slot)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def verify_commit(commit, slot, dice, salt):
    if not isinstance(commit, str) or not commit.isascii() or not isinstance(salt, str):
        return False
    if not (isinstance(dice, list) and len(dice) == DICE_PER_PLAYER
            and all(type(x) is int and 1 <= x <= 6 for x in dice)):
        return False
    return secrets.compare_digest(commit, make_commit(slot, dice, salt))


def is_straight(dice, no_wild):
    """判断一手 5 颗骰子是否为顺子。

    no_wild=False（1 未喊，1 当万能）：
      非 1 数字互不重复，且满足「4 个非 1 + 至少 1 个 1」或「5 个非 1（只可能是 2,3,4,5,6）」。
    no_wild=True（1 已喊，1 只算 1、不万能）：
      只有 1,2,3,4,5 或 2,3,4,5,6 两种。
    """
    if not isinstance(dice, (list, tuple)) or len(dice) != DICE_PER_PLAYER:
        return False
    try:
        vals = [int(x) for x in dice]
    except (TypeError, ValueError):
        return False
    if any(x < 1 or x > 6 for x in vals):
        return False
    if no_wild:
        return sorted(vals) in ([1, 2, 3, 4, 5], [2, 3, 4, 5, 6])
    non_ones = [x for x in vals if x != 1]
    ones = len(vals) - len(non_ones)
    if len(set(non_ones)) != len(non_ones):
        return False
    if len(non_ones) == 4:
        return ones >= 1
    if len(non_ones) == 5:
        return True  # 5 个互不重复的非 1 数字只可能是 2,3,4,5,6
    return False


def is_baozi(dice, no_wild, face=None):
    """判断一手 5 颗骰子是否为豹子，返回豹子点数（否则 None）。

    no_wild=True（1 已喊，1 只算 1）：只有 5 颗全同才算豹子 X。
    no_wild=False（1 当万能）：非 1 数字全相同时任意颗 1 都能补成豹子 X；
      五颗全是 1 时按当前喊的点数 face 当任意豹子（face 缺省时返回 1）。
    """
    if not isinstance(dice, (list, tuple)) or len(dice) != DICE_PER_PLAYER:
        return None
    try:
        vals = [int(x) for x in dice]
    except (TypeError, ValueError):
        return None
    if any(x < 1 or x > 6 for x in vals):
        return None
    if no_wild:
        return vals[0] if len(set(vals)) == 1 else None
    non_ones = [x for x in vals if x != 1]
    if not non_ones:
        return int(face) if face is not None else 1
    if len(set(non_ones)) == 1:
        return non_ones[0]
    return None


def verify_call(call, all_dice):
    """开骰判定：顺子计 0；豹子按 6 个豹子点数计（其中 1 额外当万能）；
    1 点被喊出后不再万能；其余情况 1 万能。
    """
    no_wild = bool(call.get("no_wild")) or call["face"] == 1
    face = int(call["face"])
    straights, baozis = [], []
    baozi_faces = {}
    face_n = ones_n = 0
    for slot, dice in all_dice.items():
        if not isinstance(dice, (list, tuple)):
            continue
        if is_straight(dice, no_wild):
            straights.append(int(slot))
            continue
        bz = is_baozi(dice, no_wild, face)
        if bz is not None:
            baozis.append(int(slot))
            baozi_faces[str(slot)] = bz
            if face == bz:
                face_n += 6
            elif not no_wild:
                # 仅 1 未喊时，豹子里的 1 才额外给其他点数当万能
                ones_n += sum(1 for d in dice if d == 1)
        elif no_wild:
            face_n += sum(1 for d in dice if d == face)
        else:
            face_n += sum(1 for d in dice if d == face)
            ones_n += sum(1 for d in dice if d == 1)
    actual = face_n + ones_n
    if face == 1:
        detail = "1 点只算 1：实际 %d 个 1" % actual
    elif no_wild:
        detail = "1 点已喊（不算万能）：实际 %d 个纯 %d" % (actual, face)
    else:
        detail = "实际 %d 个 %d + %d 个 1（万能）= %d 个" % (face_n, face, ones_n, actual)
    if straights:
        detail = "顺子玩家的牌全部计 0；" + detail
    if baozis:
        detail = ("豹子按 6 个计（1 未喊，豹子里的 1 也额外给其他点数当万能）；" if not no_wild
                  else "豹子按 6 个计（1 已喊，只算 1）；") + detail
    ok = actual >= call["count"]
    return {
        "ok": ok,
        "actual": actual,
        "no_wild": no_wild,
        "straights": straights,
        "baozis": baozis,
        "baozi_faces": baozi_faces,
        "detail": detail,
        "summary": "成立，开骰方输" if ok else "喊爆了，叫骰方输",
    }


def series_label(best_of):
    return {3: "3 局 2 胜", 5: "5 局 3 胜"}[best_of]


def new_game(order=None, best_of=0, host_slot=0):
    """best_of 为 0 时是三人淘汰赛，3/5 时按双人胜局数计分。"""
    if best_of not in (0, 3, 5):
        raise ValueError("不支持的赛制")
    seats = list(ALL_SLOTS)
    if best_of:
        seats = [host_slot, next(s for s in ALL_SLOTS if s != host_slot)]
    o = normal_order(order, seats) if order is not None else seats
    if not o:
        raise ValueError("出牌顺序与房间人数不符")
    return {
        "best_of": best_of,
        "scores": {s: 0 for s in o},
        "active": list(o),
        "order": list(o),
        "order_set": order is not None,
        "order_rolls": {},
        "phase": "series" if best_of else "three",
        "outcome": None,
        "round_no": 0,
        "turn_slot": o[0],
    }


def roll_order(state, slot):
    """由房主端生成公开点数，每个座位每把仅一次。同点随机打破平局。"""
    rolls = state["order_rolls"]
    if state["order_set"] or slot not in state["order"] or slot in rolls:
        return False
    rolls[slot] = roll_dice(1)[0]
    if len(rolls) == len(state["order"]):
        order = list(state["order"])
        secrets.SystemRandom().shuffle(order)
        set_order(state, sorted(order, key=rolls.get, reverse=True))
    return True


def set_order(state, order):
    o = normal_order(order, state["order"])
    if o is None:
        return False
    if state["round_no"] > 0 or state["phase"] not in ("three", "series") or state.get("current_call"):
        return False
    state["order"] = list(o)
    state["active"] = list(o)
    state["order_set"] = True
    state["turn_slot"] = o[0]
    return True


def finish_series(state, winner):
    loser = next(s for s in state["order"] if s != winner)
    state["outcome"] = {"best_of": state["best_of"], "winner": winner, "loser": loser,
                        "result": [state["scores"][winner], state["scores"][loser]]}
    state["phase"] = "done"
    state["turn_slot"] = None


def set_scores(state, new_scores):
    """房主手动修正比分；返回 (ok, message)。

    不复活已淘汰者；若修正后有人在场上达到 LOSE_LIMIT，按赛制推进淘汰/结束。
    """
    try:
        vals = {s: int(new_scores[s]) for s in state["order"]}
    except (KeyError, TypeError, ValueError):
        return False, "比分格式不对"
    if state.get("best_of"):
        target = state["best_of"] // 2 + 1
        if any(v < 0 or v > target for v in vals.values()) or min(vals.values()) == target:
            return False, "胜局数应在 0～%d 之间，且不能同时获胜" % target
        state["scores"] = vals
        if target in vals.values():
            finish_series(state, max(vals, key=vals.get))
        return True, ""
    active = [s for s in (state.get("active") or list(ALL_SLOTS)) if s in ALL_SLOTS]
    if any(not 0 <= vals[s] <= LOSE_LIMIT for s in active):
        return False, "在场玩家的比分需在 0~%d 之间" % LOSE_LIMIT
    if state.get("phase") != "done":
        over = [s for s in active if vals[s] >= LOSE_LIMIT]
        if len(over) > 1:
            return False, "不能同时让两人达到 %d 分，请逐个修正" % LOSE_LIMIT
        if len(active) == 3 and over:
            loser = over[0]
            state["outcome"] = {"first_lose": loser}
            state["active"] = [s for s in active if s != loser]
            state["phase"] = "duel"
            state["turn_slot"] = next_in_order(state, loser)
        elif len(active) == 2 and over:
            loser = over[0]
            winner = [s for s in active if s != loser][0]
            if not isinstance(state.get("outcome"), dict):
                state["outcome"] = {}
            state["outcome"]["second_lose"] = loser
            state["outcome"]["winner"] = winner
            state["phase"] = "done"
            state["turn_slot"] = None
        for s in ALL_SLOTS:
            if s not in active:
                vals[s] = state["scores"][s]  # 双开可能从 4 分直接到 6 分
    state["scores"] = vals
    if state["phase"] != "done":
        state["turn_slot"] = effective_turn(state)
    return True, ""


def next_in_order(state, slot):
    """按确认顺序取 slot 之后仍在场的人。"""
    active = state["active"]
    order = state.get("order") or list(ALL_SLOTS)
    if slot not in order:
        return active[0] if active else None
    pos = order.index(slot)
    for step in range(1, len(order) + 1):
        cand = order[(pos + step) % len(order)]
        if cand in active and cand != slot:
            return cand
    return None


def effective_turn(state):
    """当前该谁行动；turn_slot 缺失或已不在场时按顺序兜底。

    注意不能写成 `state.get("turn_slot") or ...`：turn_slot 为 0 时 0 是假值，
    会错误回退到顺序第一位（可能已被淘汰），导致在场的人全都喊不了。
    """
    active = state.get("active") or []
    if not active:
        return None
    turn = state.get("turn_slot")
    if turn is not None and turn in active:
        return turn
    order = state.get("order") or list(ALL_SLOTS)
    for s in order:
        if s in active:
            return s
    return active[0]


def new_round(state):
    """清空一局的点数承诺与叫法，进入下一局；先喊的人由 settle_round 指定。"""
    # 每小局重新起手：1 点万能恢复，不能继承上一局的叫法与 no_wild 状态
    state["current_call"] = None
    state["caller_slot"] = None
    return {
        "commits": {},
        "current_call": None,
        "caller_slot": None,
        "turn_slot": effective_turn(state),
        "verify": None,
        "pending_reveals": {},
        "awaiting_reveal": False,
    }


def apply_call(state, call, slot):
    """记录一次合法叫法，按确认顺序轮到下一位。"""
    c, f = call
    prev = state.get("current_call") or {}
    no_wild = bool(prev.get("no_wild")) or f == 1
    state["current_call"] = {
        "count": c,
        "face": f,
        "no_wild": no_wild,
    }
    state["caller_slot"] = slot
    state["verify"] = None
    nxt = next_in_order(state, slot)
    state["turn_slot"] = nxt if nxt is not None else effective_turn(state)
    return state


def open_modes(state, history, slot):
    """跳开跨过当前行动者，只开最新一手。双开按叫骰先后取最近两手。"""
    if not history or slot not in state["active"] or state["phase"] == "done":
        return ()
    caller = history[-1]["slot"]
    turn = effective_turn(state)
    if caller == slot or caller not in state["active"] or next_in_order(state, caller) != turn:
        return ()
    if turn != slot:
        return ("jump",) if len(state["active"]) == 3 else ()
    if (len(state["active"]) == 3 and len(history) >= 2
            and {history[-2]["slot"], caller, slot} == set(state["active"])):
        return ("normal", "double")
    return ("normal",)


def judge_call(call, all_dice, opener_slot):
    v = verify_call(call, all_dice)
    straights = v.get("straights") or []
    caller = call["caller_slot"]
    # 顺开顺死：开骰者与叫骰者都是顺子，不再比点数，主动点开的人输
    straight_duel = opener_slot in straights and caller in straights
    if straight_duel:
        loser = opener_slot
        v["summary"] = "顺开顺死，开骰方输"
    else:
        loser = opener_slot if v["ok"] else caller
    v["straight_duel"] = straight_duel
    v["opener_slot"] = opener_slot
    v["caller_slot"] = caller
    v["loser_slot"] = loser
    v["call"] = dict(call)
    return v


def settle_round(state, call, all_dice, opener_slot, previous=None):
    """按叫骰先后独立判定，两手共用一次亮牌和一个局号。"""
    calls = [previous, call] if previous else [call]
    checks = [judge_call(c, all_dice, opener_slot) for c in calls]
    v = dict(checks[-1])
    if previous:
        v["checks"] = checks
        v["summary"] = "双开，分别计分"
        # 两手可能适用不同的万能规则，牌型按各手展示。
        v.update(straights=[], baozis=[], baozi_faces={}, straight_duel=False)
    v["dice"] = {str(k): list(val) for k, val in all_dice.items()}
    v["scores_before"] = {str(k): val for k, val in state["scores"].items()}

    for check in checks:
        scoring = check["loser_slot"]
        if state.get("best_of"):
            scoring = next(s for s in state["active"] if s != scoring)
            v["winner_slot"] = scoring
        state["scores"][scoring] += 1
    v["scores_after"] = {str(k): val for k, val in state["scores"].items()}
    state["round_no"] += 1
    state["verify"] = v
    state["current_call"] = call
    state["caller_slot"] = call["caller_slot"]

    event = None
    loser = v["loser_slot"]
    if state.get("best_of"):
        if state["scores"][scoring] >= state["best_of"] // 2 + 1:
            finish_series(state, scoring)
            v["next_first"] = None
            return v, "game_over"
        state["turn_slot"] = v["next_first"] = loser
        return v, None
    # 同一人可连输两分，但只能淘汰一次。两人同时到线按叫骰先后确定名次。
    eliminated = list(dict.fromkeys(c["loser_slot"] for c in checks
                                    if state["scores"][c["loser_slot"]] >= LOSE_LIMIT))
    for loser in eliminated:
        v["loser_slot"] = loser
        active = state["active"]
        if len(active) == 3:
            state["outcome"] = {"first_lose": loser}
            state["active"] = [s for s in active if s != loser]
            state["phase"] = "duel"
            # 淘汰后，下一局从被淘汰者顺序后面的人先喊（此时被淘汰者已不在场）
            nxt = next_in_order(state, loser)
            state["turn_slot"] = nxt
            v["next_first"] = nxt
            event = "eliminated"
        else:
            state["outcome"]["second_lose"] = loser
            state["outcome"]["winner"] = [s for s in active if s != loser][0]
            state["phase"] = "done"
            state["turn_slot"] = None
            v["next_first"] = None
            event = "game_over"
    if not eliminated:
        # 每一局从上一局输的人先喊
        state["turn_slot"] = loser
        v["next_first"] = loser
    return v, event
