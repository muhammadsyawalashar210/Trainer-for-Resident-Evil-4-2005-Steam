"""Trainer offline untuk Resident Evil 4 (2005) Steam / Ultimate HD Edition (bio4.exe).
Signature & offset diambil dari proyek open-source nipkownix/re4_tweaks."""
import ctypes, struct, sys
import pymem, pymem.pattern, pymem.process
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QHBoxLayout
from qfluentwidgets import (FluentWindow, FluentIcon, SimpleCardWidget, BodyLabel, TitleLabel,
                            CaptionLabel, SwitchButton, SpinBox, PrimaryPushButton, setTheme, Theme)

EXE = "bio4.exe"
NOP = b"\x90" * 4
PG_SIG = rb"\xA1[\s\S]{4}\xB9\xFF\xFF\xFF\x7F\x21\x48[\s\S]\xA1"
# (signature, posisi instruksi di dalam signature, byte asli)
AMMO = [(rb"\x0B\xD1(?:\x66\x89\x57\x08|\x90\x90\x90\x90)", 2, b"\x66\x89\x57\x08"),
        (rb"\x4A(?:\x66\x89\x50\x02|\x90\x90\x90\x90)", 1, b"\x66\x89\x50\x02")]
PL_SIG = rb"\xA1[\s\S]{4}\xD8\xCC\xD8\xC9\xD8\xCA\xD9\x5D[\s\S]\xD9\x45"
WEAK_SIG = rb"\x0F\xBF\x86\x24\x03\x00\x00\x3B\xC7\x7D"
FIND_SIG = rb"\x33\xD2\x8B\xC6\xE8[\s\S]{4}\x85\xC0\x75"
SAVES, PLAYTIME = 0x4F9C, 0x4FA4
GOLD, HP, HP_MAX, SUB_HP, SUB_MAX = 0x4FA8, 0x4FB4, 0x4FB6, 0x4FB8, 0x4FBA


class Game:
    def __init__(self):
        self.pm = pymem.Pymem(EXE)
        mod = pymem.process.module_from_name(self.pm.process_handle, EXE)
        def scan(sig):
            addr = pymem.pattern.pattern_scan_module(self.pm.process_handle, mod, sig)
            if not addr:
                raise RuntimeError("Signature tidak ketemu (versi game beda?)")
            return addr
        self.pg_ptr = self.pm.read_uint(scan(PG_SIG) + 1)
        self.ammo = [(scan(sig) + off, orig) for sig, off, orig in AMMO]

        self.patches, self.pl_ptr = {}, None
        try:
            addr = scan(WEAK_SIG) + 9
            self.patches["weak"] = (addr, b"\x90\x90", self.pm.read_bytes(addr, 2))
        except RuntimeError:
            pass
        try:
            call = scan(FIND_SIG) + 4
            addr = (call + 5 + self.pm.read_int(call + 1)) & 0xFFFFFFFF
            self.patches["blind"] = (addr, b"\x31\xC0\xC3", self.pm.read_bytes(addr, 3))
        except RuntimeError:
            pass
        try:
            self.pl_ptr = self.pm.read_uint(scan(PL_SIG) + 1)
        except RuntimeError:
            pass

    def toggle(self, name, on):
        addr, new, orig = self.patches[name]
        self.patch(addr, new if on else orig)

    def no_grab(self):
        player = self.pm.read_uint(self.pl_ptr) if self.pl_ptr else 0
        if player > 0x10000:
            self.pm.write_uchar(player + 0x32D, 128)

    def base(self):
        return self.pm.read_uint(self.pg_ptr)

    def patch(self, addr, data):
        k, h, old = ctypes.windll.kernel32, self.pm.process_handle, ctypes.c_ulong()
        if not k.VirtualProtectEx(h, ctypes.c_void_p(addr), len(data), 0x40, ctypes.byref(old)):
            raise OSError("VirtualProtectEx gagal")
        self.pm.write_bytes(addr, data, len(data))
        k.VirtualProtectEx(h, ctypes.c_void_p(addr), len(data), old.value, ctypes.byref(old))

    def set_ammo(self, on):
        for addr, orig in self.ammo:
            self.patch(addr, NOP if on else orig)

    def refill(self, cur, maxi):
        base = self.base()
        if not base:
            return
        hp, top = struct.unpack("<hh", self.pm.read_bytes(base + cur, 4)) if maxi == cur + 2 else (0, 0)
        if 0 < hp < top:
            self.pm.write_short(base + cur, top)


class Trainer(FluentWindow):
    def __init__(self):
        super().__init__()
        self.game, self.applied, self.frozen_time, self.held = None, {}, None, set()
        self.setWindowTitle("RE4 Trainer")
        self.resize(760, 560)
        self.sw, self.labels = {}, []

        pl = self.page("player", "Pemain", FluentIcon.PEOPLE)
        self.switch(pl, "hp", "HP Leon selalu penuh", 1)
        self.switch(pl, "sub", "HP Ashley selalu penuh", 2)
        self.switch(pl, "grab", "Anti cengkeraman (eksperimental)", 3)
        self.number(pl, "HP Leon (normal 1200, maks 2400)", 1200, 2400, lambda v: self.set_hp(HP, v), 1200)
        self.number(pl, "HP Ashley (600 - 1200)", 600, 1200, lambda v: self.set_hp(SUB_HP, v), 600)

        item = self.page("item", "Item & Uang", FluentIcon.SHOPPING_CART)
        self.switch(item, "ammo", "Peluru / item tidak berkurang", 4)
        self.number(item, "Uang (PTAS)", 1000000, 99999999, lambda v: self.write("i", GOLD, v))

        foe = self.page("foe", "Musuh", FluentIcon.GAME)
        self.switch(foe, "weak", "Musuh sekali serang mati (eksperimental)", 5)
        self.switch(foe, "blind", "Ganado tidak mendeteksi Leon (eksperimental)", 6)

        stat = self.page("stat", "Statistik", FluentIcon.HISTORY)
        self.switch(stat, "time", "Bekukan waktu bermain", 7)
        self.number(stat, "Jumlah save", 0, 65535, lambda v: self.write("H", SAVES, v))

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(100)

    def page(self, key, title, icon):
        widget = QWidget(objectName=key)
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(24, 16, 24, 16)
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(TitleLabel(title))
        label = CaptionLabel("Menunggu game...")
        self.labels.append(label)
        layout.addWidget(label)
        self.addSubInterface(widget, icon, title)
        return layout

    def row(self, layout, text, *widgets):
        card = SimpleCardWidget()
        box = QHBoxLayout(card)
        box.setContentsMargins(16, 12, 16, 12)
        box.addWidget(BodyLabel(text), 1)
        for w in widgets:
            box.addWidget(w)
        layout.addWidget(card)

    def switch(self, layout, key, text, num):
        self.sw[key] = SwitchButton()
        self.row(layout, f"{text}  [Num {num}]", self.sw[key])

    def number(self, layout, text, value, top, action, low=0):
        spin = SpinBox()
        spin.setRange(low, top)
        spin.setValue(value)
        spin.setMinimumWidth(180)
        button = PrimaryPushButton("Set")
        button.clicked.connect(lambda: action(spin.value()))
        self.row(layout, text, spin, button)

    def say(self, text):
        for label in self.labels:
            label.setText(text)

    def lost(self, error):
        self.game, self.applied, self.frozen_time = None, {}, None
        self.say(f"Belum terhubung: {error}")
        self.timer.setInterval(1500)

    def hotkeys(self):
        for num, key in enumerate(("hp", "sub", "grab", "ammo", "weak", "blind", "time"), 1):
            down = ctypes.windll.user32.GetAsyncKeyState(0x60 + num) & 0x8000
            if down and key not in self.held and self.sw[key].isEnabled():
                self.sw[key].setChecked(not self.sw[key].isChecked())
            self.held.add(key) if down else self.held.discard(key)

    def tick(self):
        try:
            if not self.game:
                self.game = Game()
                self.timer.setInterval(100)
                self.say("Terhubung ke bio4.exe")
                for key in ("weak", "blind"):
                    self.sw[key].setEnabled(key in self.game.patches)
                self.sw["grab"].setEnabled(self.game.pl_ptr is not None)
            self.hotkeys()
            for key in ("ammo", "weak", "blind"):
                want = self.sw[key].isChecked()
                if want != self.applied.get(key, False):
                    self.game.set_ammo(want) if key == "ammo" else self.game.toggle(key, want)
                    self.applied[key] = want
            if self.sw["hp"].isChecked():
                self.game.refill(HP, HP_MAX)
            if self.sw["sub"].isChecked():
                self.game.refill(SUB_HP, SUB_MAX)
            if self.sw["grab"].isChecked():
                self.game.no_grab()
            base = self.game.base()
            if base and self.sw["time"].isChecked():
                if self.frozen_time is None:
                    self.frozen_time = self.game.pm.read_int(base + PLAYTIME)
                self.game.pm.write_int(base + PLAYTIME, self.frozen_time)
            else:
                self.frozen_time = None
        except Exception as e:
            self.lost(e)

    def set_hp(self, offset, value):
        # tulis HP maksimum lalu HP sekarang (letaknya 2 byte sebelum maksimum)
        self.write("h", offset + 2, value)
        self.write("h", offset, value)

    def write(self, kind, offset, value):
        try:
            base = self.game.base() if self.game else 0
            if not base:
                self.say("Load save dulu")
                return
            self.game.pm.write_bytes(base + offset, struct.pack("<" + kind, value), struct.calcsize(kind))
            self.say("Nilai sudah diubah")
        except Exception as e:
            self.lost(e)

    def closeEvent(self, event):
        for key, on in self.applied.items():
            if on and self.game:
                try:
                    self.game.set_ammo(False) if key == "ammo" else self.game.toggle(key, False)
                except Exception:
                    pass
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    setTheme(Theme.AUTO)
    window = Trainer()
    window.show()
    sys.exit(app.exec())
