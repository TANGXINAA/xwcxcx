# -*- coding: utf-8 -*-
"""下午茶小程序 - 联机层：房间码鉴权、AES-GCM 加密、房主权威同步、cpolar 隧道。"""

import base64
import hashlib
import json
import os
import re
import secrets
import struct
import subprocess
import sys
import threading
import time

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QHostAddress, QTcpServer, QTcpSocket
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

APP_VER = "14"
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
CODE_LEN = 8
HEADER = struct.Struct(">I")
MAX_FRAME = 1 << 20
CPOLAR_ADDR_RE = re.compile(
    r"Tunnel established at\s+(?:tcp://)?([A-Za-z0-9.-]+:\d+)", re.I
)
CPOLAR_PUBLIC_RE = re.compile(
    r'"PublicUrl"\s*:\s*"(?:tcp://)?([A-Za-z0-9.-]+:\d+)"', re.I
)


def gen_code():
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LEN))


def derive_key(code):
    return hashlib.sha256(("teacup-v3:" + code).encode("utf-8")).digest()


def seal(key, obj):
    data = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    nonce = secrets.token_bytes(12)
    return nonce + AESGCM(key).encrypt(nonce, data, None)


def unseal(key, payload):
    if len(payload) < 29:
        raise ValueError("short frame")
    nonce, ct = payload[:12], payload[12:]
    return json.loads(AESGCM(key).decrypt(nonce, ct, None).decode("utf-8"))


def make_invite(host, code):
    raw = json.dumps({"h": host, "c": code}, separators=(",", ":")).encode("ascii")
    return "TEA:" + base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def parse_invite(text):
    m = re.search(r"TEA:([A-Za-z0-9_\-]+)", text or "")
    if not m:
        raise ValueError("没有找到邀请码，请复制群里那条完整的邀请消息")
    raw = m.group(1)
    raw += "=" * (-len(raw) % 4)
    try:
        obj = json.loads(base64.urlsafe_b64decode(raw.encode("ascii")).decode("utf-8"))
    except Exception:
        raise ValueError("邀请码已损坏，请重新复制")
    host, code = obj.get("h"), obj.get("c")
    if not isinstance(host, str) or ":" not in host or not isinstance(code, str) or len(code) < 4:
        raise ValueError("邀请码格式不正确")
    return host, code


def find_cpolar_exe():
    if getattr(sys, "frozen", False):
        p = os.path.join(getattr(sys, "_MEIPASS", ""), "cpolar.exe")
        if os.path.isfile(p):
            return p
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "cpolar.exe")


class PeerLink(QObject):
    ready = Signal(object)
    lost = Signal()

    def __init__(self, sock, key, parent=None):
        super().__init__(parent)
        self.sock = sock
        self.key = key
        self.buf = bytearray()
        self.authed = False
        self.slot = None
        self.sock.readyRead.connect(self._on_ready)
        self.sock.disconnected.connect(self.lost)

    def send(self, obj):
        if self.sock.state() != QTcpSocket.ConnectedState:
            return False
        try:
            payload = seal(self.key, obj)
        except Exception:
            return False
        self.sock.write(HEADER.pack(len(payload)) + payload)
        return True

    def _on_ready(self):
        self.buf += bytes(self.sock.readAll())
        while len(self.buf) >= 4:
            n = HEADER.unpack_from(self.buf, 0)[0]
            if n <= 0 or n > MAX_FRAME:
                self.close()
                return
            if len(self.buf) < 4 + n:
                return
            payload = bytes(self.buf[4:4 + n])
            del self.buf[:4 + n]
            try:
                obj = unseal(self.key, payload)
            except Exception:
                self.close()
                return
            self.ready.emit(obj)

    def close(self):
        try:
            self.sock.close()
        except Exception:
            pass


class RoomHost(QObject):
    invite_ready = Signal(str)
    status = Signal(str)
    peer_joined = Signal(int)
    peer_left = Signal(int)
    peer_event = Signal(object, int)
    failed = Signal(str)
    tunnel_lost = Signal(str)

    def __init__(self, host_slot=0, parent=None, seats=(0, 1, 2)):
        super().__init__(parent)
        self.host_slot = host_slot
        self.seats = tuple(seats)
        self.server = QTcpServer(self)
        self.server.newConnection.connect(self._accept)
        self.links = {}
        self.code = gen_code()
        self.key = derive_key(self.code)
        self.cpolar_proc = None
        self.running = False
        self.local_port = 0
        self.public_addr = ""

    def start(self, token, data_dir):
        if not token:
            self.failed.emit("还没有填写 cpolar token，请先配置一次")
            return False
        if not self.server.listen(QHostAddress.LocalHost, 0):
            self.failed.emit("无法在本机开启房间端口")
            return False
        self.local_port = self.server.serverPort()
        self.running = True
        self.status.emit("正在启动 cpolar 隧道…")
        self._launch_tunnel(self.local_port, token, data_dir)
        return True

    def _launch_tunnel(self, local_port, token, data_dir):
        exe = find_cpolar_exe()
        if not os.path.isfile(exe):
            self.failed.emit("缺少 cpolar 客户端文件")
            return
        cfg = os.path.join(data_dir, "cpolar.yml")
        try:
            if not os.path.isfile(cfg):
                with open(cfg, "w", encoding="utf-8"):
                    pass
        except OSError as e:
            self.failed.emit("无法创建 cpolar 配置文件：%s" % e)
            return
        cmd = [
            exe, "tcp", "-log", "stdout", "-config", cfg,
            "-authtoken", token, str(local_port),
        ]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        try:
            proc = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace",
                creationflags=flags, bufsize=1,
            )
        except OSError as e:
            self.failed.emit("无法启动 cpolar：%s" % e)
            return
        self.cpolar_proc = proc
        self._tunnel_ready = False
        self.public_addr = ""
        QTimer.singleShot(30000, self._check_tunnel_timeout)

        def reader():
            for line in proc.stdout:
                if not self.running:
                    return
                m = CPOLAR_ADDR_RE.search(line) or CPOLAR_PUBLIC_RE.search(line)
                if m:
                    addr = m.group(1)
                    self._tunnel_ready = True
                    if addr != self.public_addr:
                        self.public_addr = addr
                        self.invite_ready.emit(make_invite(addr, self.code))
                        self.status.emit("房间已就绪，复制邀请发群里")
                    continue
                low = line.lower()
                if ("failed to" in low or "unauthorized" in low or "error" in low) and len(line.strip()) < 200:
                    self.status.emit(line.strip()[:120])
            if self.running:
                if not self._tunnel_ready:
                    self.failed.emit("cpolar 已退出，请检查 token 是否有效或网络是否正常")
                else:
                    self.tunnel_lost.emit("cpolar 隧道已断开，请点「关闭房间」后重新创建")

        threading.Thread(target=reader, daemon=True).start()

    def _check_tunnel_timeout(self):
        if self.running and not self._tunnel_ready:
            self.failed.emit("cpolar 隧道未建立（超时），请检查 token 是否有效或网络是否正常")

    def _accept(self):
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            link = PeerLink(sock, self.key, self)
            link.ready.connect(lambda obj, l=link: self._on_msg(l, obj))
            link.lost.connect(lambda l=link: self._on_lost(l))
            self.links[sock] = link

    def _on_msg(self, link, obj):
        if not isinstance(obj, dict):
            return
        if obj.get("t") == "hello" and not link.authed:
            if obj.get("c") != self.code:
                link.send({"t": "reject", "reason": "房间码不对"})
                link.close()
                return
            if obj.get("app_ver") != APP_VER:
                link.send({"t": "reject", "reason": "版本不一致，请所有玩家使用同一版程序"})
                link.close()
                return
            used = {self.host_slot} | {l.slot for l in self.links.values() if l.authed and l.slot is not None}
            want = obj.get("slot")
            if not isinstance(want, int) or want not in self.seats or want in used:
                want = next((i for i in self.seats if i not in used), None)
            if want is None:
                link.send({"t": "reject", "reason": "房间已满，无法加入"})
                link.close()
                return
            link.slot = want
            link.authed = True
            link.send({"t": "welcome", "slot": want})
            self.peer_joined.emit(want)
            return
        if link.authed:
            self.peer_event.emit(obj, link.slot)

    def _on_lost(self, link):
        slot = link.slot
        for sock, l in list(self.links.items()):
            if l is link:
                self.links.pop(sock, None)
        if link.authed and slot is not None:
            try:
                self.peer_left.emit(slot)
            except RuntimeError:
                pass

    def broadcast(self, obj):
        for link in list(self.links.values()):
            if link.authed:
                link.send(obj)

    def send_to(self, slot, obj):
        """单播给指定 slot，用于拒绝操作时回推明确提示。"""
        for link in list(self.links.values()):
            if link.authed and link.slot == slot:
                return link.send(obj)
        return False

    def peer_count(self):
        return sum(1 for l in self.links.values() if l.authed)

    def stop(self):
        self.running = False
        for link in list(self.links.values()):
            try:
                link.lost.disconnect()
            except Exception:
                pass
            link.close()
        self.links.clear()
        self.server.close()
        if self.cpolar_proc is not None:
            try:
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                subprocess.run(
                    ["taskkill", "/PID", str(self.cpolar_proc.pid), "/T", "/F"],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    creationflags=flags, timeout=5,
                )
            except Exception:
                try:
                    self.cpolar_proc.terminate()
                except Exception:
                    pass
            self.cpolar_proc = None


class RoomGuest(QObject):
    connected_to_host = Signal()
    slot_assigned = Signal(int)
    message_from_host = Signal(object)
    notice = Signal(str)
    failed = Signal(str)
    lost = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.sock = None
        self.link = None
        self.key = None
        self.code = None

    def join(self, invite_text, slot=0):
        host, code = parse_invite(invite_text)
        h, p = host.rsplit(":", 1)
        self.code = code
        self.key = derive_key(code)
        self.close()
        self.sock = QTcpSocket(self)
        self.link = PeerLink(self.sock, self.key, self)
        self.link.ready.connect(self._on_msg)
        self.link.lost.connect(self.lost)
        self.sock.errorOccurred.connect(lambda _e: self.failed.emit("连接失败：" + self.sock.errorString()))
        self.sock.connected.connect(lambda: self.link.send(
            {"t": "hello", "c": code, "slot": slot, "app_ver": APP_VER}))
        self.sock.connectToHost(h, int(p))

    def send(self, obj):
        if self.link is not None:
            if isinstance(obj, dict):
                obj = dict(obj)
                obj["app_ver"] = APP_VER
            return self.link.send(obj)
        return False

    def _on_msg(self, obj):
        if not isinstance(obj, dict):
            return
        t = obj.get("t")
        if t == "welcome":
            if isinstance(obj.get("slot"), int):
                self.slot_assigned.emit(obj["slot"])
            self.connected_to_host.emit()
        elif t == "reject":
            self.failed.emit(obj.get("reason", "房间拒绝加入"))
            self.close()
        elif t == "sync":
            self.message_from_host.emit(obj)
        elif t == "notice":
            self.notice.emit(str(obj.get("text", "")))

    def close(self):
        if self.link is not None:
            self.link.close()
            self.link = None
        if self.sock is not None:
            self.sock.close()
            self.sock = None
