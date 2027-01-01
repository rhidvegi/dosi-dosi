#!/usr/bin/env python3
"""Saját grafikus MiSTer-menü.

Főmenü: egy szinten az Arcade, a konzolok, a számítógépek és a DOS Games.
Beállítások (fogaskerék): mi látszódjon a főmenüben, és a Utility magok.
D-pad / nyilak: mozgás (nyomva tartva ismétel) · A / Enter: kiválasztás
B / Esc: vissza. Kilépés a gyári menübe: X jobbra fent.
Bekapcsoláskor: python3 dosi-dosi.py --boot (a user-startup.sh-ból): a háttérben
figyel, és minden menümag-betöltéskor (bekapcsolás, újraindítás, kilépés egy
játékból) megnyitja a saját menüt. Az újdonságok a dosi-dosi-tools.sh
listájából jönnek. Hibanapló: /media/fat/dosi-dosi/dosi-dosi.log
"""
import base64
import fcntl
import glob
import json
import re
import mmap
import os
import select
import struct
import sys
import termios
import time
import traceback
import zlib

ROOT = os.environ.get('MISTER_ROOT', '/media/fat')
COMMAND_PIPE = os.environ.get('MISTER_COMMAND_PIPE', '/dev/MiSTer_cmd')
STATE_DIR = os.path.join(ROOT, 'dosi-dosi')  # beállítások, gyorsítótár, újdonságlista
LEGACY_STATE_DIR = os.path.join(ROOT, 'mister-alap')  # a régi (névváltás előtti) helye
NEW_LIST = os.path.join(STATE_DIR, 'new.lst')
SETTINGS = os.path.join(STATE_DIR, 'menu.json')
LOG = os.path.join(STATE_DIR, 'dosi-dosi.log')  # minden a dosi-dosi mappában
FB_SYS = '/sys/class/graphics/fb0/'
FB_DEV = '/dev/fb0'


# Indítási adatok a Zaparoo nyílt forrású MiSTer-katalógusából (GPL-3.0):
# rendszer -> [rbf, rbf-álnevek, setname, same_dir, ROM-mappák, foglalatok].
# Foglalat: [kiterjesztések, [típus, késleltetés, index, reset-késleltetés, reset-tartás]
# vagy None, ha a fájl közvetlenül indul]. A külön indítólogikát igénylő
# rendszerek (Amiga, ao486, FDS …) kimaradtak: ezeknél a mag indul. A NeoGeo
# romszet-ZIP-jeit a Zaparoo NeoGeo-kezelése szerint indítjuk (f, 1, 1).
# A foglalatok típusát és sorszámát a magok jelenlegi forrásából (CONF_STR)
# javítottuk, kiterjesztés szerint: a MiSTer csak egyező sorszámnál tölt be.
CATALOG_DATA = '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'
LAUNCH_MGL = os.path.join(STATE_DIR, 'launch.mgl')
# Ezeknél a ZIP maga a játék (romszet), nem ROM-okat tartalmazó csomag.
ZIP_IS_GAME = {'NeoGeo'}


def uptime():
    try:
        with open('/proc/uptime') as f:
            return '%5.1f' % float(f.read().split()[0])
    except (OSError, ValueError):
        return '  ?  '


LOG_STATE = {'off': False}  # eltávolítás után ne hozza létre újra a mappát


def log(message):
    if LOG_STATE['off']:
        return
    try:
        if not os.path.isdir(STATE_DIR):
            os.makedirs(STATE_DIR, exist_ok=True)
        with open(LOG, 'a', encoding='utf-8') as f:
            f.write(time.strftime('%Y-%m-%d %H:%M:%S ') + '[%s s] ' % uptime() + message + '\n')
            f.flush()
            os.fsync(f.fileno())  # kikapcsoláskor se vesszen el
    except OSError:
        pass


# ---- Képernyő ---------------------------------------------------------------
class Screen:
    def __init__(self):
        def read(name, default):
            try:
                with open(FB_SYS + name) as f:
                    return f.read().strip()
            except OSError:
                return default
        self.width, self.height = (int(v) for v in read('virtual_size', '0,0').split(','))
        self.bpp = int(read('bits_per_pixel', '0'))
        self.stride = int(read('stride', '0')) or self.width * self.bpp // 8
        if self.bpp not in (16, 24, 32) or not self.width or not self.height:
            raise RuntimeError('unsupported screen: %dx%d %d bit' % (self.width, self.height, self.bpp))
        self.pixel = self.bpp // 8
        self.size = self.stride * self.height
        fd = os.open(FB_DEV, os.O_RDWR)
        self.fb = mmap.mmap(fd, self.size, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE)
        os.close(fd)
        self.buf = bytearray(self.size)  # hátsó puffer: a kép egyben kerül ki, nem villog
        self.colors = {}
        self.hold = False  # True: a kiírás vár (a beúsztatáshoz készül a kép)

    def color(self, rgb):
        cached = self.colors.get(rgb)
        if cached is None:
            r, g, b = rgb
            if self.bpp == 16:
                cached = struct.pack('<H', ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
            elif self.bpp == 24:
                cached = bytes((b, g, r))
            else:
                cached = bytes((b, g, r, 255))
            self.colors[rgb] = cached
        return cached

    def rect(self, x, y, w, h, rgb):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.width, x + w), min(self.height, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = self.color(rgb) * (x1 - x0)
        for line in range(y0, y1):
            start = line * self.stride + x0 * self.pixel
            self.buf[start:start + len(row)] = row

    def frame(self, x, y, w, h, t, rgb):
        self.rect(x, y, w, t, rgb)
        self.rect(x, y + h - t, w, t, rgb)
        self.rect(x, y, t, h, rgb)
        self.rect(x + w - t, y, t, h, rgb)

    def blit_rows(self, x, y, rows):
        for index, row in enumerate(rows):
            line = y + index
            if 0 <= line < self.height and 0 <= x:
                room = (self.width - x) * self.pixel
                start = line * self.stride + x * self.pixel
                data = row[:room]
                self.buf[start:start + len(data)] = data

    def fade_in(self, duration=0.5):
        """A kész kép beúsztatása feketéből. Minden bájtot ugyanazzal a táblával
        szorzunk (bytes.translate: C-sebességű), így Pythonból is elég gyors."""
        self.hold = False
        if self.bpp != 32:
            self.present()
            return
        start = time.time()
        while True:
            t = (time.time() - start) / duration
            if t >= 1:
                break
            k = t * t * (3 - 2 * t)  # lágy indulás és érkezés
            self.fb[:] = self.buf.translate(bytes(int(v * k) for v in range(256)))
        self.present()

    def mask_in(self, columns=8, duration=0.55, grow=0.3, frame=None):
        """Oldalváltás: az új kép (buf) 8 egyforma széles hasábban jelenik meg a régi
        fölött. A hasábok függőlegesen középről, 0 magasságról nőnek teljes magasra,
        ease-in-out mozgással, egymás után késleltetve. Képkockánként csak az újonnan
        kitakart sorokat másoljuk, így a MiSTer-en is folyamatos."""
        if self.hold:
            return
        stride, pixel, height = self.stride, self.pixel, self.height
        edges = [self.width * i // columns for i in range(columns + 1)]
        shown = [0] * columns  # hasábonként az eddig kitakart félmagasság
        half = (height + 1) // 2
        center = height // 2
        delay = (duration - grow) / max(1, columns - 1)
        start = time.time()
        while True:
            now = time.time() - start
            done = True
            for c in range(columns):
                t = min(1.0, max(0.0, (now - c * delay) / grow))
                if t < 1:
                    done = False
                k = 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2  # ease-in-out
                target = half if t >= 1 else int(half * k)
                old = shown[c]
                if target <= old:
                    continue
                a, b = edges[c] * pixel, edges[c + 1] * pixel
                for y in range(center - target, center - old):  # felső él
                    if y >= 0:
                        o = y * stride
                        self.fb[o + a:o + b] = self.buf[o + a:o + b]
                for y in range(center + old, center + target):  # alsó él
                    if y < height:
                        o = y * stride
                        self.fb[o + a:o + b] = self.buf[o + a:o + b]
                shown[c] = target
            if frame:
                frame()
            if done:
                break
            time.sleep(0.008)
        self.present()

    def present(self, y0=0, y1=None):
        """A hátsó puffer kiírása; y0..y1: csak a megváltozott sorok."""
        if self.hold:
            return
        y1 = self.height if y1 is None else min(self.height, y1)
        y0 = max(0, y0)
        if y1 > y0:
            a, b = y0 * self.stride, y1 * self.stride
            self.fb[a:b] = self.buf[a:b]


def send_command(text):
    fd = os.open(COMMAND_PIPE, os.O_WRONLY | os.O_NONBLOCK)
    try:
        os.write(fd, (text + '\n').encode())
    finally:
        os.close(fd)


def framebuffer_size():
    try:
        with open(FB_SYS + 'virtual_size') as f:
            return tuple(int(v) for v in f.read().strip().split(','))
    except (OSError, ValueError):
        return (0, 0)


VIDEO_REFRESH = {'due': 0}


def uptime_seconds():
    try:
        with open('/proc/uptime') as f:
            return float(f.read().split()[0])
    except (OSError, ValueError):
        return 0.0


def refresh_video_output(screen):
    """Bekapcsolás után a Linux-képernyő beállítását még egyszer elküldjük a
    MiSTernek (ugyanazzal a formátummal és mérettel). Ha a MiSTer indulása közben
    rossz ütemben állt be a kép (hullámzás, kígyózó torzulás), ettől rendbe jön;
    ha jó volt, nem változik semmi."""
    if screen.bpp != 32:
        return
    try:
        send_command('fb_cmd0 8888 1 1')
        time.sleep(0.3)
        log('Video output refreshed (uptime %.1f s).' % uptime_seconds())
    except OSError as error:
        log('Video output refresh failed: %r' % (error,))


def set_framebuffer_scale(div):
    """A Linux-képernyő felbontása a kimenet 1/div része; a MiSTer hardveresen
    nagyítja. 1600x1200-nál a fele (800x600) negyedannyi rajzolás."""
    before = framebuffer_size()
    try:
        send_command('fb_cmd0 8888 1 %d' % div)
    except OSError as error:
        log('Could not send resolution change: %r' % (error,))
        return before
    for _ in range(30):
        time.sleep(0.05)
        now = framebuffer_size()
        if now != before:
            return now
    return before


# ---- Szöveg -----------------------------------------------------------------
# A menü saját pixelbetűi. A terv 800x600-as: a kis betű nagybetűi 10, a nagyé 15
# képpont magasak; a képernyőn egész számú nagyítással (1600x1200-on 2x) rajzoljuk,
# így minden betűpixel egész képpontra esik. Karakterenként: [előtolás, bal
# eltolás, alapvonal fölötti magasság, szélesség, magasság, sorok bitjei
# (0. bit = bal oldali oszlop)]. Ikonok: U+E000 home, U+E001 settings, U+E002 close.
FONT_DATA = r'{"small":{"ascent":10,"descent":3,"space":4,"g":{"0":[8,0,10,7,10,[62,127,99,99,99,99,99,99,127,62]],"1":[5,0,10,4,10,[12,15,15,12,12,12,12,12,12,12]],"2":[8,0,10,7,10,[62,127,99,112,56,28,14,7,127,127]],"3":[8,0,10,7,10,[62,127,99,96,60,124,96,99,127,62]],"4":[8,0,10,7,10,[3,51,51,51,127,127,48,48,48,48]],"5":[8,0,10,7,10,[127,127,3,3,63,127,96,99,127,62]],"6":[8,0,10,7,10,[62,127,99,3,63,127,99,99,127,62]],"7":[8,0,10,7,10,[127,127,99,96,48,48,48,24,24,24]],"8":[8,0,10,7,10,[62,127,99,99,62,127,99,99,127,62]],"9":[8,0,10,7,10,[62,127,99,99,127,126,96,99,127,62]],"A":[8,0,10,7,10,[62,127,99,99,99,127,127,99,99,99]],"B":[8,0,10,7,10,[63,127,99,99,63,127,99,99,127,63]],"C":[8,0,10,7,10,[62,127,99,3,3,3,3,99,127,62]],"D":[8,0,10,7,10,[63,127,99,99,99,99,99,99,127,63]],"E":[8,0,10,7,10,[127,127,3,3,63,63,3,3,127,127]],"F":[8,0,10,7,10,[127,127,3,3,63,63,3,3,3,3]],"G":[8,0,10,7,10,[62,127,99,3,123,123,99,99,127,62]],"H":[8,0,10,7,10,[99,99,99,99,127,127,99,99,99,99]],"I":[3,0,10,2,10,[3,3,3,3,3,3,3,3,3,3]],"J":[5,0,10,4,10,[12,12,12,12,12,12,12,12,15,7]],"K":[8,0,10,7,10,[99,115,59,27,15,31,59,115,99,99]],"L":[7,0,10,6,10,[3,3,3,3,3,3,3,3,63,63]],"M":[10,0,10,9,10,[387,455,495,511,443,403,387,387,387,387]],"N":[8,0,10,7,10,[99,99,103,111,127,123,115,99,99,99]],"O":[8,0,10,7,10,[62,127,99,99,99,99,99,99,127,62]],"P":[8,0,10,7,10,[63,127,99,99,127,63,3,3,3,3]],"Q":[8,0,10,7,12,[62,127,99,99,99,99,99,99,127,62,112,112]],"R":[8,0,10,7,10,[63,127,99,99,127,63,51,115,99,99]],"S":[8,0,10,7,10,[62,127,99,3,63,126,96,99,127,62]],"T":[9,0,10,8,10,[255,255,24,24,24,24,24,24,24,24]],"U":[8,0,10,7,10,[99,99,99,99,99,99,99,99,127,62]],"V":[8,0,10,7,10,[99,99,99,119,54,54,54,28,28,28]],"W":[11,0,10,10,10,[819,819,819,819,819,819,819,819,1023,462]],"X":[8,0,10,7,10,[99,99,99,99,62,127,99,99,99,99]],"Y":[9,0,10,8,10,[195,195,195,231,126,60,24,24,24,24]],"Z":[8,0,10,7,10,[127,127,96,112,56,28,14,7,127,127]],"a":[8,0,8,7,8,[62,127,96,126,127,99,127,110]],"b":[8,0,10,7,10,[3,3,59,127,99,99,99,99,127,63]],"c":[8,0,8,7,8,[62,127,99,3,3,99,127,62]],"\ue002":[11,0,10,10,10,[771,903,462,252,120,120,252,462,903,771]],"d":[8,0,10,7,10,[96,96,110,127,99,99,99,99,127,126]],"e":[8,0,8,7,8,[62,127,99,127,127,3,127,62]],"f":[6,0,10,5,10,[28,30,6,31,31,6,6,6,6,6]],"g":[8,0,8,7,11,[126,127,99,99,99,99,127,110,96,127,62]],"h":[8,0,10,7,10,[3,3,59,127,99,99,99,99,99,99]],"\ue000":[11,0,10,10,10,[975,975,975,975,0,0,975,975,975,975]],"i":[3,0,10,2,10,[3,3,0,3,3,3,3,3,3,3]],"j":[3,-1,10,3,13,[6,6,0,6,6,6,6,6,6,6,6,7,3]],"k":[7,0,10,6,10,[3,3,51,51,27,15,27,51,51,51]],"l":[3,0,10,2,10,[3,3,3,3,3,3,3,3,3,3]],"m":[11,0,8,10,8,[411,1023,819,819,819,819,819,819]],"n":[8,0,8,7,8,[59,127,99,99,99,99,99,99]],"o":[8,0,8,7,8,[62,127,99,99,99,99,127,62]],"p":[8,0,8,7,10,[59,127,99,99,99,99,127,63,3,3]],"q":[8,0,8,7,10,[110,127,99,99,99,99,127,126,96,96]],"r":[6,0,8,5,8,[27,31,3,3,3,3,3,3]],"s":[8,0,8,7,8,[62,127,3,63,126,96,127,62]],"\ue001":[11,0,10,10,10,[1023,1023,0,0,1023,1023,0,0,1023,1023]],"t":[7,0,10,6,10,[12,12,63,63,12,12,12,12,12,12]],"u":[8,0,8,7,8,[99,99,99,99,99,99,127,110]],"v":[8,0,8,7,8,[99,99,99,99,99,99,127,62]],"w":[11,0,8,10,8,[819,819,819,819,819,819,1023,462]],"x":[8,0,8,7,8,[99,99,119,62,54,99,99,99]],"y":[8,0,8,7,11,[99,99,99,99,99,99,127,110,96,127,62]],"z":[8,0,8,7,8,[127,127,112,56,28,14,127,127]],"\ue003":[12,0,10,11,11,[124,254,455,387,387,387,455,510,1020,1792,1536]],"\ue004":[11,0,10,10,10,[48,438,438,819,819,771,771,390,510,120]],"\ue005":[7,0,10,6,10,[48,56,28,14,7,7,14,28,56,48]],"(":[4,0,10,3,10,[6,7,3,3,3,3,3,3,7,6]],")":[4,0,10,3,10,[3,7,6,6,6,6,6,6,7,3]],"+":[9,0,9,8,8,[24,24,24,255,255,24,24,24]],",":[4,0,2,3,4,[3,3,6,6]],"-":[9,0,6,8,2,[255,255]],".":[3,0,2,2,2,[3,3]],":":[3,0,6,2,6,[3,3,0,0,3,3]],";":[4,0,6,3,8,[3,3,0,0,3,3,6,6]],"=":[9,0,8,8,6,[255,255,0,0,255,255]],"\ue006":[7,0,10,6,10,[3,7,14,28,56,56,28,14,7,3]],"#":[11,0,10,10,10,[204,204,1023,1023,204,204,1023,1023,204,204]],"\u0027":[4,0,10,3,4,[3,3,6,6]]}},"large":{"ascent":15,"descent":3,"space":5,"g":{"0":[14,0,15,11,15,[508,508,2047,1799,1799,1799,1799,1799,1799,1799,1799,1799,2047,508,508]],"1":[9,0,15,6,15,[56,56,63,63,63,56,56,56,56,56,56,56,56,56,56]],"2":[14,0,15,11,15,[508,508,2047,1799,1799,1792,2040,248,248,7,7,7,2047,2047,2047]],"3":[14,0,15,11,15,[508,508,2047,1799,1799,1792,504,504,2040,1792,1799,1799,2047,508,508]],"4":[14,0,15,11,15,[1799,1799,1799,1799,1799,1799,1799,2047,2044,2044,1792,1792,1792,1792,1792]],"5":[14,0,15,11,15,[2047,2047,2047,7,7,7,511,511,2047,1792,1792,1792,2047,511,511]],"6":[14,0,15,11,15,[1020,1020,1023,7,7,7,511,511,2047,1799,1799,1799,2047,508,508]],"7":[14,0,15,11,15,[2047,2047,2047,1792,1792,1792,1792,224,224,224,224,28,28,28,28]],"8":[14,0,15,11,15,[508,508,2047,1799,1799,1799,508,508,2047,1799,1799,1799,2047,508,508]],"9":[14,0,15,11,15,[508,508,2047,1799,1799,1799,2047,2044,2044,1792,1792,1792,2046,510,510]],"A":[14,0,15,11,15,[508,508,2047,1799,1799,1799,1799,2047,2047,2047,1799,1799,1799,1799,1799]],"B":[14,0,15,11,15,[511,511,2047,1799,1799,1799,511,511,2047,1799,1799,1799,2047,511,511]],"C":[14,0,15,11,15,[508,508,2047,1799,1799,7,7,7,7,7,1799,1799,2047,508,508]],"D":[14,0,15,11,15,[511,511,2047,1799,1799,1799,1799,1799,1799,1799,1799,1799,2047,511,511]],"E":[14,0,15,11,15,[2047,2047,2047,7,7,7,511,511,511,7,7,7,2047,2047,2047]],"F":[13,0,15,11,15,[2047,2047,2047,7,7,7,511,511,511,7,7,7,7,7,7]],"G":[14,0,15,11,15,[508,508,2047,1799,1799,7,7,2023,2023,2023,1799,1799,2047,508,508]],"H":[14,0,15,11,15,[1799,1799,1799,1799,1799,1799,2047,2047,2047,1799,1799,1799,1799,1799,1799]],"I":[6,0,15,3,15,[7,7,7,7,7,7,7,7,7,7,7,7,7,7,7]],"J":[10,0,15,7,15,[127,127,127,112,112,112,112,112,112,112,112,112,127,31,31]],"K":[14,0,15,11,15,[1799,1799,1991,455,503,119,127,31,127,119,503,455,1991,1799,1799]],"L":[12,0,15,9,15,[7,7,7,7,7,7,7,7,7,7,7,7,511,511,511]],"M":[16,0,15,13,15,[7175,7175,7967,7967,8191,7399,7399,7175,7175,7175,7175,7175,7175,7175,7175]],"N":[14,0,15,11,15,[1799,1799,1799,1799,1823,1823,1919,1911,2039,1991,1991,1799,1799,1799,1799]],"O":[14,0,15,11,15,[508,508,2047,1799,1799,1799,1799,1799,1799,1799,1799,1799,2047,508,508]],"P":[14,0,15,11,15,[511,511,2047,1799,1799,1799,1799,2047,511,511,7,7,7,7,7]],"Q":[14,0,15,11,18,[508,508,2047,1799,1799,1799,1799,1799,1799,1799,1799,1799,2047,508,508,1920,1920,1920]],"R":[14,0,15,11,15,[511,511,2047,1799,1799,1799,1799,2047,511,511,455,1991,1799,1799,1799]],"S":[14,0,15,11,15,[2044,2044,2047,7,7,7,511,508,2044,1792,1792,1792,2047,511,511]],"T":[14,-1,15,13,15,[8191,8191,8191,224,224,224,224,224,224,224,224,224,224,224,224]],"U":[14,0,15,11,15,[1799,1799,1799,1799,1799,1799,1799,1799,1799,1799,1799,1799,2047,508,508]],"V":[14,-1,15,13,15,[7175,7175,7175,7175,7967,1820,1820,1820,1820,224,224,224,224,224,224]],"W":[21,-1,15,19,15,[460551,460551,460551,460551,460551,460551,460551,460551,460551,460551,460551,460551,524287,129276,129276]],"X":[14,0,15,11,15,[1799,1799,1799,1799,1799,1799,508,508,2047,1799,1799,1799,1799,1799,1799]],"Y":[14,-1,15,13,15,[7175,7175,7175,7175,1820,1820,1820,224,224,224,224,224,224,224,224]],"Z":[14,0,15,11,15,[2047,2047,2047,1792,1792,1792,248,248,248,7,7,7,2047,2047,2047]],"!":[6,0,15,3,15,[7,7,7,7,7,7,7,7,7,7,0,0,7,7,7]],"&":[18,0,15,15,15,[508,508,2047,1799,1799,1799,508,25084,25087,26503,26503,7687,8191,31228,31228]],"\u0027":[6,0,15,3,4,[7,7,7,7]],"(":[8,0,15,5,15,[28,28,31,7,7,7,7,7,7,7,7,7,31,28,28]],")":[8,0,15,5,15,[7,7,31,28,28,28,28,28,28,28,28,28,31,7,7]],",":[8,0,3,5,5,[7,7,31,28,28]],"-":[12,0,9,9,3,[511,511,511]],".":[6,0,3,3,3,[7,7,7]],"\"":[10,0,15,7,4,[119,119,119,119]],":":[6,0,12,3,9,[7,7,7,0,0,0,7,7,7]]}},"s":{"g":{"\u0027":[2,0,6,1,2,[1,1]],"W":[9,0,6,8,6,[219,219,219,219,219,102]],"\"":[4,0,6,3,2,[5,5]],"Z":[6,0,6,5,6,[31,24,12,6,3,31]],"#":[8,0,6,7,6,[54,127,54,54,127,54]],"3":[7,0,6,6,6,[30,51,28,48,51,30]],"2":[7,0,6,6,6,[30,51,48,12,6,63]],"1":[4,0,6,3,6,[6,7,6,6,6,6]],"0":[7,0,6,6,6,[30,51,51,51,51,30]],",":[4,0,2,3,3,[6,6,3]],"?":[7,0,6,6,6,[30,51,48,28,0,12]],":":[3,0,5,2,4,[3,0,0,3]],".":[3,0,1,2,1,[3]],"Y":[7,0,6,6,6,[51,51,30,12,12,12]],"X":[7,0,6,6,6,[51,51,30,30,51,51]],"-":[5,0,4,4,2,[15,15]],"V":[7,0,6,6,6,[51,51,51,18,30,12]],"U":[7,0,6,6,6,[51,51,51,51,51,30]],"T":[7,0,6,6,6,[63,12,12,12,12,12]],"S":[7,0,6,6,6,[30,3,30,48,48,30]],"R":[7,0,6,6,6,[31,51,51,31,27,51]],"Q":[7,0,6,6,7,[30,51,51,51,51,30,48]],"P":[7,0,6,6,6,[31,51,51,31,3,3]],"O":[7,0,6,6,6,[30,51,51,51,51,30]],"N":[7,0,6,6,6,[51,55,63,59,51,51]],"M":[8,0,6,7,6,[99,119,127,107,99,99]],"+":[7,0,6,6,6,[12,12,63,63,12,12]],"L":[6,0,6,5,6,[3,3,3,3,3,31]],"K":[7,0,6,6,6,[51,27,15,15,27,51]],"J":[7,0,6,6,6,[48,48,48,51,51,30]],"I":[3,0,6,2,6,[3,3,3,3,3,3]],"H":[7,0,6,6,6,[51,51,63,51,51,51]],"G":[7,0,6,6,6,[30,51,3,59,51,30]],"F":[6,0,6,5,6,[31,3,15,3,3,3]],"E":[6,0,6,5,6,[31,3,15,3,3,31]],"D":[7,0,6,6,6,[31,51,51,51,51,31]],"C":[7,0,6,6,6,[30,51,3,3,51,30]],"8":[7,0,6,6,6,[30,51,30,51,51,30]],"B":[7,0,6,6,6,[31,51,31,51,51,31]],"A":[7,0,6,6,6,[30,51,51,63,51,51]],"7":[7,0,6,6,6,[63,48,24,24,12,12]],"6":[7,0,6,6,6,[30,3,31,51,51,30]],"9":[7,0,6,6,6,[30,51,51,62,48,30]],"5":[7,0,6,6,6,[63,3,30,48,51,30]],"4":[7,0,6,6,6,[56,60,54,51,63,48]],"!":[3,0,6,2,6,[3,3,3,3,0,3]],"\ue005":[5,0,6,4,7,[8,4,2,1,2,4,8]],"\ue002":[8,0,6,7,7,[65,34,20,8,20,34,65]],"\ue003":[9,0,6,8,8,[30,33,33,33,33,62,64,128]],"\ue001":[8,0,6,7,7,[127,0,0,127,0,0,127]],"\ue004":[8,0,6,7,7,[42,73,73,65,65,65,62]]},"space":2,"ascent":7,"descent":2},"xs":{"g":{"8":[5,0,5,4,5,[6,9,6,9,6]],"&":[6,0,5,5,5,[6,9,6,17,14]],"@":[5,0,5,4,5,[6,9,13,1,6]],"\"":[4,0,5,3,2,[5,5]],"\u0027":[2,0,5,1,2,[1,1]],")":[3,0,6,2,7,[1,2,2,2,2,2,1]],"(":[3,0,6,2,7,[2,1,1,1,1,1,2]],"+":[6,0,5,5,5,[4,4,31,4,4]],"-":[5,0,3,4,1,[15]],"/":[6,0,5,5,5,[16,8,4,2,1]],":":[2,0,4,1,3,[1,0,1]],"7":[5,0,5,4,5,[15,8,8,4,4]],";":[3,0,4,2,6,[2,0,0,2,2,1]],".":[2,0,1,1,1,[1]],"Z":[5,0,5,4,5,[15,8,6,1,15]],"Y":[6,0,5,5,5,[17,10,4,4,4]],"X":[6,0,5,5,5,[17,10,4,10,17]],"W":[8,0,5,7,5,[73,73,73,73,54]],"V":[6,0,5,5,5,[17,17,17,10,4]],"U":[5,0,5,4,5,[9,9,9,9,6]],"T":[6,0,5,5,5,[31,4,4,4,4]],"S":[5,0,5,4,5,[14,1,6,8,7]],"6":[5,0,5,4,5,[6,1,7,9,6]],"R":[5,0,5,4,5,[7,9,7,5,9]],"Q":[5,0,5,4,6,[6,9,9,9,6,8]],"P":[5,0,5,4,5,[7,9,7,1,1]],"O":[5,0,5,4,5,[6,9,9,9,6]],"N":[5,0,5,4,5,[9,11,13,9,9]],"M":[6,0,5,5,5,[17,27,21,17,17]],"L":[5,0,5,4,5,[1,1,1,1,15]],"K":[5,0,5,4,5,[9,5,3,5,9]],"J":[5,0,5,4,5,[8,8,8,9,6]],"I":[2,0,5,1,5,[1,1,1,1,1]],"5":[5,0,5,4,5,[15,1,7,8,7]],"H":[5,0,5,4,5,[9,9,15,9,9]],"G":[5,0,5,4,5,[14,1,13,9,14]],"F":[5,0,5,4,5,[15,1,7,1,1]],"E":[5,0,5,4,5,[15,1,7,1,15]],"D":[5,0,5,4,5,[7,9,9,9,7]],"C":[5,0,5,4,5,[6,9,1,9,6]],"B":[5,0,5,4,5,[7,9,7,9,7]],"A":[5,0,5,4,5,[6,9,15,9,9]],"!":[2,0,5,1,5,[1,1,1,0,1]],"?":[5,0,5,4,5,[7,8,6,0,2]],"4":[5,0,5,4,5,[9,9,15,8,8]],"3":[5,0,5,4,5,[7,8,6,8,7]],"2":[5,0,5,4,5,[7,8,14,1,15]],"1":[3,0,5,2,5,[3,2,2,2,2]],"0":[5,0,5,4,5,[6,9,9,9,6]],"9":[5,0,5,4,5,[6,9,14,8,6]],"\ue005":[5,0,6,4,7,[8,4,2,1,2,4,8]],"\ue002":[8,0,6,7,7,[65,34,20,8,20,34,65]],"\ue003":[9,0,6,8,8,[30,33,33,33,33,62,64,128]],"\ue001":[8,0,6,7,7,[127,0,0,127,0,0,127]],"\ue004":[8,0,6,7,7,[42,73,73,65,65,65,62]]},"space":2,"ascent":7,"descent":2},"reg":{"g":{"w":[8,0,5,7,5,[73,73,73,73,54]],"X":[6,0,7,5,7,[17,17,10,4,10,17,17]],"Y":[6,0,7,5,7,[17,17,10,10,4,4,4]],"4":[6,0,7,5,7,[24,20,18,17,31,16,16]],"u":[5,0,5,4,5,[9,9,9,9,14]],"a":[5,0,5,4,5,[14,9,9,9,14]],"K":[6,0,7,5,7,[17,9,5,7,9,17,17]],"M":[8,0,7,7,7,[65,99,85,73,65,65,65]],"N":[6,0,7,5,7,[17,17,19,21,25,17,17]],"k":[5,0,7,4,7,[1,1,9,5,7,9,9]],"m":[8,0,5,7,5,[55,73,73,73,73]],"n":[5,0,5,4,5,[7,9,9,9,9]],"r":[4,0,5,3,5,[5,3,1,1,1]],"v":[5,0,5,4,5,[9,9,9,9,6]],"s":[5,0,5,4,5,[14,1,6,8,7]],"t":[4,0,7,3,7,[2,2,7,2,2,2,2]],"q":[5,0,5,4,7,[14,9,9,9,14,8,8]],"p":[5,0,5,4,7,[7,9,9,9,7,1,1]],"o":[5,0,5,4,5,[6,9,9,9,6]],"l":[2,0,7,1,7,[1,1,1,1,1,1,1]],"j":[3,0,7,2,9,[2,0,2,2,2,2,2,2,1]],"i":[2,0,7,1,7,[1,0,1,1,1,1,1]],"h":[5,0,7,4,7,[1,1,7,9,9,9,9]],"g":[5,0,5,4,7,[14,9,9,9,14,8,6]],"d":[5,0,7,4,7,[8,8,14,9,9,9,14]],"e":[5,0,5,4,5,[6,9,15,1,6]],"f":[3,0,7,2,7,[2,1,1,3,1,1,1]],"c":[5,0,5,4,5,[6,9,1,9,6]],"b":[5,0,7,4,7,[1,1,7,9,9,9,7]],"1":[3,0,7,2,7,[2,3,2,2,2,2,2]],"0":[6,0,7,5,7,[14,17,17,17,17,17,14]],"V":[6,0,7,5,7,[17,17,17,10,10,4,4]],"U":[6,0,7,5,7,[17,17,17,17,17,17,14]],"T":[6,0,7,5,7,[31,4,4,4,4,4,4]],"S":[6,0,7,5,7,[14,17,1,14,16,17,14]],"R":[6,0,7,5,7,[15,17,17,15,9,17,17]],"P":[6,0,7,5,7,[15,17,17,15,1,1,1]],"O":[6,0,7,5,7,[14,17,17,17,17,17,14]],"L":[5,0,7,4,7,[1,1,1,1,1,1,15]],"J":[5,0,7,4,7,[8,8,8,8,9,9,6]],"I":[2,0,7,1,7,[1,1,1,1,1,1,1]],"H":[6,0,7,5,7,[17,17,17,31,17,17,17]],"G":[6,0,7,5,7,[14,17,1,25,17,17,30]],"F":[6,0,7,5,7,[31,1,1,15,1,1,1]],"E":[6,0,7,5,7,[31,1,1,15,1,1,31]],"D":[6,0,7,5,7,[15,17,17,17,17,17,15]],"C":[6,0,7,5,7,[14,17,1,1,1,17,14]],"B":[6,0,7,5,7,[15,17,17,15,17,17,15]],"A":[6,0,7,5,7,[4,4,10,10,31,17,17]],"]":[3,0,8,2,9,[3,2,2,2,2,2,2,2,3]],"[":[3,0,8,2,9,[3,1,1,1,1,1,1,1,3]],"(":[4,0,8,3,9,[4,2,1,1,1,1,1,2,4]],")":[4,0,8,3,9,[1,2,4,4,4,4,4,2,1]],"?":[6,0,7,5,7,[14,17,16,12,4,0,4]],"!":[2,0,7,1,7,[1,1,1,1,1,0,1]],"@":[7,0,7,6,7,[30,33,61,37,61,1,30]],"#":[6,0,7,5,7,[10,10,31,10,31,10,10]],"+":[6,0,5,5,5,[4,4,31,4,4]],"-":[5,0,3,4,1,[15]],";":[4,0,5,3,7,[2,0,0,0,0,6,3]],":":[2,0,5,1,4,[1,0,0,1]],"9":[6,0,7,5,7,[14,17,17,30,16,17,14]],"8":[6,0,7,5,7,[14,17,17,14,17,17,14]],"7":[6,0,7,5,7,[31,16,16,8,8,4,4]],"6":[6,0,7,5,7,[14,17,1,15,17,17,14]],"5":[6,0,7,5,7,[31,1,1,14,16,17,14]],"3":[6,0,7,5,7,[14,17,16,12,16,17,14]],"2":[6,0,7,5,7,[14,17,16,8,4,2,31]],"z":[5,0,5,4,5,[15,8,6,1,15]],"y":[5,0,5,4,7,[9,9,9,9,14,8,6]],"x":[5,0,5,4,5,[9,9,6,9,9]],"W":[10,0,7,9,7,[273,273,273,273,273,273,238]],"Z":[6,0,7,5,7,[31,16,8,4,2,1,31]],"&":[7,0,7,6,7,[6,9,9,38,41,17,46]],"Q":[6,0,7,5,8,[14,17,17,17,23,25,14,16]],"\u0027":[3,0,7,2,3,[2,2,1]],"\"":[5,0,7,4,3,[10,10,5]],"\ue001":[8,0,7,7,7,[127,0,0,127,0,0,127]],"\ue002":[8,0,7,7,7,[65,34,20,8,20,34,65]],"\ue003":[9,0,7,8,8,[30,33,33,33,33,62,64,128]],"\ue004":[8,0,7,7,7,[42,73,73,65,65,65,62]],"\ue005":[5,0,7,4,7,[8,4,2,1,2,4,8]],"\ue006":[6,0,7,5,7,[3,6,12,24,12,6,3]],".":[2,0,1,1,1,[1]]},"space":2,"ascent":8,"descent":2},"bold":{"g":{"w":[9,0,5,8,5,[219,219,219,219,102]],"a":[6,0,5,5,5,[30,27,27,27,30]],"u":[6,0,5,5,5,[27,27,27,27,22]],"v":[6,0,5,5,5,[27,27,27,27,14]],"r":[5,0,5,4,5,[13,15,3,3,3]],"s":[6,0,5,5,5,[30,7,14,28,15]],"t":[5,0,7,4,7,[6,6,15,6,6,6,6]],"q":[6,0,5,5,7,[30,27,27,27,30,24,24]],"p":[6,0,5,5,7,[15,27,27,27,15,3,3]],"o":[6,0,5,5,5,[14,27,27,27,14]],"n":[6,0,5,5,5,[13,27,27,27,27]],"m":[9,0,5,8,5,[109,219,219,219,219]],"l":[3,0,7,2,7,[3,3,3,3,3,3,3]],"k":[6,0,7,5,7,[3,3,27,15,15,27,27]],"j":[4,0,7,3,9,[6,0,6,6,6,6,6,6,3]],"i":[3,0,7,2,7,[3,0,3,3,3,3,3]],"h":[6,0,7,5,7,[3,3,15,27,27,27,27]],"g":[6,0,5,5,7,[30,27,27,27,30,24,14]],"d":[6,0,7,5,7,[24,24,30,27,27,27,30]],"e":[6,0,5,5,5,[14,27,31,3,14]],"f":[4,0,7,3,7,[6,3,3,7,3,3,3]],"c":[6,0,5,5,5,[14,27,3,27,14]],"b":[6,0,7,5,7,[3,3,15,27,27,27,15]],"1":[4,0,7,3,7,[6,7,6,6,6,6,6]],"0":[7,0,7,6,7,[30,51,51,51,51,51,30]],"V":[8,0,7,7,7,[99,99,99,54,54,28,28]],"U":[7,0,7,6,7,[51,51,51,51,51,51,30]],"T":[7,0,7,6,7,[63,12,12,12,12,12,12]],"S":[7,0,7,6,7,[30,51,3,30,48,51,30]],"R":[7,0,7,6,7,[31,51,51,31,27,51,51]],"Q":[7,0,7,6,8,[30,51,51,51,55,59,30,48]],"P":[7,0,7,6,7,[31,51,51,31,3,3,3]],"O":[7,0,7,6,7,[30,51,51,51,51,51,30]],"N":[7,0,7,6,7,[51,51,55,63,59,51,51]],"M":[8,0,7,7,7,[99,119,127,107,99,99,99]],"L":[6,0,7,5,7,[3,3,3,3,3,3,31]],"K":[7,0,7,6,7,[51,27,15,15,27,51,51]],"J":[6,0,7,5,7,[24,24,24,24,27,27,14]],"I":[3,0,7,2,7,[3,3,3,3,3,3,3]],"H":[7,0,7,6,7,[51,51,51,63,51,51,51]],"G":[7,0,7,6,7,[30,51,3,59,51,51,62]],"F":[6,0,7,5,7,[31,3,3,15,3,3,3]],"E":[6,0,7,5,7,[31,3,3,15,3,3,31]],"D":[7,0,7,6,7,[31,51,51,51,51,51,31]],"C":[7,0,7,6,7,[30,51,3,3,3,51,30]],"B":[7,0,7,6,7,[31,51,51,31,51,51,31]],"A":[8,0,7,7,7,[28,28,54,54,127,99,99]],"]":[4,0,8,3,9,[7,6,6,6,6,6,6,6,7]],"[":[4,0,8,3,9,[7,3,3,3,3,3,3,3,7]],")":[5,0,8,4,9,[3,6,12,12,12,12,12,6,3]],"(":[5,0,8,4,9,[12,6,3,3,3,3,3,6,12]],"?":[7,0,7,6,7,[30,51,48,28,12,0,12]],"!":[3,0,7,2,7,[3,3,3,3,3,0,3]],"@":[8,0,7,7,7,[62,99,123,107,123,3,62]],"#":[8,0,7,7,7,[54,54,127,54,127,54,54]],"+":[7,0,6,6,6,[12,12,63,63,12,12]],"-":[5,0,4,4,2,[15,15]],";":[4,0,5,3,7,[6,0,0,0,6,6,3]],":":[3,0,5,2,4,[3,0,0,3]],"9":[7,0,7,6,7,[30,51,51,62,48,51,30]],"8":[7,0,7,6,7,[30,51,51,30,51,51,30]],"7":[7,0,7,6,7,[63,48,48,24,24,12,12]],"6":[7,0,7,6,7,[30,51,3,31,51,51,30]],"5":[7,0,7,6,7,[63,3,3,30,48,51,30]],"4":[7,0,7,6,7,[56,60,54,51,63,48,48]],"3":[7,0,7,6,7,[30,51,48,28,48,51,30]],"2":[7,0,7,6,7,[30,51,48,24,12,6,63]],"z":[5,0,5,4,5,[15,12,6,3,15]],"y":[6,0,5,5,7,[27,27,27,27,30,24,14]],"x":[6,0,5,5,5,[27,27,14,27,27]],"W":[11,0,7,10,7,[819,819,819,819,819,819,462]],"X":[7,0,7,6,7,[51,51,30,12,30,51,51]],"Y":[7,0,7,6,7,[51,51,30,30,12,12,12]],"Z":[7,0,7,6,7,[63,48,24,12,6,3,63]],"&":[8,0,7,7,7,[14,27,27,78,91,51,110]],"\u0027":[4,0,7,3,3,[6,6,3]],"\"":[7,0,7,6,3,[54,54,27]],"\ue001":[8,0,7,7,7,[127,0,0,127,0,0,127]],"\ue002":[8,0,7,7,7,[65,34,20,8,20,34,65]],"\ue003":[9,0,7,8,8,[30,33,33,33,33,62,64,128]],"\ue004":[8,0,7,7,7,[42,73,73,65,65,65,62]],"\ue005":[5,0,7,4,7,[8,4,2,1,2,4,8]],"\ue006":[6,0,7,5,7,[3,6,12,24,12,6,3]],".":[3,0,1,2,1,[3]]},"space":2,"ascent":8,"descent":2}}'
DESIGN_W, DESIGN_H = 320, 240  # az egész felület egyetlen 320x240-es terv


def crt_stretch(screen):
    """15 kHz-es CRT (240p/288p): a framebuffer vízszintesen sűrűbb (640x240),
    ezért vízszintesen ennyi framebuffer-pixel ad egy tervpixelt; egyébként None."""
    if screen.height > 288:
        return None
    return max(1, screen.width // DESIGN_W)


def design_scale(screen):
    """Egész számú nagyítás, lefelé kerekítve (1024x768-on 3x, a betű 30-as;
    1600x1200-on 5x, 50-es); a felület a nagyított képernyőt kitölti (1024x768-on
    341x256 tervpont). CRT-n függőlegesen 1x, a terv 320x240.
    Visszaad: (függőleges nagyítás, bal eltolás, felső eltolás)."""
    stretch = crt_stretch(screen)
    if stretch:
        scale_y = max(1, screen.height // DESIGN_H)
        return scale_y, (screen.width - DESIGN_W * stretch) // 2, (screen.height - DESIGN_H * scale_y) // 2
    scale = max(1, min(screen.width // DESIGN_W, screen.height // DESIGN_H))
    return scale, (screen.width % scale) // 2, (screen.height % scale) // 2


def design_stretch(screen):
    """Vízszintes nagyítás (CRT-n több, mint a függőleges)."""
    return crt_stretch(screen) or design_scale(screen)[0]


def canvas_size(screen):
    if crt_stretch(screen):
        return DESIGN_W, DESIGN_H
    scale = design_scale(screen)[0]
    return screen.width // scale, screen.height // scale


def resize_font(data, cap, threshold):
    """A bitmap betűk kicsinyítése (CRT-re: 10 és 7 képpontos nagybetűk). Minden
    új képpont az eredeti betű általa fedett részéből kap tintát: ha a fedés eléri
    a küszöböt (százalék), a képpont tintás. Így a vékony vonalak is megmaradnak."""
    ratio = cap / data['ascent']
    descent = max(1, round(data['descent'] * ratio))
    glyphs = {}
    for ch, (adv, lsb, above, w, h, rows) in data['g'].items():
        nw, nh = max(1, round(w * ratio)), max(1, round(h * ratio))
        new_rows = []
        for iy in range(nh):
            mask = 0
            for ix in range(nw):
                ink = 0
                for sy in range(iy * h // nh, min(h, ((iy + 1) * h + nh - 1) // nh)):
                    wy = min((sy + 1) * nh, (iy + 1) * h) - max(sy * nh, iy * h)
                    for sx in range(ix * w // nw, min(w, ((ix + 1) * w + nw - 1) // nw)):
                        if rows[sy] >> sx & 1:
                            ink += wy * (min((sx + 1) * nw, (ix + 1) * w) - max(sx * nw, ix * w))
                if ink * 100 >= w * h * threshold:
                    mask |= 1 << ix
            new_rows.append(mask)
        glyphs[ch] = [max(nw + 1, round(adv * ratio)), round(lsb * ratio), min(cap, round(above * ratio)),
                      nw, nh, new_rows]
    return {'g': glyphs, 'space': max(2, round(data['space'] * ratio)), 'ascent': cap, 'descent': descent}


class PixelFont:
    _data = None

    _sized = {}

    def __init__(self, screen, name, upper=False, cap=None):
        if PixelFont._data is None:
            PixelFont._data = json.loads(FONT_DATA)
        data = PixelFont._data[name]
        if cap and cap != data['ascent']:
            key = (name, cap)
            if key not in PixelFont._sized:
                PixelFont._sized[key] = resize_font(data, cap, 45 if name == 'large' else 55)
            data = PixelFont._sized[key]
        self.s = screen
        self.scale, self.ox, self.oy = design_scale(screen)
        self.sx = design_stretch(screen)  # vízszintes nagyítás
        self.glyphs, self.space = data['g'], data['space']
        self.ascent, self.descent = data['ascent'], data['descent']
        self.upper = upper  # a nagy betűkészletben csak nagybetűk vannak
        self.cache = {}

    def normalize(self, text):
        """Ami nincs a betűkészletben: ékezet nélkül, vagy szóköz (írásjelek)."""
        if self.upper:
            text = text.upper()
        out = []
        for ch in text:
            if ch not in self.glyphs:
                import unicodedata
                base = unicodedata.normalize('NFKD', ch)[:1]
                ch = base.upper() if self.upper else base
                if ch not in self.glyphs:
                    ch = ' '
            out.append(ch)
        return ' '.join(''.join(out).split())

    def width(self, text):
        """A szöveg tintaszélessége a tervben (az utolsó betű utáni köz nélkül)."""
        text = self.normalize(text)
        if not text:
            return 0
        total = sum(self.space if ch == ' ' else self.glyphs[ch][0] for ch in text)
        adv, lsb, _, w, _, _ = self.glyphs[text[-1]]
        return total - (adv - lsb - w)

    def fit(self, text, max_width):
        text = self.normalize(text)
        while text and self.width(text) > max_width:
            text = text[:-1].rstrip()
        return text

    def wrap(self, text, max_width, max_lines):
        words, lines, current = self.normalize(text).split(), [], ''
        for word in words:
            candidate = (current + ' ' + word).strip()
            if self.width(candidate) <= max_width or not current:
                current = candidate
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
        if len(lines) > max_lines:
            lines = lines[:max_lines - 1] + [' '.join(lines[max_lines - 1:])]
        return [self.fit(line, max_width) for line in lines]

    def _render(self, text, fg, bg):
        height = self.ascent + self.descent
        masks = [0] * height
        pen = 1  # egy oszlop tartalék balra (a j szára alá nyúlik)
        for ch in text:
            if ch == ' ':
                pen += self.space
                continue
            adv, lsb, above, w, h, rows = self.glyphs[ch]
            top = self.ascent - above
            for r, bits in enumerate(rows):
                masks[top + r] |= bits << (pen + lsb)
            pen += adv
        sc = self.scale
        on, off = self.s.color(fg) * self.sx, self.s.color(bg) * self.sx
        cache, out = {}, []
        for mask in masks:
            row = cache.get(mask)
            if row is None:
                row = cache[mask] = b''.join(on if mask >> c & 1 else off for c in range(pen))
            out += [row] * sc
        return out

    def draw(self, x, baseline, text, fg, bg):
        """x, baseline: tervbeli képpont (800x600). Visszaadja a tintaszélességet."""
        text = self.normalize(text)
        if not text:
            return 0
        key = (text, fg, bg)
        rows = self.cache.get(key)
        if rows is None:
            if len(self.cache) > 400:
                self.cache.clear()
            rows = self.cache[key] = self._render(text, fg, bg)
        sc = self.scale
        self.s.blit_rows(self.ox + (x - 1) * self.sx, self.oy + (baseline - self.ascent) * sc, rows)
        return self.width(text)


class SoftFont(PixelFont):
    """CRT-betű: az eredeti bitmap betű tetszőleges méretre kicsinyítve, szürke
    élsimítással. A CRT framebuffere vízszintesen kétszer olyan sűrű (640 pont),
    ezért vízszintesen framebuffer-pixelben számolunk: fél méretnél ott az eredeti
    oszlopok megmaradnak, csak a magasság feleződik. Az analóg kép a szürke széleket
    simán összemossa, mint a terv (Figma) élsimított betűit."""
    LEVELS = 4

    def __init__(self, screen, name, upper=False, ratio=0.5):
        PixelFont.__init__(self, screen, name, upper)
        data = PixelFont._data[name]
        sx = self.sx
        hr = ratio * sx  # framebuffer-pixel / eredeti pixel vízszintesen
        self.ratio, self.hr = ratio, hr
        self.ascent = max(1, int(data['ascent'] * ratio + 0.999))
        self.descent = max(1, int(data['descent'] * ratio + 0.999))
        self.fb_space = max(sx, round(data['space'] * hr))
        self.soft = {}
        for ch, (adv, lsb, above, w, h, rows) in data['g'].items():
            top = (data['ascent'] - above) * ratio  # a betű teteje a sor tetejétől
            y0 = int(top)
            nh = max(1, int(top + h * ratio + 0.999) - y0)
            nw = max(1, int(w * hr + 0.999))
            grid = []
            for iy in range(nh):
                line = []
                for ix in range(nw):
                    ink = 0.0
                    for sy in range(h):
                        a, b = top + sy * ratio - y0, top + (sy + 1) * ratio - y0
                        oy = min(b, iy + 1) - max(a, iy)
                        if oy <= 0:
                            continue
                        for sxx in range(w):
                            if rows[sy] >> sxx & 1:
                                ox = min((sxx + 1) * hr, ix + 1) - max(sxx * hr, ix)
                                if ox > 0:
                                    ink += ox * oy
                    line.append(min(self.LEVELS, int(ink * self.LEVELS + 0.5)))
                grid.append(line)
            self.soft[ch] = (max(nw + 1, round(adv * hr)), round(lsb * hr), y0, grid)

    def fb_width(self, text):
        total = 0
        for ch in text:
            total += self.fb_space if ch == ' ' else self.soft[ch][0]
        if text and text[-1] != ' ':
            adv, lsb, _, grid = self.soft[text[-1]]
            total -= adv - lsb - len(grid[0])
        return total

    def width(self, text):
        text = self.normalize(text)
        return (self.fb_width(text) + self.sx - 1) // self.sx if text else 0

    def _render(self, text, fg, bg):
        height = self.ascent + self.descent
        pen = self.sx  # egy tervpixel tartalék balra
        width = pen + self.fb_width(text) + self.sx
        levels = [[0] * width for _ in range(height)]
        for ch in text:
            if ch == ' ':
                pen += self.fb_space
                continue
            adv, lsb, y0, grid = self.soft[ch]
            for iy, line in enumerate(grid):
                if 0 <= y0 + iy < height:
                    row = levels[y0 + iy]
                    for ix, level in enumerate(line):
                        if level and pen + lsb + ix < width:
                            row[pen + lsb + ix] = max(row[pen + lsb + ix], level)
            pen += adv
        n = self.LEVELS
        lut = [self.s.color(tuple((bg[i] * (n - k) + fg[i] * k) // n for i in range(3))) for k in range(n + 1)]
        return [b''.join(lut[v] for v in row) for row in levels]

    def draw(self, x, baseline, text, fg, bg):
        text = self.normalize(text)
        if not text:
            return 0
        key = (text, fg, bg)
        rows = self.cache.get(key)
        if rows is None:
            if len(self.cache) > 400:
                self.cache.clear()
            rows = self.cache[key] = self._render(text, fg, bg)
        self.s.blit_rows(self.ox + (x - 1) * self.sx, self.oy + baseline - self.ascent, rows)
        return self.width(text)


class SmallerFont(PixelFont):
    """A betű eggyel kisebb nagyítással, mint a felület (1024x768-on a felület 3x,
    ez a betű 2x: a rajz szerint a csempék darabszáma kisebb). Ugyanúgy pixelpontos:
    a helye tervpontban, a mérete framebuffer-pixelben számolódik."""

    def __init__(self, screen, name, upper=False):
        PixelFont.__init__(self, screen, name, upper)
        self.pos_scale, self.pos_sx = self.scale, self.sx
        if not crt_stretch(screen) and self.scale > 1:
            self.scale = self.sx = self.scale - 1

    def width(self, text):
        fb = PixelFont.width(self, text) * self.sx
        return (fb + self.pos_sx - 1) // self.pos_sx

    def fb_x(self, x):
        return self.ox + x * self.pos_sx

    def band_top(self, base):
        """A kisebb betűk nagybetű-teteje (framebuffer-pixel), hogy egy tervbeli
        7 pontos sáv (alapvonal: base) közepén legyenek."""
        band = 7 * self.pos_scale
        return self.oy + (base - 7) * self.pos_scale + (band - 7 * self.scale) // 2

    def draw_top(self, x, cap_top, text, fg, bg):
        """Rajz a nagybetű tetejéhez igazítva (cap_top: framebuffer-pixel)."""
        text = self.normalize(text)
        if not text:
            return 0
        key = (text, fg, bg)
        rows = self.cache.get(key)
        if rows is None:
            if len(self.cache) > 400:
                self.cache.clear()
            rows = self.cache[key] = self._render(text, fg, bg)
        self.s.blit_rows(self.fb_x(x) - self.sx, cap_top - (self.ascent - 7) * self.scale, rows)
        return self.width(text)

    def box(self, x, cap_top, text, rgb):
        """Kijelölés: a betűk mellett 4, fölöttük és alattuk 3 betűpixel."""
        g = self.scale
        w = PixelFont.width(self, text) * self.sx
        self.s.rect(self.fb_x(x) - 4 * self.sx, cap_top - 3 * g, w + 8 * self.sx, 13 * g, rgb)

    def draw(self, x, baseline, text, fg, bg):
        text = self.normalize(text)
        if not text:
            return 0
        key = (text, fg, bg)
        rows = self.cache.get(key)
        if rows is None:
            if len(self.cache) > 400:
                self.cache.clear()
            rows = self.cache[key] = self._render(text, fg, bg)
        self.s.blit_rows(self.ox + x * self.pos_sx - self.sx, self.oy + baseline * self.pos_scale - self.ascent * self.scale, rows)
        return self.width(text)


# ---- Konzol -----------------------------------------------------------------
class Console:
    """A MiSTer a gamepadot billentyűzetként is továbbadja: futás közben a konzol
    grafikus módban van, nem ír a képre, a végén mindent visszaállítunk."""
    KDSETMODE, KD_TEXT, KD_GRAPHICS = 0x4B3A, 0, 1

    def __init__(self):
        self.fd = self.saved = None
        self.graphics = False
        try:
            self.fd = 0 if os.isatty(0) else os.open('/dev/tty0', os.O_RDWR | os.O_NOCTTY)
        except OSError:
            return
        try:
            self.saved = termios.tcgetattr(self.fd)
            quiet = termios.tcgetattr(self.fd)
            quiet[3] &= ~(termios.ECHO | termios.ICANON)
            termios.tcsetattr(self.fd, termios.TCSANOW, quiet)
        except termios.error:
            pass
        try:
            fcntl.ioctl(self.fd, self.KDSETMODE, self.KD_GRAPHICS)
            self.graphics = True
        except OSError:
            pass
        try:
            os.write(self.fd, b'\033[?25l')
        except OSError:
            pass

    def reassert(self):
        """A rendszerindítás végén a konzolt más programok is állíthatják."""
        if self.fd is not None and self.graphics:
            try:
                fcntl.ioctl(self.fd, self.KDSETMODE, self.KD_GRAPHICS)
            except OSError:
                pass

    def restore(self):
        if self.fd is None:
            return
        if self.graphics:
            try:
                fcntl.ioctl(self.fd, self.KDSETMODE, self.KD_TEXT)
            except OSError:
                pass
        try:
            termios.tcflush(self.fd, termios.TCIFLUSH)
            if self.saved:
                termios.tcsetattr(self.fd, termios.TCSANOW, self.saved)
            os.write(self.fd, b'\033[?25h')
        except (termios.error, OSError):
            pass


# ---- Virtuális billentyűzet (bekapcsoláskori indításhoz) -------------------
VIRTUAL_KEYBOARD = 'dosi-dosi-keyboard'
MISTER_UINPUT = 'MiSTer virtual input'  # a MiSTer saját eszköze: sosem foglalja le
KEY_F9 = 67
KEY_F12 = 88


def device_name(path):
    try:
        with open('/sys/class/input/%s/device/name' % os.path.basename(path)) as f:
            return f.read().strip()
    except OSError:
        return ''


class VirtualKeyboard:
    """uinput-eszköz, amellyel F9-et „nyomunk”: a menümagban ez kapcsol a Linux-
    képernyőre (ide rajzol a menü), és ugyanez kapcsol vissza a gyári menüre."""
    UI_SET_EVBIT, UI_SET_KEYBIT, UI_DEV_CREATE, UI_DEV_DESTROY = 0x40045564, 0x40045565, 0x5501, 0x5502

    def __init__(self):
        self.path = None
        self.fd = os.open('/dev/uinput', os.O_WRONLY | os.O_NONBLOCK)
        fcntl.ioctl(self.fd, self.UI_SET_EVBIT, 1)  # EV_KEY
        for key in (KEY_F9, KEY_F12):
            fcntl.ioctl(self.fd, self.UI_SET_KEYBIT, key)
        # struct uinput_user_dev: név[80], id (4×u16), ff_effects_max, abs-tömbök
        name = VIRTUAL_KEYBOARD.encode().ljust(80, b'\0')
        # input_id: bustype (BUS_USB), vendor, product, version; utána ff_effects_max
        os.write(self.fd, name + struct.pack('4HI', 3, 0x1, 0x1, 1, 0) + bytes(4 * 64 * 4))
        fcntl.ioctl(self.fd, self.UI_DEV_CREATE)
        for _ in range(40):  # az új /dev/input/eventN megjelenése
            time.sleep(0.05)
            self.path = next((p for p in glob.glob('/dev/input/event*') if device_name(p) == VIRTUAL_KEYBOARD), None)
            if self.path:
                break

    def opened_by_mister(self, timeout=15):
        """Megvárja, míg a MiSTer fő programja megnyitja az eszközt (különben az F9
        elveszne). A /proc/<pid>/fd alatt látszik, mely fájlok vannak nyitva."""
        deadline = time.time() + timeout
        while time.time() < deadline:
            for comm in glob.glob('/proc/[0-9]*/comm'):
                try:
                    with open(comm) as f:
                        if f.read().strip() != 'MiSTer':
                            continue
                    fd_dir = os.path.join(os.path.dirname(comm), 'fd')
                    if any(os.readlink(os.path.join(fd_dir, n)) == self.path for n in os.listdir(fd_dir)):
                        return True
                except OSError:
                    continue
            time.sleep(0.05)
        return False

    def press(self, code):
        event = struct.Struct('llHHi')
        for value in (1, 0):
            os.write(self.fd, event.pack(0, 0, 1, code, value) + event.pack(0, 0, 0, 0, 0))
            time.sleep(0.08)

    def close(self):
        try:
            fcntl.ioctl(self.fd, self.UI_DEV_DESTROY)
            os.close(self.fd)
        except OSError:
            pass


class KeyProxy(VirtualKeyboard):
    """Ha a lefordított előfutár fut, ő nyomja meg a billentyűket (a csövön kérjük):
    így nem jön létre új bemeneti eszköz, ami a MiSTer-t a váltás után visszavinné
    a gyári menüre (ezt csinálta, amikor a menü a saját billentyűzetét létrehozta)."""

    def __init__(self):
        self.fd = None
        self.path = next((p for p in glob.glob('/dev/input/event*')
                          if device_name(p) == 'dosi-dosi-fast'), None)

    def press(self, code):
        fd = os.open(KEY_PIPE, os.O_WRONLY | os.O_NONBLOCK)
        try:
            os.write(fd, b'%d\n' % code)
        finally:
            os.close(fd)
        time.sleep(0.15)  # a nyomás és felengedés ideje az előfutárnál


def make_keyboard():
    """Az előfutár csöve, ha él; különben a saját virtuális billentyűzetünk."""
    deadline = time.time() + 3
    while fast_switch_running() and time.time() < deadline:
        if os.path.exists(KEY_PIPE):
            proxy = KeyProxy()
            if proxy.path:
                log('Using the fast switch for key presses.')
                return proxy
        time.sleep(0.02)
    return VirtualKeyboard()


def core_name():
    try:
        with open('/tmp/CORENAME') as f:
            return f.read().strip()
    except OSError:
        return ''


def wait_for_mister(timeout=120):
    """Bekapcsoláskor megvárjuk, míg a MiSTer betöltötte a menümagot: ilyenkor
    a /tmp/CORENAME tartalma MENU (ezt a MiSTer fő programja írja)."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if core_name().upper() == 'MENU' and os.path.exists(COMMAND_PIPE):
            return True
        time.sleep(0.2)
    return False


def mister_released_input(skip=()):
    """A gyári menü kizárólagosan lefoglalja a bemeneti eszközöket; a Linux-
    képernyőre váltáskor elengedi őket. Ha egy valódi eszközt le tudunk
    foglalni, az átváltás megtörtént. None: nincs mit vizsgálni."""
    tested = False
    for path in sorted(glob.glob('/dev/input/event*')):
        if device_name(path) in (VIRTUAL_KEYBOARD, MISTER_UINPUT, 'dosi-dosi-fast') or path in skip:
            continue  # ezeket a MiSTer amúgy sem foglalja le (vagy mi foglaltuk le)
        try:
            fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
        except OSError:
            continue
        try:
            fcntl.ioctl(fd, Input.EVIOCGRAB, 1)
            fcntl.ioctl(fd, Input.EVIOCGRAB, 0)
            return True
        except OSError:
            tested = True
        finally:
            os.close(fd)
    return False if tested else None


# Ha váltáskor még nem volt ellenőrizhető eszköz (hidegindítás után a USB később
# jelenik meg), a menü később, az eszközök megjelenése után még ellenőrzi a váltást.
SWITCH_UNCHECKED = {'value': False}


def switch_to_linux_screen(keyboard, attempts=4, skip=()):
    for attempt in range(1, attempts + 1):
        keyboard.press(KEY_F9)
        log('F9 sent (attempt %d).' % attempt)
        for _ in range(5):  # fél mp: ha addig nem váltott, újra
            time.sleep(0.1)
            released = mister_released_input(skip)
            if released is None:
                log('No input device to check, assuming the switch worked (checked again later).')
                SWITCH_UNCHECKED['value'] = True
                return True
            if released:
                log('Switched to the Linux screen.')
                return True
    return False


# ---- Bemenet ----------------------------------------------------------------
class Input:
    EVENT = struct.Struct('llHHi')
    KEYS = {
        103: 'up', 108: 'down', 105: 'left', 106: 'right', 28: 'ok', 96: 'ok', 1: 'back',
        544: 'up', 545: 'down', 546: 'left', 547: 'right',
        304: 'ok', 305: 'back', 288: 'ok', 289: 'back',
    }
    DIRECTIONS = ('up', 'down', 'left', 'right')
    REPEAT_DELAY, REPEAT_RATE, DUPLICATE = 0.4, 0.09, 0.15

    EVIOCGRAB = 0x40044590

    def __init__(self, grab=False):
        """grab: kizárólagos használat, hogy a gombnyomás ne jusson el a háttérben
        futó Linux-konzolhoz (ott egy Enter parancsot futtatna)."""
        self.devices = {}
        self.grabbed = set()  # az általunk lefoglalt eszközök útvonala
        paths = sorted(glob.glob('/dev/input/event*'))
        # Ha a MiSTer a kontrollert a saját gombkiosztásod szerint billentyűzetként
        # továbbítja („MiSTer virtual input”), csak ezt és a billentyűzeteket
        # olvassuk: így nincs dupla lépés, és minden gomb a beállításod szerint megy.
        forwarded = any(device_name(p) == MISTER_UINPUT for p in paths)
        for path in paths:
            if device_name(path) == VIRTUAL_KEYBOARD:
                continue
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            if forwarded and not self._has_key(fd, 28):
                os.close(fd)  # kontroller: a MiSTer továbbítja
                continue
            # Csak a billentyűzetszerű eszközöket foglaljuk le (a MiSTer saját
            # virtuális billentyűzetét is): ezek nyomásai jutnának el a háttérben
            # futó konzolhoz. A kontrollert szabadon hagyjuk, hogy a MiSTer a saját
            # gombkiosztásod szerint billentyűvé fordítsa (A -> Enter, B -> Esc).
            if grab and self._has_key(fd, 28):
                try:
                    fcntl.ioctl(fd, self.EVIOCGRAB, 1)
                    self.grabbed.add(path)
                except OSError:
                    pass
            self.devices[fd] = ({code: self._range(fd, code) for code in (0, 1, 16, 17)}, {})
        self.held = {}   # (fd, forrás) -> [irány, következő ismétlés ideje]
        self.last = (None, None, 0.0)

    @staticmethod
    def _has_key(fd, code):
        size = 0x300 // 8  # KEY_CNT bit
        request = (2 << 30) | (size << 16) | (ord('E') << 8) | (0x20 + 1)  # EVIOCGBIT(EV_KEY)
        try:
            bits = fcntl.ioctl(fd, request, bytes(size))
        except OSError:
            return False
        return bool(bits[code // 8] & (1 << (code % 8)))

    def close(self):
        for fd in list(self.devices):
            try:
                os.close(fd)  # a lefoglalás is megszűnik
            except OSError:
                pass
        self.devices = {}

    @staticmethod
    def _range(fd, code):
        request = (2 << 30) | (24 << 16) | (ord('E') << 8) | (0x40 + code)
        try:
            values = struct.unpack('6i', fcntl.ioctl(fd, request, bytes(24)))
            return values[1], values[2]
        except OSError:
            return None

    def _accept(self, fd, action, now):
        last_fd, last_action, last_time = self.last
        # Ugyanaz a mozdulat egy másik eszközről röviddel később: a továbbított másolat.
        if action == last_action and fd != last_fd and now - last_time < self.DUPLICATE:
            return None
        self.last = (fd, action, now)
        return action

    def poll(self, timeout):
        actions = []
        ready, _, _ = select.select(list(self.devices), [], [], timeout)
        now = time.time()
        for fd in ready:
            ranges, state = self.devices[fd]
            try:
                data = os.read(fd, self.EVENT.size * 64)
            except OSError:
                continue
            for offset in range(0, len(data) - self.EVENT.size + 1, self.EVENT.size):
                _, _, kind, code, value = self.EVENT.unpack_from(data, offset)
                if kind == 1:
                    action = self.KEYS.get(code)
                    if not action:
                        continue
                    if value == 1:
                        if action in self.DIRECTIONS:
                            self.held[(fd, code)] = [action, now + self.REPEAT_DELAY]
                        accepted = self._accept(fd, action, now)
                        if accepted:
                            actions.append(accepted)
                    elif value == 0:
                        self.held.pop((fd, code), None)
                elif kind == 3 and ranges.get(code):
                    low, high = ranges[code]
                    if high <= low:
                        continue
                    quarter = (high - low) / 4
                    direction = -1 if value <= low + quarter else 1 if value >= high - quarter else 0
                    if state.get(code) == direction:
                        continue
                    state[code] = direction
                    key = (fd, 'abs', code in (0, 16))
                    if direction:
                        horizontal = code in (0, 16)
                        action = ('left' if direction < 0 else 'right') if horizontal else (
                            'up' if direction < 0 else 'down')
                        self.held[key] = [action, now + self.REPEAT_DELAY]
                        accepted = self._accept(fd, action, now)
                        if accepted:
                            actions.append(accepted)
                    else:
                        self.held.pop(key, None)
        for key, entry in list(self.held.items()):
            fd = key[0]
            if now >= entry[1]:
                entry[1] = now + self.REPEAT_RATE
                accepted = self._accept(fd, entry[0], now)
                if accepted:
                    actions.append(accepted)
        return actions


# ---- Adatok -----------------------------------------------------------------
def read_new():
    try:
        with open(NEW_LIST, encoding='utf-8', errors='surrogateescape') as f:
            return {line.rstrip('\n') for line in f if line.strip()}
    except OSError:
        return set()


def mark_seen(paths):
    paths = set(paths)
    fresh = read_new()
    if not fresh & paths:
        return
    tmp = NEW_LIST + '.menu'
    try:
        with open(tmp, 'w', encoding='utf-8', errors='surrogateescape') as f:
            for line in sorted(fresh - paths):
                f.write(line + '\n')
        os.replace(tmp, NEW_LIST)
    except OSError as error:
        log('Could not write the new-items list: %r' % (error,))


def launch(path):
    if '\n' in path or '\r' in path:
        raise RuntimeError('path contains a line break')
    fd = os.open(COMMAND_PIPE, os.O_WRONLY | os.O_NONBLOCK)
    try:
        os.write(fd, ('load_core %s\n' % path).encode('utf-8', 'surrogateescape'))
    finally:
        os.close(fd)


def load_settings():
    try:
        with open(SETTINGS, encoding='utf-8') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_setting(key, value):
    data = load_settings()
    data[key] = value
    try:
        os.makedirs(os.path.dirname(SETTINGS), exist_ok=True)
        tmp = SETTINGS + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, SETTINGS)
        if key not in INTERNAL_SETTINGS:
            export_user_ini()
        return True
    except OSError as error:
        log('Could not save settings: %r' % (error,))
        return False


# Belső adatok: ezek nem kerülnek a dosi-dosi.ini-be, és nem is írják újra.
INTERNAL_SETTINGS = ('ini_originals', 'ini_originals_multi', 'ini_originals_menu', 'samba_original', 'timezone_original',
                     'video_pending', 'user_ini_hash')


def load_hidden():
    return set(load_settings().get('hidden', []))


def save_hidden(hidden):
    return save_setting('hidden', sorted(hidden))


def show_every_system():
    return bool(load_settings().get('show_every_system', False))


def has_games(system):
    """Van-e játék a rendszerben. Ami nincs megszámolva (vagy a számolás hibát
    adott), az sem látszik: csak biztosan játékot tartalmazó rendszer kerül ki.
    A csak magot indító rendszereknek nincs játéklistájuk."""
    if system['type'] == 'core':
        return False
    count = GAME_COUNTS.get(system['id'], (None,))[0]
    return bool(count)


def arrangement():
    """A rendszerek sorrendje: 'abc' (név szerint) vagy 'games' (a legtöbb játék elöl)."""
    return 'games' if load_settings().get('arrange') == 'games' else 'abc'


def arrange(systems):
    if arrangement() == 'games':
        def key(system):
            count = GAME_COUNTS.get(system['id'], (None,))[0]
            return (-(count or 0), system['name'].lower())
        return sorted(systems, key=key)
    return sorted(systems, key=lambda system: system['name'].lower())


def arcade_clones_shown():
    return bool(load_settings().get('arcade_clones', False))


PRETTY = {
    'MegaDrive': 'Megadrive', 'Genesis': 'Megadrive', 'TurboGrafx16': 'TurboGrafx-16',
    'Gameboy': 'Game Boy', 'GBA': 'GBA', 'Gameboy2P': 'Game Boy (2P)',
    'GBA2P': 'GBA (2P)', 'PSX': 'PS', 'SMS': 'Master System', 'Nintendo64': 'N64',
    'Atari2600': 'Atari 2600', 'Atari7800': 'Atari 7800', 'Atari5200': 'Atari 5200',
    'MegaCD': 'Mega CD', 'S32X': '32X', 'NeoGeo': 'Neo Geo', 'Minimig': 'Amiga',
    'ao486': 'PC (ao486)', 'C64': 'Commodore 64', 'C16': 'Commodore 16', 'VIC20': 'VIC-20',
    'ZX-Spectrum': 'ZX Spectrum', 'ColecoVision': 'ColecoVision', 'WonderSwan': 'WonderSwan',
}
GAME_DIRS = {'MegaDrive': ['MegaDrive', 'Genesis'], 'Genesis': ['Genesis', 'MegaDrive'],
             'TurboGrafx16': ['TGFX16'], 'Minimig': ['Amiga'], 'ao486': ['AO486'],
             'Gameboy2P': ['GameBoy'], 'GBA2P': ['GBA']}


def names_txt():
    """A MiSTer saját names.txt-je (ha van): „rbfnév: Szép név” sorok."""
    names = {}
    try:
        with open(os.path.join(ROOT, 'names.txt'), encoding='utf-8', errors='replace') as f:
            for line in f:
                if ':' in line and not line.lstrip().startswith('#'):
                    key, value = line.split(':', 1)
                    if key.strip() and value.strip():
                        names[key.strip().lower()] = value.strip()
    except OSError:
        pass
    return names


def list_files(folder, extensions, recursive=False):
    """Fájlok kiterjesztés szerint. scandir: a fájltípus a könyvtárbejegyzésből
    jön, nem kell fájlonként külön lekérdezni (SD-kártyán ez sokat számít)."""
    found, pending = [], [folder]
    while pending:
        current = pending.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith('.'):
                continue
            if entry.is_dir():
                if recursive:
                    pending.append(entry.path)
            elif os.path.splitext(entry.name)[1].lower() in extensions:
                found.append(entry.path)
    return found


def game_entries(paths, fresh):
    games, real_dirs = [], {}
    for path in paths:
        folder = os.path.dirname(path)
        if folder not in real_dirs:  # mappánként egyszer, nem fájlonként
            real_dirs[folder] = os.path.realpath(folder)
        real = os.path.join(real_dirs[folder], os.path.basename(path))
        games.append({'name': os.path.splitext(os.path.basename(path))[0], 'path': real,
                      'new': real in fresh})
    games.sort(key=lambda g: (not g['new'], g['name'].lower()))
    return games


def count_new(fresh, files=(), folders=()):
    count = sum(1 for f in files if f in fresh)
    for folder in folders:
        prefix = folder.rstrip('/') + '/'
        count += sum(1 for f in fresh if f.startswith(prefix))
    return count


_catalog = None


def catalog():
    global _catalog
    if _catalog is None:
        _catalog = json.loads(zlib.decompress(base64.b64decode(CATALOG_DATA)).decode())
    return _catalog


def normalize(text):
    return re.sub(r'[^a-z0-9]', '', text.lower())


_by_core = None


def catalog_for_core(base):
    """A maghoz tartozó katalógusrendszerek; a mag saját rendszere áll elöl."""
    global _by_core
    if _by_core is None:
        _by_core = {}
        for system_id, entry in catalog().items():
            for n in [entry[0]] + entry[1]:
                _by_core.setdefault(os.path.basename(n).lower(), []).append(system_id)
    key = base.lower()
    found = list(_by_core.get(key, []))
    found.sort(key=lambda i: (i.lower() != key, i))
    return found


def catalog_for_mgl(stem):
    key = normalize(stem)
    return [i for i, e in catalog().items() if normalize(i) == key or (e[2] and normalize(e[2]) == key)]


def xml_escape(text):
    return text.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')


def romset_names(folder):
    """A NeoGeo romsets.xml-jéből: rövid név -> teljes cím (ha van ilyen fájl)."""
    names = {}
    try:
        files = [f for f in os.listdir(folder) if f.lower().endswith('.xml')]
    except OSError:
        return names
    for name in files:
        try:
            with open(os.path.join(folder, name), encoding='utf-8', errors='replace') as f:
                text = f.read()
        except OSError:
            continue
        for tag in re.findall(r'<romset\b[^>]*>', text):
            attrs = dict(re.findall(r'(\w+)="([^"]*)"', tag))
            if attrs.get('name') and attrs.get('altname'):
                names[attrs['name'].lower()] = attrs['altname'].replace('&amp;', '&')
    return names


def core_games(system, fresh):
    """A mag ROM-jai a games mappából (ZIP-ek belsejéből is), mindegyikhez a
    megfelelő indítási adat. Második érték: mit talált (a hibakereséshez)."""
    try:
        game_dirs = {d.lower(): os.path.join(ROOT, 'games', d) for d in os.listdir(os.path.join(ROOT, 'games'))}
    except OSError:
        game_dirs = {}
    games, seen_paths, counted = [], set(), set()
    report = {'folders': [], 'missing': [], 'types': {}}

    def add(path, display, sub, system_id, slot, is_new):
        if path in seen_paths:
            return
        seen_paths.add(path)
        games.append({'name': os.path.splitext(display)[0], 'path': path, 'sub': sub,
                      'system': system_id, 'mgl': slot[1], 'new': is_new})

    for system_id in system['catalog']:
        rbf, _, _, _, folders, slots = catalog()[system_id]
        match = lambda lower: next((sl for sl in slots if any(lower.endswith(e) for e in sl[0])), None)
        for folder in folders:
            base = game_dirs.get(folder.lower())
            if not base:
                if 'games/' + folder not in report['missing']:
                    report['missing'].append('games/' + folder)
                continue
            base = os.path.realpath(base)  # egyszer mappánként, nem fájlonként
            titles = romset_names(base) if system_id in ZIP_IS_GAME else {}
            first_visit = base not in counted
            counted.add(base)
            if first_visit:
                report['folders'].append('games/' + os.path.basename(base))
            for root, dirs, files in os.walk(base):
                dirs[:] = sorted(d for d in dirs if not d.startswith('.'))
                rel = os.path.relpath(root, base)
                folder_sub = None if rel == '.' else rel.replace(os.sep, ' / ')
                for name in files:
                    if name.startswith('.'):
                        continue
                    lower = name.lower()
                    ext = os.path.splitext(lower)[1] or '(nincs)'
                    if first_visit:
                        report['types'][ext] = report['types'].get(ext, 0) + 1
                    path = os.path.join(root, name)
                    if lower.endswith('.zip') and system_id in ZIP_IS_GAME:
                        slot = match(lower)
                        title = titles.get(lower[:-4])
                        add(path, (title + '.zip') if title else name,
                            ' / '.join(p for p in (folder_sub, None if not title else name[:-4]) if p) or None,
                            system_id, slot, path in fresh)
                        continue
                    if lower.endswith('.zip'):
                        import zipfile  # csak ZIP-es listánál kell
                        # A MiSTer a ZIP-en belüli fájlt is betölti: …/csomag.zip/játék.nes
                        try:
                            with zipfile.ZipFile(path) as archive:
                                members = archive.namelist()
                        except (OSError, zipfile.BadZipFile, RuntimeError) as error:
                            log('Cannot read ZIP %s: %r' % (path, error))
                            continue
                        zip_new = path in fresh
                        zip_label = name[:-4]
                        for member in members:
                            if member.endswith('/') or os.path.basename(member).startswith('.'):
                                continue
                            slot = match(member.lower())
                            if slot is None or slot[1] is None:
                                continue
                            inner = os.path.dirname(member)
                            sub = ' / '.join(p for p in (folder_sub, zip_label, inner.replace('/', ' / ')) if p)
                            add(path + '/' + member, os.path.basename(member), sub, system_id, slot, zip_new)
                        continue
                    slot = match(lower)
                    if slot is not None:
                        # Saját mappájában lévő játéknál a mappanév ugyanaz, mint a cím.
                        sub = None if folder_sub and os.path.basename(root) == os.path.splitext(name)[0] else folder_sub
                        add(path, name, sub, system_id, slot, path in fresh)
    games.sort(key=lambda g: (not g['new'], g['name'].lower()))
    return games, report


def empty_message(report):
    if not report['folders']:
        wanted = ', '.join(dict.fromkeys(report['missing'])) or '?'
        return 'Games folder not found. Looked for: %s.' % wanted
    types = sorted(report['types'].items(), key=lambda kv: -kv[1])[:6]
    found = ', '.join('%s (%d)' % kv for kv in types) or 'semmit'
    return 'No launchable games in %s. Files found: %s.' % (
        ', '.join(dict.fromkeys(report['folders'])), found)


# Magbeállítás a fájlnév régiójelöléséből (No-Intro/Redump: „(Europe)”, „(USA, Europe)”).
# rendszer -> (a mag beállításának neve, {régió a névben: érték a magban}, alapérték)
REGION_OPTIONS = {
    'Saturn': ('Region', {'japan': 'Japan', 'usa': 'USA', 'europe': 'Europe', 'brazil': 'Brazil',
                          'korea': 'Korea', 'asia': 'Asia', 'taiwan': 'Taiwan', 'world': 'Auto',
                          'germany': 'Europe', 'france': 'Europe', 'spain': 'Europe', 'italy': 'Europe',
                          'uk': 'Europe', 'australia': 'Europe', 'netherlands': 'Europe', 'sweden': 'Europe'},
               'Auto'),
}


def region_from_name(path, regions, default):
    """Az első zárójeles csoport, amelyben régiónév van; abból az első régió."""
    for part in reversed(path.split('/')):  # a fájlnév előbb, aztán a mappák
        for group in re.findall(r'\(([^)]*)\)', part):
            for item in group.split(','):
                value = regions.get(item.strip().lower())
                if value:
                    return value
    return default


def mgl_path(rbf, setname, path):
    """Az MGL a fájlt a mag saját games-mappájához képest várja (pl. games/SNES),
    ZIP-en belül is: „csomag.zip/játék.smc”. Más mappában lévő fájlhoz ../ kell."""
    home = setname or os.path.basename(rbf)
    games = os.path.join(ROOT, 'games')
    try:
        home_dir = next((os.path.join(games, d) for d in os.listdir(games) if d.lower() == home.lower()),
                        os.path.join(games, home))
    except OSError:
        home_dir = os.path.join(games, home)
    return os.path.relpath(path, os.path.realpath(home_dir))


def game_mgl(system, game):
    rbf_name, _, setname, same_dir, _, _ = catalog()[game['system']]
    rbf = system.get('rbf') or rbf_name
    method, delay, index, reset_delay, reset_hold = game['mgl']
    lines = ['<mistergamedescription>', '\t<rbf>%s</rbf>' % xml_escape(rbf)]
    if setname:
        lines.append('\t<setname%s>%s</setname>' % (' same_dir="1"' if same_dir else '', xml_escape(setname)))
    region = REGION_OPTIONS.get(game['system'])
    if region:
        name, regions, default = region
        lines.append('\t<option name="%s" value="%s"/>' % (
            xml_escape(name), xml_escape(region_from_name(game['path'], regions, default))))
    lines.append('\t<file delay="%d" type="%s" index="%d" path="%s"/>'
                 % (delay, method, index, xml_escape(mgl_path(rbf, setname, game['path']))))
    if reset_delay:
        lines.append('\t<reset delay="%d" hold="%d"/>' % (reset_delay, reset_hold))
    lines.append('</mistergamedescription>')
    return '\n'.join(lines) + '\n'


def launch_game(system, game):
    if game['mgl'] is None:
        launch(game['path'])
        return
    os.makedirs(os.path.dirname(LAUNCH_MGL), exist_ok=True)
    with open(LAUNCH_MGL, 'w', encoding='utf-8', errors='surrogateescape') as f:
        f.write(game_mgl(system, game))
    launch(LAUNCH_MGL)


_systems_cache = None


def cached_systems():
    """Az előkészítéskor felmért rendszerlista (egyszer használható)."""
    global _systems_cache
    systems, _systems_cache = _systems_cache, None
    return systems or find_systems()


def find_systems():
    """Minden rendszer egy szinten: Arcade, konzolok, számítógépek, DOS Games."""
    fresh, pretty, systems = read_new(), names_txt(), []
    arcade = os.path.join(ROOT, '_Arcade')
    if os.path.isdir(arcade):
        # Az „Új” számhoz elég az újdonságlistát nézni: nem kell minden MRA-t lekérdezni.
        arcade_real = os.path.realpath(arcade)
        new = sum(1 for f in fresh if f.lower().endswith('.mra') and os.path.dirname(f) == arcade_real)
        systems.append({'id': 'arcade', 'name': 'Arcade', 'kind': 'Arcade', 'type': 'list',
                        'folder': arcade, 'ext': {'.mra'}, 'recursive': False, 'new': new})
    try:
        game_dirs = {d.lower(): os.path.join(ROOT, 'games', d) for d in os.listdir(os.path.join(ROOT, 'games'))}
    except OSError:
        game_dirs = {}
    for folder, kind in (('_Console', 'Console'), ('_Computer', 'Computer')):
        cores = {}
        for path in list_files(os.path.join(ROOT, folder), {'.rbf', '.mgl'}):
            stem, ext = os.path.splitext(os.path.basename(path))
            base = re.sub(r'_\d{8}[a-z]?$', '', stem) if ext.lower() == '.rbf' else stem
            if base not in cores or path > cores[base]:  # azonos magból a legújabb
                cores[base] = path
        for base, path in cores.items():
            real = os.path.realpath(path)
            dirs = [game_dirs[d.lower()] for d in GAME_DIRS.get(base, []) + [base] if d.lower() in game_dirs]
            dirs = [os.path.realpath(d) for d in dict.fromkeys(dirs)]
            is_mgl = path.lower().endswith('.mgl')
            ids = catalog_for_mgl(base) if is_mgl else catalog_for_core(base)
            if ids:
                folders = {f.lower() for i in ids for f in catalog()[i][4]}
                dirs = [os.path.realpath(game_dirs[f]) for f in folders if f in game_dirs] or dirs
            systems.append({
                'id': folder[1:].lower() + ':' + base,
                'name': pretty.get(base.lower()) or PRETTY.get(base) or base.replace('_', ' '),
                'kind': kind, 'type': 'games' if ids else 'core', 'path': real, 'game_dirs': dirs,
                'catalog': ids, 'rbf': None if is_mgl else folder + '/' + base,
                'core_new': real in fresh, 'new': count_new(fresh, [real], dirs)})
    dos = os.path.join(ROOT, '_DOS Games')
    if os.path.isdir(dos):
        prefix = os.path.realpath(dos) + '/'
        new = sum(1 for f in fresh if f.startswith(prefix) and f.lower().endswith(('.mgl', '.mra')))
        systems.append({'id': 'dos', 'name': 'DOS', 'kind': 'DOS', 'type': 'list',
                        'folder': dos, 'ext': {'.mgl', '.mra'}, 'recursive': True, 'new': new})
    order = {'Arcade': 0, 'Console': 1, 'Computer': 2, 'DOS': 3}
    systems.sort(key=lambda s: (order[s['kind']], s['name'].lower()))
    return systems


def utilities():
    fresh, items = read_new(), []
    for path in sorted(list_files(os.path.join(ROOT, '_Utility'), {'.rbf', '.mgl', '.mra'}),
                       key=lambda p: os.path.basename(p).lower()):
        stem, ext = os.path.splitext(os.path.basename(path))
        name = re.sub(r'_\d{8}[a-z]?$', '', stem).replace('_', ' ')
        real = os.path.realpath(path)
        items.append({'name': name, 'path': real, 'new': real in fresh})
    return items


# ---- Menü -------------------------------------------------------------------
BOXART = os.path.join(STATE_DIR, 'boxart')
BOXART_SIZE = 0.6  # a borító a jobb oldali panel ekkora része


def safe_name(name):
    """Fájlnévben tiltott karakterek: a libretro is _ jelre cseréli őket."""
    return ''.join('_' if c in '&*/:`<>?\\|"' else c for c in name)


def system_folder(system):
    return {'arcade': 'Arcade', 'dos': 'DOS'}.get(system['id'], system['id'].split(':')[-1])


def boxart_path(system, name):
    return os.path.join(BOXART, system_folder(system), safe_name(name) + '.png')


def logo_path(system, name):
    """A játék logója (libretro Named_Logos, a gyűjtők „marquee”-nek is hívják)."""
    return os.path.join(BOXART, system_folder(system), 'logos', safe_name(name) + '.png')


class Images:
    """PNG-borítók betöltése és átméretezése. A MiSTer fő programja az Imlib2-t
    használja a háttérképhez, így az a gépen van: ctypes-szal hívjuk (gyors, C).
    Ha nincs, a PIL-t próbáljuk; ha az sincs, nincs kép (szöveg marad)."""
    lib = None
    tried = False
    cache = {}
    order = []

    @classmethod
    def _imlib(cls):
        if cls.tried:
            return cls.lib
        cls.tried = True
        try:
            import ctypes
            for name in ('libImlib2.so.1', 'libImlib2.so', '/usr/lib/libImlib2.so.1', '/usr/lib/libImlib2.so'):
                try:
                    lib = ctypes.CDLL(name)
                    break
                except OSError:
                    lib = None
            if lib is None:
                raise OSError('libImlib2 nem található')
            p, i = ctypes.c_void_p, ctypes.c_int
            lib.imlib_load_image.restype, lib.imlib_load_image.argtypes = p, [ctypes.c_char_p]
            lib.imlib_context_set_image.argtypes = [p]
            lib.imlib_image_get_width.restype = i
            lib.imlib_image_get_height.restype = i
            lib.imlib_create_cropped_scaled_image.restype = p
            lib.imlib_create_cropped_scaled_image.argtypes = [i, i, i, i, i, i]
            lib.imlib_image_get_data_for_reading_only.restype = p
            lib.imlib_set_cache_size.argtypes = [i]
            lib.imlib_set_cache_size(0)
            lib.imlib_context_set_anti_alias.argtypes = [ctypes.c_int]  # C-ben char: regiszterben int-ként megy
            lib.imlib_context_set_anti_alias(1)
            # Átlátszó képek (logók) fekete háttérre keverése.
            lib.imlib_create_image.restype, lib.imlib_create_image.argtypes = p, [i, i]
            lib.imlib_image_set_has_alpha.argtypes = [ctypes.c_int]
            lib.imlib_context_set_color.argtypes = [i, i, i, i]
            lib.imlib_image_fill_rectangle.argtypes = [i, i, i, i]
            lib.imlib_context_set_blend.argtypes = [ctypes.c_int]
            lib.imlib_blend_image_onto_image.argtypes = [p, ctypes.c_int, i, i, i, i, i, i, i, i]
            cls.lib = lib
            log('Images: Imlib2 OK.')
        except Exception as error:  # noqa: BLE001
            log('Images: Imlib2 unavailable (%r), trying PIL.' % (error,))
        return cls.lib

    @classmethod
    def load(cls, path, max_w, max_h, on_black=False):
        """(szélesség, magasság, BGRA-bájtok) vagy None; arányosan a dobozba illesztve.
        on_black: az átlátszó részek fekete háttérre keverve (logók)."""
        key = (path, max_w, max_h, on_black)
        if key in cls.cache:
            return cls.cache[key]
        result = None
        if os.path.exists(path):
            try:
                if cls._imlib():
                    result = cls._load_imlib(path, max_w, max_h, on_black)
                else:
                    result = cls._load_pil(path, max_w, max_h, on_black)
            except Exception as error:  # noqa: BLE001
                log('Image error %s: %r' % (path, error))
        cls.cache[key] = result
        cls.order.append(key)
        if len(cls.order) > 24:
            cls.cache.pop(cls.order.pop(0), None)
        return result

    @staticmethod
    def _fit(w, h, max_w, max_h):
        scale = min(max_w / w, max_h / h)
        return max(1, int(w * scale)), max(1, int(h * scale))

    @classmethod
    def _load_imlib(cls, path, max_w, max_h, on_black=False):
        import ctypes
        lib = cls.lib
        image = lib.imlib_load_image(path.encode('utf-8', 'surrogateescape'))
        if not image:
            return None
        lib.imlib_context_set_image(image)
        w, h = lib.imlib_image_get_width(), lib.imlib_image_get_height()
        dw, dh = cls._fit(w, h, max_w, max_h)
        if on_black:  # fekete kép, rá az átméretezett logó keverve (egyetlen C-hívás)
            scaled = lib.imlib_create_image(dw, dh)
            if scaled:
                lib.imlib_context_set_image(scaled)
                lib.imlib_image_set_has_alpha(0)
                lib.imlib_context_set_color(0, 0, 0, 255)
                lib.imlib_image_fill_rectangle(0, 0, dw, dh)
                lib.imlib_context_set_blend(1)
                lib.imlib_blend_image_onto_image(image, 0, 0, 0, w, h, 0, 0, dw, dh)
            lib.imlib_context_set_image(image)
        else:
            scaled = lib.imlib_create_cropped_scaled_image(0, 0, w, h, dw, dh)
        lib.imlib_free_image()
        if not scaled:
            return None
        lib.imlib_context_set_image(scaled)
        data = ctypes.string_at(lib.imlib_image_get_data_for_reading_only(), dw * dh * 4)
        lib.imlib_free_image()
        return dw, dh, data  # ARGB32 a memóriában: B, G, R, A bájtsorrend

    @staticmethod
    def _load_pil(path, max_w, max_h, on_black=False):
        from PIL import Image  # noqa: E402 - csak ha nincs Imlib2
        with Image.open(path) as img:
            img = img.convert('RGBA')
            dw, dh = Images._fit(img.width, img.height, max_w, max_h)
            img = img.resize((dw, dh), Image.BILINEAR)
            if on_black:
                img = Image.alpha_composite(Image.new('RGBA', img.size, (0, 0, 0, 255)), img)
            r, g, b, a = img.split()
            return dw, dh, Image.merge('RGBA', (b, g, r, a)).tobytes()


# ---- Borítók letöltése (libretro-thumbnails) ----
LIBRETRO = {
    'NES': 'Nintendo - Nintendo Entertainment System', 'SNES': 'Nintendo - Super Nintendo Entertainment System',
    'Gameboy': 'Nintendo - Game Boy', 'Gameboy2P': 'Nintendo - Game Boy', 'SuperGameboy': 'Nintendo - Game Boy',
    'GameboyColor': 'Nintendo - Game Boy Color', 'GBA': 'Nintendo - Game Boy Advance',
    'GBA2P': 'Nintendo - Game Boy Advance', 'Nintendo64': 'Nintendo - Nintendo 64',
    'PokemonMini': 'Nintendo - Pokemon Mini', 'VirtualBoy': 'Nintendo - Virtual Boy',
    'Genesis': 'Sega - Mega Drive - Genesis', 'MasterSystem': 'Sega - Master System - Mark III',
    'GameGear': 'Sega - Game Gear', 'GameGear2P': 'Sega - Game Gear', 'MegaCD': 'Sega - Mega-CD - Sega CD',
    'Sega32X': 'Sega - 32X', 'Saturn': 'Sega - Saturn', 'SG1000': 'Sega - SG-1000', 'PSX': 'Sony - PlayStation',
    'TurboGrafx16': 'NEC - PC Engine - TurboGrafx 16', 'TurboGrafx16CD': 'NEC - PC Engine CD - TurboGrafx-CD',
    'SuperGrafx': 'NEC - PC Engine SuperGrafx', 'PCFX': 'NEC - PC-FX',
    'NeoGeo': ['SNK - Neo Geo', 'FBNeo - Arcade Games'], 'NeoGeoCD': 'SNK - Neo Geo CD',
    'NeoGeoPocket': 'SNK - Neo Geo Pocket', 'NeoGeoPocketColor': 'SNK - Neo Geo Pocket Color',
    'Atari2600': 'Atari - 2600', 'Atari5200': 'Atari - 5200', 'Atari7800': 'Atari - 7800',
    'AtariLynx': 'Atari - Lynx', 'Jaguar': 'Atari - Jaguar', 'Atari800': 'Atari - 8-bit Family',
    'ColecoVision': 'Coleco - ColecoVision', 'Odyssey2': 'Magnavox - Odyssey2', 'Vectrex': 'GCE - Vectrex',
    'WonderSwan': 'Bandai - WonderSwan', 'ChannelF': 'Fairchild - Channel F', 'Arcadia': 'Emerson - Arcadia 2001',
    'SuperVision': 'Watara - Supervision', 'CreatiVision': 'VTech - CreatiVision', 'C64': 'Commodore - 64',
    'VIC20': 'Commodore - VIC-20', 'C16': 'Commodore - Plus-4', 'MSX': 'Microsoft - MSX', 'MSX1': 'Microsoft - MSX',
    'ZXSpectrum': 'Sinclair - ZX Spectrum', 'ZX81': 'Sinclair - ZX 81', 'Amstrad': 'Amstrad - CPC',
    'X68000': 'Sharp - X68000', 'PC88': 'NEC - PC-88', '3DO': 'The 3DO Company - 3DO', 'CDI': 'Philips - CD-i',
    'StudioII': 'RCA - Studio II', 'AdventureVision': 'Entex - Adventure Vision',
    'SuperCassetteVision': 'Epoch - Super Cassette Vision', 'CasioPV1000': 'Casio - PV-1000',
    'CasioLoopy': 'Casio - Loopy', 'SuperACan': 'Funtech - Super Acan', 'GameCom': 'Tiger - Game.com',
    'Arduboy': 'Arduboy Inc - Arduboy', 'VSmile': 'VTech - V.Smile', 'SVI328': 'Spectravideo - SVI-318 - SVI-328',
    'Thomson': 'Thomson - MOTO', 'PET2001': 'Commodore - PET',
    '@arcade': ['MAME', 'FBNeo - Arcade Games'], '@dos': ['DOS'],
}
DOWNLOAD = {'running': False, 'done': 0, 'total': 0, 'found': 0, 'logos': 0, 'system': '', 'message': ''}


def fetch(url, timeout=30):
    """HTTPS-letöltés; ha a Pythonnak nincs SSL-je, curl-lel."""
    try:
        import urllib.request
        request = urllib.request.Request(url, headers={'User-Agent': 'dosi-dosi'})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except Exception as error:  # noqa: BLE001
        if getattr(error, 'code', None) == 404:
            return None
        import subprocess
        result = subprocess.run(['curl', '-sfL', '--max-time', str(timeout), url], capture_output=True)
        return result.stdout if result.returncode == 0 else None


def title_key(name):
    """Összevetéshez: zárójeles jelölések nélkül, csak betűk és számok."""
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\s*[\(\[][^\)\]]*[\)\]]', '', name.lower()))


def best_match(name, available, by_key):
    if safe_name(name) in available:
        return safe_name(name)
    candidates = by_key.get(title_key(name), [])
    if not candidates:
        return None
    wanted = set(re.findall(r'\(([^)]*)\)', name))
    order = ('USA', 'World', 'Europe', 'Japan')

    def score(candidate):
        tags = set(re.findall(r'\(([^)]*)\)', candidate))
        region = next((i for i, r in enumerate(order) if any(r in t for t in tags)), len(order))
        return (-len(tags & wanted), region, len(candidate))
    return min(candidates, key=score)


THUMB_KINDS = {'Named_Boxarts': '.txt', 'Named_Logos': '.logos.txt'}


def thumbnail_index(folder, kind='Named_Boxarts'):
    """A libretro-mappa borítóinak (vagy logóinak) listája a GitHub API-ból, helyben
    elmentve. Egy lekérdezés mindkét listát hozza; a logóké üres, ha nincs."""
    repo = folder.replace(' ', '_')
    index_file = os.path.join(BOXART, '.index', repo + THUMB_KINDS[kind])
    try:
        if time.time() - os.path.getmtime(index_file) < 7 * 86400:
            with open(index_file, encoding='utf-8') as f:
                return repo, [line.rstrip('\n') for line in f if line.strip()]
    except OSError:
        pass
    data = fetch('https://api.github.com/repos/libretro-thumbnails/%s/git/trees/master?recursive=1' % repo)
    lists = {}
    if data:
        try:
            tree = json.loads(data.decode('utf-8'))
            for name in THUMB_KINDS:
                lists[name] = [e['path'][len(name) + 1:-4] for e in tree.get('tree', [])
                               if e['path'].startswith(name + '/') and e['path'].endswith('.png')]
        except (ValueError, KeyError):
            lists = {}
    if lists:
        os.makedirs(os.path.join(BOXART, '.index'), exist_ok=True)
        for name, suffix in THUMB_KINDS.items():
            with open(os.path.join(BOXART, '.index', repo + suffix), 'w', encoding='utf-8') as f:
                f.write('\n'.join(lists[name]) + '\n')
    return repo, lists.get(kind, [])


def boxart_jobs(systems, hidden):
    """(rendszer, játéknév, libretro-mappák) minden látható rendszer játékaira."""
    jobs = []
    for system in systems:
        if system['id'] in hidden:
            continue
        if system['type'] == 'list':
            folders = LIBRETRO['@arcade' if system['id'] == 'arcade' else '@dos']
            for game in arcade_games(system, set()):  # a szűrt lista: ami a menüben látszik
                jobs.append((system, game['name'], folders))
        elif system['type'] == 'games':
            for game in core_games(system, set())[0]:
                target = LIBRETRO.get(game['system'])
                if target:
                    jobs.append((system, game['name'], target if isinstance(target, list) else [target]))
    return jobs


# Ami a libretro-gyűjteményben biztosan nincs meg (nincs a listájában), azt
# feljegyezzük: ha minden hiányzó ilyen, a menü kiírja, hogy minden letöltve.
UNAVAILABLE = os.path.join(BOXART, '.index', 'unavailable.txt')
COMPLETE_MESSAGE = 'Everything available downloaded'
COMPLETE_CHECK = {'key': None}


def job_key(kind, system, name):
    return '%s\t%s\t%s' % (kind, system['id'], name)


def missing_jobs(systems, hidden):
    all_jobs = boxart_jobs(systems, hidden)
    jobs = [('Named_Boxarts', j) for j in all_jobs if not os.path.exists(boxart_path(j[0], j[1]))]
    jobs += [('Named_Logos', j) for j in all_jobs if not os.path.exists(logo_path(j[0], j[1]))]
    return jobs


def read_unavailable():
    try:
        with open(UNAVAILABLE, encoding='utf-8') as f:
            return set(line.rstrip('\n') for line in f if line.strip())
    except OSError:
        return set()


def check_download_complete(key):
    """Háttérben: ha minden hiányzó borító és logó biztosan nem letölthető,
    a letöltés csempéje kiírja, hogy minden megvan."""
    try:
        hidden, every = key
        systems = [s for s in cached_systems() if s['id'] not in hidden and (every or has_games(s))]
        unavailable = read_unavailable()
        complete = all(job_key(kind, j[0], j[1]) in unavailable for kind, j in missing_jobs(systems, hidden))
        if COMPLETE_CHECK['key'] == key and not DOWNLOAD['running'] and not DOWNLOAD['message']:
            DOWNLOAD['message'] = COMPLETE_MESSAGE if complete else ''
    except Exception as error:  # noqa: BLE001
        log('Download check: %r' % (error,))


def download_boxart(systems, hidden, report=None):
    """Hiányzó borítók, logók és év/kiadó adatok letöltése a /media/fat/boxart
    mappába; csak a menüben látható rendszerekhez."""
    import urllib.parse
    DOWNLOAD.update(running=True, done=0, found=0, logos=0, message='')
    every = show_every_system()
    systems = [s for s in systems if s['id'] not in hidden and (every or has_games(s))]
    try:
        # Előbb az év- és kiadóadatok (rendszerenként két kis fájl).
        folders = []
        for system in systems:
            if system['id'] in hidden or system['type'] != 'games':
                continue
            for system_id in system['catalog']:
                target = LIBRETRO.get(system_id)
                for folder in (target if isinstance(target, list) else [target] if target else []):
                    if folder not in folders:
                        folders.append(folder)
        for folder in folders:
            DOWNLOAD['system'] = 'game info, ' + folder
            if report:
                report()
            try:
                download_info(folder)
            except Exception as error:  # noqa: BLE001
                log('Game info %s: %r' % (folder, error))
        _info_tables.clear()
        _info_cache.clear()
        jobs = missing_jobs(systems, hidden)
        DOWNLOAD['total'] = len(jobs)
        indexes = {}
        unavailable, unsure = set(), 0
        for kind, (system, name, folders) in jobs:
            got, tried = False, False
            DOWNLOAD['system'] = system['name']
            for folder in folders:
                if (folder, kind) not in indexes:
                    repo, names = thumbnail_index(folder, kind)
                    by_key = {}
                    for n in names:
                        by_key.setdefault(title_key(n), []).append(n)
                    indexes[(folder, kind)] = (repo, set(names), by_key)
                repo, available, by_key = indexes[(folder, kind)]
                if not available and kind == 'Named_Logos':
                    continue  # ennek a rendszernek nincsenek logói: nem próbálgatjuk
                match = best_match(name, available, by_key) if available else safe_name(name)
                if not match:
                    continue
                tried = True
                data = fetch('https://raw.githubusercontent.com/libretro-thumbnails/%s/master/%s/%s.png'
                             % (repo, kind, urllib.parse.quote(match)))
                if data and data[:8] == b'\x89PNG\r\n\x1a\n':
                    target = boxart_path(system, name) if kind == 'Named_Boxarts' else logo_path(system, name)
                    os.makedirs(os.path.dirname(target), exist_ok=True)
                    with open(target + '.tmp', 'wb') as f:
                        f.write(data)
                    os.replace(target + '.tmp', target)
                    DOWNLOAD['found' if kind == 'Named_Boxarts' else 'logos'] += 1
                    got = True
                    break
            if not got:
                if tried:
                    unsure += 1  # volt rá találat, de a letöltés nem sikerült (pl. hálózat)
                else:
                    unavailable.add(job_key(kind, system, name))
            DOWNLOAD['done'] += 1
            if report:
                report()
        os.makedirs(os.path.dirname(UNAVAILABLE), exist_ok=True)
        with open(UNAVAILABLE, 'w', encoding='utf-8') as f:
            f.write(''.join(line + '\n' for line in sorted(unavailable)))
        log('Downloaded %d box art and %d logos; %d not available, %d failed.'
            % (DOWNLOAD['found'], DOWNLOAD['logos'], len(unavailable), unsure))
        if unsure:
            DOWNLOAD['message'] = 'Downloaded %d box art and %d logos' % (DOWNLOAD['found'], DOWNLOAD['logos'])
        else:
            DOWNLOAD['message'] = COMPLETE_MESSAGE
    except Exception:  # noqa: BLE001
        DOWNLOAD['message'] = 'Download failed see the log'
        log(traceback.format_exc())
    finally:
        DOWNLOAD['running'] = False


BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
TILE = (38, 38, 38)
GRAY = (146, 146, 146)
GRAY_DETAIL = (128, 128, 128)
DIM = (96, 96, 96)
HALF = tuple((255 + c) // 2 for c in TILE)  # fehér 50%-on a csempe színén
OFF_WORDS = ('Off', 'Not set', 'Hidden', 'Never', 'Automatic', 'No controller')
CHOICE_KINDS = ('choose', 'maskmode', 'mask', 'timezone', 'player', 'deadzone', 'effect')


# Rendszerikonok (pixel art, a szerző rajza, vékony körvonal): név -> (szélesség, magasság,
# [(x, y, hossz)...]). A csempén háromszoros méretben, a jobb szélre lógva jelennek meg.
SYSTEM_ICONS = {
    'arcade': (27, 35, [(3, 0, 21), (2, 1, 1), (24, 1, 1), (1, 2, 1), (4, 2, 19), (25, 2, 1), (1, 3, 1), (4, 3, 1), (22, 3, 1), (25, 3, 1), (1, 4, 1), (4, 4, 1), (22, 4, 1), (25, 4, 1), (1, 5, 1), (4, 5, 1), (22, 5, 1), (25, 5, 1), (1, 6, 1), (4, 6, 19), (25, 6, 1), (2, 7, 1), (24, 7, 1), (3, 8, 1), (5, 8, 16), (23, 8, 1), (3, 9, 1), (5, 9, 1), (20, 9, 1), (23, 9, 1), (3, 10, 1), (5, 10, 1), (20, 10, 1), (23, 10, 1), (3, 11, 1), (5, 11, 1), (20, 11, 1), (23, 11, 1), (3, 12, 1), (5, 12, 1), (20, 12, 1), (23, 12, 1), (3, 13, 1), (5, 13, 1), (20, 13, 1), (23, 13, 1), (3, 14, 1), (5, 14, 1), (20, 14, 1), (23, 14, 1), (3, 15, 1), (5, 15, 1), (9, 15, 1), (20, 15, 1), (23, 15, 1), (3, 16, 1), (5, 16, 1), (8, 16, 3), (20, 16, 1), (23, 16, 1), (3, 17, 1), (5, 17, 2), (8, 17, 3), (12, 17, 9), (23, 17, 1), (2, 18, 1), (9, 18, 1), (24, 18, 1), (1, 19, 1), (14, 19, 2), (17, 19, 2), (20, 19, 2), (25, 19, 1), (1, 20, 1), (9, 20, 1), (25, 20, 1), (0, 21, 27), (0, 22, 1), (26, 22, 1), (0, 23, 1), (26, 23, 1), (0, 24, 1), (26, 24, 1), (0, 25, 27), (1, 26, 1), (25, 26, 1), (1, 27, 1), (25, 27, 1), (1, 28, 1), (25, 28, 1), (1, 29, 1), (25, 29, 1), (1, 30, 1), (25, 30, 1), (1, 31, 1), (25, 31, 1), (1, 32, 1), (25, 32, 1), (1, 33, 1), (25, 33, 1), (1, 34, 25)]),
    'dos': (34, 31, [(5, 0, 24), (5, 1, 1), (28, 1, 1), (5, 2, 1), (28, 2, 1), (5, 3, 1), (8, 3, 18), (28, 3, 1), (5, 4, 1), (8, 4, 1), (25, 4, 1), (28, 4, 1), (5, 5, 1), (8, 5, 1), (25, 5, 1), (28, 5, 1), (5, 6, 1), (8, 6, 1), (25, 6, 1), (28, 6, 1), (5, 7, 1), (8, 7, 1), (25, 7, 1), (28, 7, 1), (5, 8, 1), (8, 8, 1), (25, 8, 1), (28, 8, 1), (5, 9, 1), (8, 9, 1), (25, 9, 1), (28, 9, 1), (5, 10, 1), (8, 10, 1), (25, 10, 1), (28, 10, 1), (5, 11, 1), (8, 11, 1), (25, 11, 1), (28, 11, 1), (5, 12, 1), (8, 12, 1), (25, 12, 1), (28, 12, 1), (5, 13, 1), (8, 13, 1), (25, 13, 1), (28, 13, 1), (5, 14, 1), (8, 14, 18), (28, 14, 1), (5, 15, 1), (28, 15, 1), (5, 16, 1), (28, 16, 1), (5, 17, 24), (9, 18, 1), (24, 18, 1), (9, 19, 1), (24, 19, 1), (0, 20, 34), (0, 21, 1), (33, 21, 1), (0, 22, 1), (2, 22, 7), (17, 22, 15), (33, 22, 1), (0, 23, 1), (2, 23, 1), (8, 23, 1), (17, 23, 1), (31, 23, 1), (33, 23, 1), (0, 24, 1), (2, 24, 7), (17, 24, 1), (28, 24, 2), (31, 24, 1), (33, 24, 1), (0, 25, 1), (17, 25, 1), (31, 25, 1), (33, 25, 1), (0, 26, 1), (2, 26, 2), (5, 26, 1), (7, 26, 1), (9, 26, 1), (11, 26, 1), (13, 26, 1), (17, 26, 15), (33, 26, 1), (0, 27, 1), (2, 27, 2), (5, 27, 1), (7, 27, 1), (9, 27, 1), (11, 27, 1), (13, 27, 1), (33, 27, 1), (0, 28, 1), (2, 28, 2), (5, 28, 1), (7, 28, 1), (9, 28, 1), (11, 28, 1), (13, 28, 1), (33, 28, 1), (0, 29, 1), (33, 29, 1), (0, 30, 34)]),
    'gba': (40, 20, [(7, 0, 26), (4, 1, 3), (33, 1, 3), (2, 2, 2), (36, 2, 2), (1, 3, 1), (11, 3, 18), (38, 3, 1), (0, 4, 1), (11, 4, 1), (28, 4, 1), (39, 4, 1), (0, 5, 1), (11, 5, 1), (28, 5, 1), (39, 5, 1), (0, 6, 1), (5, 6, 2), (11, 6, 1), (28, 6, 1), (35, 6, 2), (39, 6, 1), (0, 7, 1), (5, 7, 2), (11, 7, 1), (28, 7, 1), (34, 7, 4), (39, 7, 1), (0, 8, 1), (3, 8, 6), (11, 8, 1), (28, 8, 1), (31, 8, 2), (35, 8, 2), (39, 8, 1), (0, 9, 1), (3, 9, 6), (11, 9, 1), (28, 9, 1), (30, 9, 4), (39, 9, 1), (0, 10, 1), (5, 10, 2), (11, 10, 1), (28, 10, 1), (31, 10, 2), (39, 10, 1), (0, 11, 1), (5, 11, 2), (11, 11, 1), (28, 11, 1), (39, 11, 1), (0, 12, 1), (11, 12, 1), (28, 12, 1), (39, 12, 1), (0, 13, 1), (6, 13, 3), (11, 13, 1), (28, 13, 1), (31, 13, 3), (39, 13, 1), (0, 14, 1), (11, 14, 1), (28, 14, 1), (39, 14, 1), (0, 15, 1), (6, 15, 3), (11, 15, 1), (28, 15, 1), (31, 15, 3), (39, 15, 1), (1, 16, 1), (11, 16, 18), (38, 16, 1), (2, 17, 2), (36, 17, 2), (4, 18, 3), (33, 18, 3), (7, 19, 26)]),
    'megadrive': (45, 18, [(6, 0, 33), (5, 1, 1), (17, 1, 1), (33, 1, 1), (39, 1, 1), (5, 2, 1), (15, 2, 2), (34, 2, 2), (39, 2, 1), (4, 3, 1), (14, 3, 1), (36, 3, 1), (40, 3, 1), (4, 4, 1), (14, 4, 1), (36, 4, 1), (40, 4, 1), (3, 5, 1), (13, 5, 1), (18, 5, 15), (37, 5, 1), (41, 5, 1), (3, 6, 1), (13, 6, 1), (17, 6, 1), (33, 6, 1), (37, 6, 1), (41, 6, 1), (2, 7, 1), (13, 7, 1), (17, 7, 17), (37, 7, 1), (42, 7, 1), (2, 8, 1), (13, 8, 1), (37, 8, 1), (42, 8, 1), (1, 9, 1), (14, 9, 1), (36, 9, 1), (43, 9, 1), (1, 10, 15), (35, 10, 9), (0, 11, 1), (16, 11, 2), (33, 11, 2), (44, 11, 1), (0, 12, 1), (4, 12, 3), (18, 12, 2), (31, 12, 2), (44, 12, 1), (0, 13, 1), (4, 13, 1), (6, 13, 1), (9, 13, 6), (20, 13, 11), (44, 13, 1), (0, 14, 1), (4, 14, 1), (6, 14, 1), (9, 14, 1), (14, 14, 1), (44, 14, 1), (0, 15, 1), (4, 15, 3), (9, 15, 6), (32, 15, 9), (44, 15, 1), (0, 16, 1), (32, 16, 1), (40, 16, 1), (44, 16, 1), (1, 17, 43)]),
    'n64': (44, 23, [(16, 0, 12), (14, 1, 2), (28, 1, 2), (13, 2, 1), (30, 2, 1), (13, 3, 1), (30, 3, 1), (13, 4, 1), (30, 4, 1), (7, 5, 7), (30, 5, 7), (6, 6, 1), (13, 6, 1), (30, 6, 1), (37, 6, 1), (5, 7, 1), (13, 7, 18), (38, 7, 1), (4, 8, 1), (39, 8, 1), (3, 9, 1), (40, 9, 1), (2, 10, 1), (15, 10, 14), (41, 10, 1), (2, 11, 1), (13, 11, 2), (29, 11, 2), (41, 11, 1), (1, 12, 1), (10, 12, 3), (20, 12, 4), (31, 12, 3), (42, 12, 1), (0, 13, 10), (34, 13, 10), (0, 14, 1), (43, 14, 1), (0, 15, 7), (11, 15, 2), (17, 15, 2), (25, 15, 2), (31, 15, 2), (37, 15, 7), (0, 16, 1), (6, 16, 1), (10, 16, 1), (13, 16, 1), (16, 16, 1), (19, 16, 1), (24, 16, 1), (27, 16, 1), (30, 16, 1), (33, 16, 1), (37, 16, 1), (43, 16, 1), (0, 17, 1), (6, 17, 1), (10, 17, 1), (13, 17, 1), (16, 17, 1), (19, 17, 1), (24, 17, 1), (27, 17, 1), (30, 17, 1), (33, 17, 1), (37, 17, 1), (43, 17, 1), (0, 18, 1), (6, 18, 1), (10, 18, 1), (13, 18, 1), (16, 18, 1), (19, 18, 1), (24, 18, 1), (27, 18, 1), (30, 18, 1), (33, 18, 1), (37, 18, 1), (43, 18, 1), (0, 19, 1), (6, 19, 1), (11, 19, 2), (17, 19, 2), (25, 19, 2), (31, 19, 2), (37, 19, 1), (43, 19, 1), (0, 20, 1), (6, 20, 1), (37, 20, 1), (43, 20, 1), (1, 21, 1), (5, 21, 1), (7, 21, 30), (38, 21, 1), (42, 21, 1), (1, 22, 5), (38, 22, 5)]),
    'neogeo': (48, 20, [(7, 0, 34), (6, 1, 1), (10, 1, 1), (37, 1, 1), (41, 1, 1), (6, 2, 1), (10, 2, 1), (37, 2, 1), (41, 2, 1), (5, 3, 1), (10, 3, 1), (37, 3, 1), (42, 3, 1), (5, 4, 1), (10, 4, 28), (42, 4, 1), (4, 5, 1), (10, 5, 1), (37, 5, 1), (43, 5, 1), (4, 6, 1), (10, 6, 1), (37, 6, 1), (43, 6, 1), (3, 7, 1), (11, 7, 26), (44, 7, 1), (3, 8, 1), (44, 8, 1), (2, 9, 1), (45, 9, 1), (2, 10, 1), (45, 10, 1), (1, 11, 1), (46, 11, 1), (1, 12, 46), (0, 13, 1), (47, 13, 1), (0, 14, 1), (47, 14, 1), (0, 15, 1), (7, 15, 6), (15, 15, 6), (35, 15, 7), (47, 15, 1), (0, 16, 1), (7, 16, 1), (12, 16, 1), (15, 16, 1), (20, 16, 1), (47, 16, 1), (0, 17, 1), (47, 17, 1), (1, 18, 1), (46, 18, 1), (2, 19, 44)]),
    'psx': (43, 24, [(3, 0, 37), (3, 1, 1), (14, 1, 2), (27, 1, 2), (39, 1, 1), (3, 2, 1), (12, 2, 2), (29, 2, 2), (39, 2, 1), (3, 3, 1), (11, 3, 1), (31, 3, 1), (39, 3, 1), (3, 4, 1), (10, 4, 1), (32, 4, 1), (39, 4, 1), (2, 5, 1), (9, 5, 1), (33, 5, 1), (40, 5, 1), (2, 6, 1), (9, 6, 1), (33, 6, 1), (40, 6, 1), (2, 7, 1), (8, 7, 1), (20, 7, 2), (34, 7, 1), (40, 7, 1), (2, 8, 1), (8, 8, 1), (20, 8, 1), (22, 8, 1), (34, 8, 1), (40, 8, 1), (1, 9, 1), (8, 9, 1), (20, 9, 1), (22, 9, 1), (34, 9, 1), (41, 9, 1), (1, 10, 1), (8, 10, 1), (19, 10, 2), (24, 10, 2), (34, 10, 1), (41, 10, 1), (1, 11, 1), (9, 11, 1), (18, 11, 1), (20, 11, 1), (22, 11, 1), (24, 11, 1), (33, 11, 1), (41, 11, 1), (1, 12, 1), (9, 12, 1), (33, 12, 1), (41, 12, 1), (1, 13, 1), (4, 13, 3), (10, 13, 1), (32, 13, 1), (35, 13, 3), (41, 13, 1), (0, 14, 1), (3, 14, 1), (7, 14, 1), (11, 14, 1), (31, 14, 1), (34, 14, 1), (38, 14, 1), (42, 14, 1), (0, 15, 1), (3, 15, 1), (7, 15, 1), (11, 15, 3), (29, 15, 3), (34, 15, 1), (38, 15, 1), (42, 15, 1), (0, 16, 1), (3, 16, 1), (7, 16, 1), (11, 16, 1), (14, 16, 2), (27, 16, 2), (31, 16, 1), (34, 16, 1), (38, 16, 1), (42, 16, 1), (0, 17, 1), (4, 17, 3), (11, 17, 1), (16, 17, 11), (31, 17, 1), (35, 17, 3), (42, 17, 1), (0, 18, 1), (11, 18, 1), (31, 18, 1), (42, 18, 1), (0, 19, 43), (0, 20, 1), (11, 20, 1), (31, 20, 1), (42, 20, 1), (0, 21, 1), (11, 21, 1), (14, 21, 4), (25, 21, 4), (31, 21, 1), (42, 21, 1), (1, 22, 1), (11, 22, 1), (31, 22, 1), (41, 22, 1), (2, 23, 39)]),
    'saturn': (44, 26, [(6, 0, 32), (5, 1, 1), (13, 1, 1), (30, 1, 1), (38, 1, 1), (5, 2, 1), (13, 2, 1), (30, 2, 1), (38, 2, 1), (4, 3, 1), (12, 3, 20), (39, 3, 1), (4, 4, 1), (11, 4, 1), (32, 4, 1), (39, 4, 1), (4, 5, 1), (9, 5, 2), (33, 5, 2), (39, 5, 1), (3, 6, 1), (8, 6, 1), (35, 6, 1), (40, 6, 1), (3, 7, 1), (7, 7, 1), (36, 7, 1), (40, 7, 1), (3, 8, 1), (7, 8, 1), (36, 8, 1), (40, 8, 1), (2, 9, 1), (7, 9, 1), (36, 9, 1), (41, 9, 1), (2, 10, 1), (7, 10, 1), (36, 10, 1), (41, 10, 1), (2, 11, 1), (7, 11, 1), (36, 11, 1), (41, 11, 1), (1, 12, 1), (8, 12, 1), (35, 12, 1), (42, 12, 1), (1, 13, 1), (9, 13, 2), (33, 13, 2), (42, 13, 1), (0, 14, 1), (11, 14, 2), (31, 14, 2), (43, 14, 1), (0, 15, 1), (13, 15, 18), (43, 15, 1), (0, 16, 12), (32, 16, 12), (0, 17, 1), (12, 17, 20), (43, 17, 1), (0, 18, 1), (43, 18, 1), (1, 19, 6), (37, 19, 6), (1, 20, 1), (7, 20, 1), (14, 20, 5), (25, 20, 5), (36, 20, 1), (42, 20, 1), (1, 21, 1), (8, 21, 1), (13, 21, 1), (19, 21, 1), (24, 21, 1), (30, 21, 1), (35, 21, 1), (42, 21, 1), (1, 22, 1), (9, 22, 1), (13, 22, 7), (24, 22, 7), (34, 22, 1), (42, 22, 1), (1, 23, 1), (10, 23, 1), (33, 23, 1), (42, 23, 1), (2, 24, 1), (10, 24, 24), (41, 24, 1), (3, 25, 7), (34, 25, 7)]),
    'snes': (44, 24, [(6, 0, 32), (5, 1, 1), (8, 1, 1), (35, 1, 1), (38, 1, 1), (5, 2, 1), (8, 2, 1), (35, 2, 1), (38, 2, 1), (4, 3, 1), (8, 3, 1), (35, 3, 1), (39, 3, 1), (4, 4, 1), (8, 4, 1), (11, 4, 22), (35, 4, 1), (39, 4, 1), (3, 5, 1), (8, 5, 1), (10, 5, 1), (33, 5, 1), (35, 5, 1), (40, 5, 1), (3, 6, 1), (7, 6, 1), (10, 6, 1), (12, 6, 20), (33, 6, 1), (36, 6, 1), (40, 6, 1), (3, 7, 1), (7, 7, 1), (10, 7, 1), (33, 7, 1), (36, 7, 1), (40, 7, 1), (2, 8, 1), (7, 8, 1), (11, 8, 22), (36, 8, 1), (41, 8, 1), (2, 9, 1), (7, 9, 1), (36, 9, 1), (41, 9, 1), (2, 10, 1), (7, 10, 1), (36, 10, 1), (41, 10, 1), (1, 11, 14), (29, 11, 14), (1, 12, 1), (15, 12, 1), (28, 12, 1), (42, 12, 1), (1, 13, 1), (16, 13, 12), (42, 13, 1), (0, 14, 1), (43, 14, 1), (0, 15, 1), (43, 15, 1), (0, 16, 44), (0, 17, 1), (8, 17, 1), (19, 17, 1), (24, 17, 1), (35, 17, 1), (43, 17, 1), (0, 18, 1), (8, 18, 1), (19, 18, 1), (24, 18, 1), (35, 18, 1), (43, 18, 1), (0, 19, 1), (8, 19, 1), (10, 19, 1), (12, 19, 1), (15, 19, 1), (17, 19, 1), (19, 19, 1), (24, 19, 1), (26, 19, 1), (28, 19, 1), (31, 19, 1), (33, 19, 1), (35, 19, 1), (43, 19, 1), (0, 20, 1), (8, 20, 1), (10, 20, 1), (12, 20, 1), (15, 20, 1), (17, 20, 1), (19, 20, 1), (24, 20, 1), (26, 20, 1), (28, 20, 1), (31, 20, 1), (33, 20, 1), (35, 20, 1), (43, 20, 1), (1, 21, 1), (8, 21, 1), (11, 21, 1), (16, 21, 1), (19, 21, 1), (24, 21, 1), (27, 21, 1), (32, 21, 1), (35, 21, 1), (42, 21, 1), (2, 22, 1), (8, 22, 1), (19, 22, 1), (24, 22, 1), (35, 22, 1), (41, 22, 1), (3, 23, 38)]),
}
# Rendszer-azonosító -> ikon
ICON_SCALE = 3
ICON_GRAY = tuple(c + (255 - c) * 3 // 10 for c in TILE)  # fehér 30%-on a csempén
ICON_OFF = tuple(c + (255 - c) * 15 // 100 for c in TILE)
SYSTEM_ICON_OF = {
    'arcade': 'arcade', 'dos': 'dos', 'ao486': 'dos', 'GBA': 'gba', 'GBA2P': 'gba',
    'Genesis': 'megadrive', 'MegaDrive': 'megadrive', 'Nintendo64': 'n64', 'N64': 'n64',
    'NeoGeo': 'neogeo', 'NeoGeoCD': 'neogeo', 'PSX': 'psx', 'Saturn': 'saturn', 'SNES': 'snes',
}


def system_icon(system):
    sid = system.get('id', '')
    return SYSTEM_ICONS.get(SYSTEM_ICON_OF.get(sid) or SYSTEM_ICON_OF.get(sid.split(':')[-1]) or '')



def tile_off(item):
    """Kikapcsolt vagy nem aktív beállítás: a címe 50%-os, hogy elsőre látszódjon.
    Választólistában minden, ami nem az aktív érték; beállításcsempén az, aminek
    az értéke ki van kapcsolva vagy nincs megadva."""
    if item.get('check') is False or item.get('off'):
        return True
    sub = item.get('sub') or ''
    if item['do'][0] in CHOICE_KINDS:
        return not sub.startswith('Active')
    return item['do'][0] not in ('system', 'game', 'launch') and any(
        sub == word or sub.startswith(word + ' ') for word in OFF_WORDS)
HALF = (128, 128, 128)  # fehér 50%-os átlátszósággal a fekete háttéren

GAME_COUNTS = {}  # rendszer -> játékok száma (gyorsítótárazva, a háttérben frissül)
_info_cache = {}


def strip_tags(name):
    """A cím a zárójeles részek nélkül; a zárójelek tartalma külön (régió stb.)."""
    tags = re.findall(r'[(\[]([^)\]]*)[)\]]', name)
    title = ' '.join(re.sub(r'[(\[][^)\]]*[)\]]', ' ', name).split())
    return title or name, tags


# ---- Arcade-szűrés -----------------------------------------------------------
# Ugyanannak a játéknak csak egy változata látszik (a zárójeles rész nélküli cím
# szerint): a világ-, európai vagy amerikai kiadás, a bootleg és hack a végére.
# A BIOS-ok kimaradnak. Beállítás: Settings, „Arcade clones”.
ARCADE_REGIONS = ('world', 'europe', 'euro', 'usa', 'us', 'japan')
ARCADE_WORSE = ('bootleg', 'hack', 'prototype', 'proto', 'demo', 'location test')


def arcade_filter(games):
    groups, order = {}, []
    for game in games:
        title, tags = strip_tags(game['name'])
        if re.search(r'\bbios\b', game['name'].lower()):
            continue
        key = normalize(title)
        if key not in groups:
            order.append(key)
        groups.setdefault(key, []).append((game, ' '.join(tags).lower()))

    def score(entry):
        game, tags = entry
        worse = any(w in tags for w in ARCADE_WORSE)
        region = next((i for i, r in enumerate(ARCADE_REGIONS) if re.search(r'\b%s\b' % r, tags)),
                      len(ARCADE_REGIONS))
        return (worse, region, len(game['name']), game['name'].lower())
    keep = {id(min(groups[key], key=score)[0]) for key in order}
    return [game for game in games if id(game) in keep]


def arcade_games(system, fresh):
    games = game_entries(list_files(system['folder'], system['ext'], system['recursive']), fresh)
    if system['id'] == 'arcade' and not arcade_clones_shown():
        games = arcade_filter(games)
    return games


# ---- Év és kiadó (libretro-database) -------------------------------------------
# A „Download box art and game info” a libretro adatbázisából (metadat/releaseyear
# és metadat/publisher) rendszerenként egy kis JSON-t ment: játéknév -> [év, kiadó].
INFO = os.path.join(BOXART, '.info')
_info_tables = {}


def info_file(folder):
    return os.path.join(INFO, folder.replace(' ', '_') + '.json')


def parse_dat(text, field):
    """ClrMamePro DAT: comment "név" ... field "érték" blokkonként."""
    found = {}
    for block in text.split('\ngame (')[1:]:
        name = re.search(r'\bcomment\s+"([^"]*)"', block)
        value = re.search(r'\b%s\s+"([^"]*)"' % field, block)
        if name and value:
            found[name.group(1)] = value.group(1)
    return found


def download_info(folder):
    """Egy libretro-rendszer év- és kiadóadatai; 30 napig nem töltjük le újra."""
    target = info_file(folder)
    try:
        if time.time() - os.path.getmtime(target) < 30 * 86400:
            return
    except OSError:
        pass
    import urllib.parse
    base = 'https://raw.githubusercontent.com/libretro/libretro-database/master/metadat/%s/' + \
        urllib.parse.quote(folder) + '.dat'
    table = {}
    for index, field in enumerate(('releaseyear', 'publisher')):
        data = fetch(base % field)
        if not data:
            continue
        for name, value in parse_dat(data.decode('utf-8', 'replace'), field).items():
            table.setdefault(name, ['', ''])[index] = value
    if table:
        os.makedirs(INFO, exist_ok=True)
        with open(target + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(table, f, ensure_ascii=False, separators=(',', ':'))
        os.replace(target + '.tmp', target)


def info_lookup(system_id, name):
    """(év, kiadó) a letöltött adatbázisból, vagy None."""
    folders = LIBRETRO.get(system_id)
    for folder in (folders if isinstance(folders, list) else [folders] if folders else []):
        table = _info_tables.get(folder)
        if table is None:
            try:
                with open(info_file(folder), encoding='utf-8') as f:
                    names = json.load(f)
            except (OSError, ValueError):
                names = {}
            by_key = {}
            for n in names:
                by_key.setdefault(title_key(n), []).append(n)
            table = _info_tables[folder] = (names, by_key)
        names, by_key = table
        match = name if name in names else best_match(name, set(), by_key)
        if match and match in names:
            return names[match]
    return None


def game_info(item):
    """(cím, év, kiadó) egy játékhoz. Arcade-nál az MRA-ból, konzoloknál a
    letöltött libretro-adatokból, egyébként a fájlnév zárójeles részéből."""
    path = item.get('path') or ''
    cached = _info_cache.get(path)
    if cached:
        return cached
    title, tags = strip_tags(item['name'])
    year = next((t for t in tags if re.fullmatch(r'(19|20)\d\d', t.strip())), '')
    publisher = ' '.join(t for t in tags if t != year)
    kind, value = item.get('do', (None, None))
    if kind == 'game':
        found = info_lookup(value['system'], item['name'])
        if found:
            year = found[0][:4] or year
            publisher = found[1] or publisher
    if path.lower().endswith('.mra'):
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                text = f.read(65536)
            tag = lambda n: (re.search(r'<%s>\s*([^<]*?)\s*</%s>' % (n, n), text) or [None, ''])[1]
            name = tag('name').replace('&amp;', '&')
            if name:
                title = strip_tags(name)[0]
            year = tag('year')[:4] or year
            publisher = tag('manufacturer').replace('&amp;', '&') or publisher
        except OSError:
            pass
    info = (title, year, publisher)
    if len(_info_cache) > 2000:
        _info_cache.clear()
    _info_cache[path] = info
    return info


_core_cache = {}


def game_core(item):
    """Arcade játéknál a core neve az MRA <rbf> sorából (pl. 'jtcps2'), hogy két
    forrásból telepített azonos játék megkülönböztethető legyen. Az 'Arcade-'
    előtag és a dátum ('_20260714') nélkül. Más rendszernél üres."""
    path = item.get('path') or ''
    if not path.lower().endswith('.mra'):
        return ''
    if path not in _core_cache:
        core = ''
        try:
            with open(path, encoding='utf-8', errors='replace') as f:
                found = re.search(r'<rbf[^>]*>\s*([^<]*?)\s*</rbf>', f.read(65536), re.I)
            if found:
                core = os.path.basename(found.group(1).replace('\\', '/'))
                core = re.sub(r'\.rbf$', '', core, flags=re.I)
                core = re.sub(r'_\d{8}[a-z]?$', '', core)
                core = re.sub(r'^arcade[-_]', '', core, flags=re.I)
        except OSError:
            pass
        if len(_core_cache) > 2000:
            _core_cache.clear()
        _core_cache[path] = core
    return _core_cache[path]


def folder_signature(system):
    """A rendszer mappáinak módosítási ideje: ha nem változott, a darabszám sem."""
    folders = [system['folder']] if system.get('folder') else system.get('game_dirs', [])
    stamp = []
    for folder in folders:
        try:
            stamp.append((folder, os.stat(folder).st_mtime_ns))
        except OSError:
            stamp.append((folder, 0))
    return tuple(stamp)


def count_games(system):
    if system['type'] == 'games':
        return len(core_games(system, set())[0])
    if system['type'] == 'list':
        return len(arcade_games(system, set()))
    return None


def update_counts(systems):
    """A darabszámok frissítése ott, ahol a mappa változott. True: volt változás."""
    changed = False
    for system in systems:
        if system['type'] == 'core':
            continue
        signature = folder_signature(system)
        known = GAME_COUNTS.get(system['id'])
        if known and known[1] == signature:
            continue
        try:
            GAME_COUNTS[system['id']] = (count_games(system), signature)
            changed = True
        except Exception as error:  # noqa: BLE001
            log('Count error %s: %r' % (system['name'], error))
    return changed


# ---- What's new és Last played ------------------------------------------------
# A dosi-dosi megjegyzi, mit ismert legutóbb (rendszerek, játékok, magfájlok), és
# induláskor összeveti a mostanival: így mindegy, hogy az Update All, más szkript
# vagy kézi másolás hozta az újdonságot. Az első felmérés csak kiindulópont.
WHATSNEW = os.path.join(STATE_DIR, 'whatsnew.json')
WHATSNEW_LIMIT = 30  # ennél több elemnél a legrégebbiek kiesnek
RECENT_LIMIT = 6
_whatsnew_lock = None


def whatsnew_lock():
    global _whatsnew_lock
    if _whatsnew_lock is None:
        import threading
        _whatsnew_lock = threading.Lock()
    return _whatsnew_lock


def whatsnew_load():
    try:
        with open(WHATSNEW, encoding='utf-8', errors='surrogateescape') as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def whatsnew_save(data):
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(WHATSNEW + '.tmp', 'w', encoding='utf-8', errors='surrogateescape') as f:
            json.dump(data, f, ensure_ascii=False)
        os.replace(WHATSNEW + '.tmp', WHATSNEW)
    except OSError as error:
        log("What's new: could not save %r" % (error,))


def whatsnew_update(change):
    """A tárolt állapot módosítása zárolva (a háttérszál is írhatja)."""
    with whatsnew_lock():
        data = whatsnew_load()
        result = change(data)
        whatsnew_save(data)
        return result


def system_game_refs(system):
    """A rendszer összes játéka (név, útvonal), szűrés nélkül: a klónok
    elrejtése ne számítson újdonságnak vagy eltűnésnek."""
    if system['type'] == 'games':
        return [(g['name'], g['path']) for g in core_games(system, set())[0]]
    if system['type'] == 'list':
        return [(g['name'], g['path'])
                for g in game_entries(list_files(system['folder'], system['ext'], system['recursive']), set())]
    return []


def whatsnew_scan(systems):
    """Az újdonságok felmérése. True, ha új elem került a listába."""
    order = {s['id']: n for n, s in enumerate(systems)}
    rank = {'system': 0, 'core': 1, 'game': 2}

    def change(data):
        known = data.get('known')
        first = not known
        known = known or {}
        known_systems = set(known.get('systems', []))
        games, cores = known.setdefault('games', {}), known.setdefault('cores', {})
        recent = {r['system']: r for r in data.get('recent', [])}
        batch = []
        for system in systems:
            sid = system['id']
            new_system = not first and sid not in known_systems
            refs = None
            if system['type'] != 'core':
                signature = repr(folder_signature(system))
                entry = games.get(sid)
                if entry is None or entry.get('sig') != signature:
                    try:
                        refs = system_game_refs(system)
                    except Exception as error:  # noqa: BLE001
                        log("What's new %s: %r" % (system['name'], error))
                        continue
                    if entry is not None and not new_system:
                        old = set(entry.get('paths', []))
                        for name, path in sorted(refs, key=lambda r: r[0].lower()):
                            if path not in old:
                                batch.append({'kind': 'game', 'system': sid, 'name': name, 'path': path})
                    games[sid] = {'sig': signature, 'paths': sorted(path for _, path in refs)}
            core = system.get('path') if system['type'] in ('games', 'core') else None
            if core:
                if cores.get(sid) and cores[sid] != core and not new_system:
                    item = {'kind': 'core', 'system': sid, 'name': system['name']}
                    tried = recent.get(sid)
                    if tried:
                        item['try'] = {'name': tried['name'], 'path': tried['path']}
                    elif system['type'] != 'core':
                        if refs is None:
                            try:
                                refs = system_game_refs(system)
                            except Exception:  # noqa: BLE001
                                refs = []
                        if refs:
                            name, path = sorted(refs, key=lambda r: r[0].lower())[0]
                            item['try'] = {'name': name, 'path': path}
                    batch.append(item)
                cores[sid] = core
            if new_system:
                batch.append({'kind': 'system', 'system': sid, 'name': system['name']})
        known['systems'] = sorted(set(known_systems) | set(order))
        data['known'] = known
        if not batch:
            return False
        batch.sort(key=lambda item: (order.get(item['system'], 999), rank[item['kind']]))
        stamp = int(time.time())
        for item in batch:
            item['added'], item['played'] = stamp, False
        data['items'] = (batch + data.get('items', []))[:WHATSNEW_LIMIT]
        data['new_hidden'] = False  # új eresztés: a sáv újra megjelenik
        log("What's new: %d new item(s)." % len(batch))
        return True
    try:
        return whatsnew_update(change)
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        return False


def remember_played(system, name, path):
    """Last played: a legutóbb indított 6 játék, a legújabb elöl. A What's new
    elemei közül az indított halványan látszik."""
    def change(data):
        recent = [r for r in data.get('recent', []) if r.get('path') != path]
        data['recent'] = ([{'system': system['id'], 'name': name, 'path': path}] + recent)[:RECENT_LIMIT]
        for item in data.get('items', []):
            if item.get('path') == path or item.get('try', {}).get('path') == path:
                item['played'] = True
    whatsnew_update(change)


class App:
    COLUMNS = 3
    # A 320x240-es terv méretei (a felhasználó rajza szerint).
    GRID_X, GRID_Y, TILE_W, TILE_H, PITCH_X, PITCH_Y = 15, 30, 90, 40, 100, 50
    # Ikonok: bal szélük a jobb széltől mérve (264, 281, 298; a keresés 297).
    ICONS = [('', 'settings', 51), ('', 'restart', 34),
             ('', 'exit', 17)]
    DETAIL_ICONS = [('', 'search', 18), ('', 'close', 18)]
    # Képernyő-billentyűzet a kereséshez: (felirat, szélesség billentyűben).
    KEYS = [[(c, 1) for c in 'ABCDEFGHIJ'], [(c, 1) for c in 'KLMNOPQRST'],
            [(c, 1) for c in 'UVWXYZ0123'], [(c, 1) for c in '456789'] + [('Space', 2), ('Del', 2)],
            [('Search', 10)]]
    KEY_W, KEY_H, KEY_GAP, FIELD_Y, KB_Y = 25, 20, 4, 32, 62

    def __init__(self, screen):
        self.tab_focus = 0  # a fejléc füleinek kijelölése
        self.s = screen
        self.scale, self.ox, self.oy = design_scale(screen)
        self.crt = crt_stretch(screen)
        self.sx = design_stretch(screen)  # vízszintes nagyítás (CRT-n 2x)
        self.W, self.H = canvas_size(screen)
        self.large = PixelFont(screen, 'bold')  # shidosi Bold: címek
        self.small = PixelFont(screen, 'reg')   # shidosi Regular: kísérő szövegek
        self.smaller = SmallerFont(screen, 'reg')  # részletek: darabszám, év, gyártó (20-as)
        self.smaller_bold = SmallerFont(screen, 'bold')  # az ABC-sáv betűi
        # A rajz szerint minden méretben 3 hasáb és 15 pontos margó; a csempék kitöltik
        # a szélességet (320-on 90, 1024x768-on 97 pont), szélesebb képen 50 magasak.
        self.COLUMNS = 3
        self.TILE_W = (self.W - 2 * self.GRID_X - 2 * self.GAP) // 3
        self.PITCH_X = self.TILE_W + self.GAP
        if self.W > DESIGN_W:
            self.TILE_H = 50
            self.PITCH_Y = self.TILE_H + self.GAP
        self.SUB_BASE = self.TILE_H - 9  # a darabszám a csempe alján
        self.ICONS = [(g, a, r + 5) for g, a, r in App.ICONS]
        self.DETAIL_ICONS = [(g, a, r + 5) for g, a, r in App.DETAIL_ICONS]
        self.GAP = 10
        # A játéknézet borítója 2:3-as, a fejléc és az ABC-sáv között középen.
        cover_h = (self.H - 78) // 3 * 3   # 240 magasan 108x162
        cover_w = cover_h * 2 // 3
        self.COVER = (self.GRID_X + 16, (self.H - cover_h) // 2 + 1, cover_w, cover_h)
        self.TEXT_X = self.COVER[0] + cover_w + 26
        self.TEXT_W = self.W - self.TEXT_X - self.GRID_X
        log('Layout 320x240, scale %dx%d, offset %d,%d.' % (self.sx, self.scale, self.ox, self.oy))
        self.systems = cached_systems()
        KNOWN_SYSTEMS[:] = self.systems
        if import_user_ini() and 'arcade' not in GAME_COUNTS:  # kézzel átírt dosi-dosi.ini
            import threading
            threading.Thread(target=update_counts, args=(self.systems,), daemon=True).start()
        export_user_ini()  # első induláskor (vagy ha hiányzik) létrehozza
        self.hidden = load_hidden()
        self.stack = []
        self.status = ''
        self.result = None   # 'launched' vagy 'exit'
        self.image_pending = False
        self.keyboard = None  # a keresés billentyűzete, ha nyitva van
        self.restart_asked = 0  # az újraindítás megerősítésének ideje
        self.learner = None  # a kilépő gombkombináció tanulása, ha folyik
        self.in_strip, self.strip_index, self.strip_close, self.strip_scroll = False, 0, False, 0
        self.open('home', push=False)
        self.resume_strip()
        self.video_until = 0
        pending = load_settings().get('video_pending')
        if pending:  # felbontásváltás után: megerősítés visszaszámlálással
            pending['until'] = self.video_until = time.time() + KEEP_SECONDS
            save_setting('video_pending', pending)
            self.open('keepvideo')

    # -- elrendezés --
    GAP, MARGIN_Y = 10, 10                    # csempék közti köz; alsó margó
    HEAD_H, HEAD_BASE, HEAD_X = 25, 18, 15    # fejléc magassága, alapvonal, bal margó
    MARK_TOP, MARK_H, MARK_PAD = 8, 13, 2     # a kijelölt fejléc-elem fehér doboza (3-3 pont)
    ICON_PITCH = 0
    TILE_PAD, TITLE_BASE, TITLE_LINE, SUB_BASE = 10, 16, 11, 31

    def blit_image(self, x, y, image):
        """Kép a framebufferbe (x, y: framebuffer-pixel); CRT-n az oszlopok
        megkétszerezve, hogy a kép ne legyen keskeny."""
        iw, ih, data = image
        rows = [data[r * iw * 4:(r + 1) * iw * 4] for r in range(ih)]
        stretch = self.sx // self.scale
        if stretch > 1:
            rows = [b''.join(row[i:i + 4] * stretch for i in range(0, len(row), 4)) for row in rows]
        self.s.blit_rows(x, y, rows)

    # -- tervbeli koordináták --
    def rect(self, x, y, w, h, rgb):
        sc, sx = self.scale, self.sx
        self.s.rect(self.ox + x * sx, self.oy + y * sc, w * sx, h * sc, rgb)

    def present(self, y0=0, y1=None):
        y1 = self.H if y1 is None else y1
        self.s.present(self.oy + y0 * self.scale, self.oy + y1 * self.scale)

    # -- oldalak --
    def build(self, name, arg=None):
        if name == 'home':
            items = []
            every = show_every_system()
            for system in arrange(self.systems):
                if system['id'] in self.hidden or not (every or has_games(system)):
                    continue  # alapból csak azok a rendszerek, amelyekben van játék
                count = GAME_COUNTS.get(system['id'], (None,))[0]
                if system['type'] == 'core':
                    sub = 'Core'
                elif count is None:
                    sub = ''
                else:
                    sub = '%d game%s' % (count, '' if count == 1 else 's')
                badge = '%d new' % system['new'] if system['new'] else None
                items.append({'name': system['name'], 'sub': sub, 'badge': badge, 'do': ('system', system),
                              'off': not has_games(system)})  # csak a Show every system-mel látszik
            return {'title': 'Systems', 'items': items, 'empty': '',
                    'strip': None}  # a What's new sáv a 320x240-es tervben még nincs megrajzolva
        if name == 'list':
            system = arg
            if system['type'] == 'games':
                games, report = core_games(system, read_new())
                log('%s: %d games; folders: %s; missing: %s; file types: %s' % (
                    system['name'], len(games), report['folders'], report['missing'], report['types']))
                items = [{'name': g['name'], 'sub': g['sub'], 'new': g['new'], 'path': g['path'],
                          'do': ('game', g)} for g in games]
                empty = empty_message(report)
            else:
                games = arcade_games(system, read_new())
                items = [{'name': g['name'], 'sub': None, 'new': g['new'], 'path': g['path'],
                          'do': ('launch', g['path'])} for g in games]
                empty = 'No launchable files in this folder'
            GAME_COUNTS[system['id']] = (len(items), folder_signature(system))
            return {'title': system['name'], 'items': items, 'system': system, 'empty': empty,
                    'layout': 'detail'}
        if name == 'settings':
            every = show_every_system()
            listed = [s for s in self.systems if every or has_games(s)]
            shown = sum(1 for s in listed if s['id'] not in self.hidden)
            custom = 'All %d systems shown' % shown if shown == len(listed) else \
                '%d of %d systems shown' % (shown, len(listed))
            video = choice_label('video_mode') + ('  shadow mask on' if mask_mode() else '')
            data = whatsnew_load()
            fresh = sum(1 for item in data.get('items', []) if not item.get('played'))
            news = ('%d new' % fresh if fresh else 'Nothing new') if data.get('items') else 'Nothing new yet'
            items = [{'name': 'Customize', 'sub': custom, 'do': ('open', 'customize')},
                     {'name': "What's new", 'sub': ('Hidden, ' + news.lower() if data.get('new_hidden') else news),
                      'off': bool(data.get('new_hidden')), 'do': ('strip_toggle', 'new')},
                     {'name': 'Last played', 'sub': 'Hidden on home' if data.get('recent_hidden') else 'Shown on home',
                      'off': bool(data.get('recent_hidden')), 'do': ('strip_toggle', 'recent')},
                     {'name': 'Box art, logos and info', 'sub': download_status(), 'do': ('download', None)},
                     {'name': 'Exit game combo', 'sub': 'Set' if load_combo() else 'Not set', 'do': ('combo', None)},
                     {'name': 'Screenshot combo', 'sub': 'Set' if load_shot_combo() else 'Not set', 'do': ('combo', 'screenshot')},
                     {'name': 'Video settings', 'sub': video, 'do': ('open', 'video')},
                     {'name': 'Controller settings', 'sub': controllers_sub(), 'do': ('open', 'controller')},
                     {'name': 'System settings', 'sub': 'Network  update  sharing', 'do': ('open', 'system')},
                     {'name': 'Uninstall', 'sub': 'Restore the stock menu', 'do': ('open', 'uninstall')}]
            for utility in utilities():
                items.append({'name': utility['name'], 'sub': 'Utility',
                              'badge': 'New' if utility['new'] else None, 'do': ('launch', utility['path'])})
            return {'title': 'Settings', 'items': items, 'empty': ''}
        if name == 'video':
            items = [{'name': CHOICES[key][0], 'sub': choice_label(key), 'do': ('open_choice', key)}
                     for key in VIDEO_KEYS[:3]]
            items += mask_tiles()  # a videoeffekt helyett: árnyékmaszk minden rendszerre
            items += [{'name': CHOICES[key][0], 'sub': choice_label(key), 'do': ('open_choice', key)}
                      for key in VIDEO_KEYS[3:]]
            return {'title': 'Video settings', 'items': items, 'empty': ''}
        if name == 'system':
            zone = load_settings().get('timezone_name')
            items = [network_tile(),
                     {'name': 'Update All', 'sub': 'Cores and games  marks what is new', 'do': ('update', None)},
                     {'name': 'File sharing', 'sub': ('On' if samba_on() else 'Off') + '  restart to apply',
                      'do': ('samba', None)},
                     {'name': 'Time zone', 'sub': zone.replace('_', ' ') if zone else 'Not set',
                      'do': ('open', 'tz')},
                     {'name': CHOICES['bootcore'][0], 'sub': choice_label('bootcore'),
                      'do': ('open_choice', 'bootcore')},
                     {'name': CHOICES['recents'][0], 'sub': choice_label('recents'),
                      'do': ('open_choice', 'recents')}]
            return {'title': 'System settings', 'items': items, 'empty': ''}
        if name == 'controller':
            items = [{'name': 'Players', 'sub': controllers_sub(), 'do': ('open', 'players')}]
            items += [{'name': CHOICES[key][0], 'sub': choice_label(key), 'do': ('open_choice', key)}
                      for key in CONTROLLER_KEYS]
            return {'title': 'Controller settings', 'items': items, 'empty': ''}
        if name == 'players':
            items = []
            for pad in connected_controllers():
                player = controller_player(pad['uid'])
                size = controller_deadzone(pad['uid'])
                sub = ('Player %d' % player if player else 'Automatic') + ('  deadzone %s' % size if size else '')
                items.append({'name': pad['name'], 'sub': sub, 'do': ('open_page', ('pad', pad))})
            return {'title': 'Players', 'items': items,
                        'empty': 'No controller connected  plug one in and come back'}
        if name == 'pad':
            pad = arg
            player = controller_player(pad['uid'])
            size = controller_deadzone(pad['uid'])
            items = [{'name': 'Automatic' if not n else 'Player %d' % n,
                      'sub': 'Active' if n == player else ('In the order you press a button' if not n else ''),
                      'do': ('player', (pad, n))} for n in range(PLAYERS + 1)]
            items += [{'name': 'Stick deadzone', 'sub': next(l for l, v in DEADZONES if v == size) if
                       size in [v for l, v in DEADZONES] else size, 'do': ('open_page', ('deadzone', pad))}]
            return {'title': pad['name'], 'items': items, 'empty': ''}
        if name == 'deadzone':
            pad = arg
            size = controller_deadzone(pad['uid'])
            items = [{'name': label, 'sub': 'Active' if value == size else '', 'do': ('deadzone', (pad, value))}
                     for label, value in DEADZONES]
            return {'title': 'Stick deadzone', 'items': items, 'empty': ''}
        if name == 'choice':
            title, options = CHOICES[arg]
            current = read_ini_value(arg) or INI_DEFAULTS.get(arg, '')
            items = [{'name': label, 'sub': 'Active' if value == current else '',
                      'do': ('choose', (arg, value))} for label, value in options]
            return {'title': title, 'items': items, 'empty': ''}
        if name == 'keepvideo':
            pending = load_settings().get('video_pending') or {}
            left = max(0, int(pending.get('until', 0) - time.time() + 0.999))
            items = [{'name': 'Keep', 'sub': choice_label('video_mode'), 'do': ('keepvideo', True)},
                     {'name': 'Revert', 'sub': 'Automatically in %d s' % left, 'do': ('keepvideo', False)}]
            return {'title': 'Keep this resolution?', 'items': items, 'empty': ''}
        if name == 'tz':
            items = [{'name': region, 'sub': '', 'do': ('open_tz', region)} for region in TZ_REGIONS
                     if os.path.isdir(os.path.join(ZONEINFO, region))]
            return {'title': 'Time zone', 'items': items, 'empty': 'No time zone data on this system'}
        if name == 'tz_region':
            current = load_settings().get('timezone_name')
            items = []
            for zone in tz_zones(arg):
                label = zone.split('/', 1)[1].replace('/', ' ').replace('_', ' ')
                items.append({'name': label, 'sub': 'Active' if zone == current else '', 'do': ('timezone', zone)})
            return {'title': 'Time zone  ' + arg, 'items': items, 'empty': ''}
        if name == 'effects':
            current = (read_ini_value('preset_default') or '')
            current = current[:-4] if current.lower().endswith('.ini') else current
            items = [{'name': 'Off', 'sub': 'Active' if not current else 'No effect',
                      'badge': None, 'do': ('effect', None)}]
            for rel, label, folder in list_presets():
                items.append({'name': label, 'sub': 'Active' if rel == current else (folder or 'Preset'),
                              'do': ('effect', rel)})
            return {'title': 'Video effect for every system', 'items': items,
                    'empty': 'No presets found in the Presets folder'}
        if name == 'maskmode':
            mode = mask_mode()
            items = [{'name': label, 'sub': 'Active' if value == mode else '', 'do': ('maskmode', value)}
                     for label, value in MASK_MODES]
            return {'title': 'Shadow mask', 'items': items, 'empty': ''}
        if name == 'masks':
            folder = arg or ''
            current = (current_mask() or '').lower()
            dirs, types = mask_folder(folder)
            items = []
            for (name_, flipped), rel in types:
                label, year = mask_split(name_)
                items.append({'name': label.replace('~', '') + (' Flipped' if flipped else ''),
                              'sub': 'Active' if rel.lower() == current else year, 'do': ('mask', rel)})
            for d in dirs:
                sub = (folder + '/' + d) if folder else d
                inside = current.startswith(sub.lower() + '/')
                items.append({'name': d, 'sub': 'Active inside' if inside else 'Folder',
                              'do': ('open_page', ('masks', sub))})
            title = folder.rsplit('/', 1)[-1] if folder else 'Mask type'
            return {'title': title, 'items': items, 'empty': 'No masks found in the Shadow_Masks folder'}
        if name == 'uninstall':
            items = [{'name': 'Cancel', 'sub': 'Keep dosi-dosi', 'do': ('back', None)},
                     {'name': 'Remove, keep box art', 'sub': 'Box art, screenshots and settings stay',
                      'do': ('uninstall', False)},
                     {'name': 'Remove everything', 'sub': 'Box art and settings too', 'do': ('uninstall', True)}]
            return {'title': 'Uninstall dosi-dosi', 'items': items, 'empty': ''}
        if name == 'customize':
            every = show_every_system()
            # Elöl a két általános kapcsoló, utána a rendszerek egyenként.
            items = [{'name': 'Show every system', 'sub': 'On' if every else 'Off  only with games',
                      'do': ('every', None)},
                     {'name': 'Arcade clones', 'sub': 'Shown' if arcade_clones_shown() else 'Hidden',
                      'do': ('clones', None)}]
            items += [{'name': s['name'], 'sub': 'Shown' if s['id'] not in self.hidden else 'Hidden',
                       'check': s['id'] not in self.hidden, 'do': ('toggle', s['id'])}
                      for s in arrange(self.systems) if every or has_games(s)]
            # Szöveges gombok a rács fölött: balra a sorrend, jobbra mindet elrejt/mutat.
            toolbar = [('Arrange by games', ('arrange', 'games')), ('Arrange by ABC', ('arrange', 'abc')),
                       ('Hide all', ('all', False)), ('Show all', ('all', True))]
            return {'title': 'Customize', 'items': items, 'empty': 'No systems with games found',
                    'toolbar': toolbar}
        raise ValueError(name)

    def open(self, name, arg=None, push=True):
        if push:
            self.stack.append(self.state)
        self.page_name, self.page_arg = name, arg
        self.page = self.build(name, arg)
        self.transition = True  # a következő kirajzolás maszkos átmenettel kerül ki
        self.selected, self.scroll, self.in_header = 0, 0, False
        self.header_index, self.in_bar = 0, False
        self.in_toolbar, self.toolbar_index = False, 0
        self.tab_focus = 0
        self.in_strip, self.strip_index, self.strip_close, self.strip_scroll = False, 0, False, 0

    @property
    def state(self):
        return (self.page_name, self.page_arg, self.selected, self.scroll)

    def leave(self):
        """Egy játéklista elhagyásakor az újdonságai látottnak számítanak."""
        if self.page_name == 'list':
            mark_seen([item['path'] for item in self.page.get('all', self.page['items']) if item.get('new')])
            self.systems = find_systems()

    def back(self):
        if not self.stack:
            return  # a főmenüből csak az X lép ki, véletlenül ne lehessen
        self.leave()
        name, arg, selected, scroll = self.stack.pop()
        self.page_name, self.page_arg = name, arg
        self.page = self.build(name, arg)
        self.transition = True
        self.selected = min(selected, max(0, len(self.page['items']) - 1))
        self.scroll, self.in_header = scroll, False
        self.in_bar = self.in_toolbar = False
        self.in_strip, self.strip_close = False, False
        self.keep_visible()

    def go_section(self, section):
        if section == 'exit':
            self.result = 'exit'
            return
        if section == 'restart':
            # Véletlenül ne induljon újra: 3 másodpercen belül másodszor is A kell.
            if time.time() - self.restart_asked > 3:
                self.restart_asked = time.time()
                self.status = 'Press A again to restart'
                return
            self.status = 'Restarting'
            self.render()
            log('Restart requested from the menu.')
            restart_now()
            return
        self.leave()
        if section == 'home':
            self.stack = []
            self.open('home', push=False)
        elif self.page_name != 'settings':
            self.open('settings')

    # -- műveletek --
    def activate(self):
        if self.in_header and isinstance(self.header_icons()[self.header_index][1], tuple):
            stop = self.header_icons()[self.header_index][1]
            if stop[0] == 'toolbar':
                kind, value = self.page['toolbar'][stop[1]][1]
                if kind == 'all':
                    self.set_all(value)
            elif stop == ('tabs',):
                tabs = [value for _, (kind, value) in self.page['toolbar'] if kind == 'arrange']
                if 0 <= self.tab_focus < len(tabs):
                    self.set_arrangement(tabs[self.tab_focus])
            return
        if self.in_header:
            section = self.header_icons()[self.header_index][1]
            if section == 'search':
                self.keyboard = {'text': self.page.get('query', ''), 'row': 0, 'col': 0, 'unit': 0.5}
                self.in_header = False
            elif section == 'close':
                self.close_detail()
            elif section == 'clear':
                self.clear_search()
            elif section == 'back_home':
                if self.stack:
                    self.back()  # egy szinttel feljebb, mint a B gomb
                else:
                    self.go_section('home')
            else:
                self.go_section(section)
            return
        items = self.page['items']
        if not items:
            return
        item = items[self.selected]
        kind, value = item['do']
        if kind == 'open':
            self.open(value)
        elif kind == 'system':
            if value['type'] in ('list', 'games'):
                self.open('list', value)
            else:
                self.start(value['path'], item['name'], [value['path']] + [
                    f for f in read_new() if any(f.startswith(d + '/') for d in value['game_dirs'])])
        elif kind == 'launch':
            self.start(value, item['name'], [value])
            if self.result and self.page_name == 'list':
                remember_played(self.page['system'], item['name'], value)
        elif kind == 'game':
            self.start(value['path'], item['name'], [value['path']],
                       lambda: launch_game(self.page['system'], value))
            if self.result:
                remember_played(self.page['system'], item['name'], value['path'])
        elif kind == 'strip_toggle':
            key = 'new_hidden' if value == 'new' else 'recent_hidden'
            whatsnew_update(lambda data: data.__setitem__(key, not data.get(key)))
            keep = self.selected
            self.page = self.build('settings')
            self.selected = keep
        elif kind == 'download':
            if not DOWNLOAD['running']:
                import threading
                threading.Thread(target=download_boxart, args=(self.systems, set(self.hidden)), daemon=True).start()
                self.status = 'Download started'
        elif kind == 'back':
            self.back()
        elif kind == 'uninstall':
            self.status = 'Removing everything'
            self.render()
            try:
                uninstall(remove_boxart=value)
            except Exception:  # noqa: BLE001
                log(traceback.format_exc())
            self.status = 'Removed restarting with the stock menu'
            self.render()
            time.sleep(2)
            restart_now()
        elif kind == 'combo':
            self.learner_target = value or 'exit'
            SHOT_STATE['learning'] = True
            self.learner = ComboLearner()
            if not self.learner.devices:
                self.learner.close()
                self.learner = None
                SHOT_STATE['learning'] = False
                self.status = 'No controller found'
        elif kind == 'open_choice':
            self.open('choice', value)
        elif kind == 'open_page':
            self.open(*value)
        elif kind == 'open_tz':
            self.open('tz_region', value)
        elif kind == 'choose':
            key, option = value
            if key == 'video_mode':
                self.change_video_mode(option)
                return
            try:
                write_ini_value(key, option or None)
                self.status = 'Saved: it applies from the next core you start'
            except OSError as error:
                self.status = 'Could not save the change'
                log('MiSTer.ini write failed: %r' % (error,))
            self.back()  # vissza a beállítások listájára, az új értékkel
        elif kind in ('player', 'deadzone'):
            pad, option = value
            try:
                if kind == 'player':
                    set_controller_player(pad['uid'], option)
                else:
                    set_controller_deadzone(pad['uid'], option)
                self.status = 'Saved: it applies from the next core you start'
            except OSError as error:
                self.status = 'Could not save the change'
                log('MiSTer.ini write failed: %r' % (error,))
            self.back()
        elif kind == 'keepvideo':
            self.finish_video_mode(value)
        elif kind == 'update':
            if not os.path.exists(os.path.join(ROOT, 'Scripts', 'update_all.sh')):
                self.status = 'Update All is not installed'
            else:
                self.result = 'update'
        elif kind == 'samba':
            try:
                set_samba(not samba_on())
                item['sub'] = ('On' if samba_on() else 'Off') + '  restart to apply'
            except OSError as error:
                self.status = 'Could not change it'
                log('Samba: %r' % (error,))
        elif kind == 'timezone':
            try:
                set_timezone(value)
                self.status = 'Saved: restart to apply'
            except OSError as error:
                self.status = 'Could not save the change'
                log('Time zone: %r' % (error,))
            keep = self.selected
            self.page = self.build('tz_region', self.page_arg)
            self.selected = keep
        elif kind == 'effect':
            try:
                write_ini_value('preset_default', value)
                self.status = 'Saved: it applies from the next game you start'
            except OSError as error:
                self.status = 'Could not save the change'
                log('MiSTer.ini write failed: %r' % (error,))
            keep = self.selected
            self.page = self.build('effects')
            self.selected = keep
        elif kind in ('mask', 'maskmode', 'maskall'):
            try:
                if kind == 'mask':
                    if value:
                        mode = mask_mode()
                        write_ini_value('shmask_default', value)
                        if not mode:
                            set_mask_mode(False, False)
                    else:
                        write_ini_value('shmask_mode_default', '0')
                    while self.stack and self.page_name != 'video':  # vissza a Video settingsre
                        self.back()
                elif kind == 'maskmode':
                    write_ini_value('shmask_mode_default', str(value))
                    self.back()
                    if value and not read_ini_value('shmask_default'):
                        self.open('masks')  # bekapcsoláskor rögtön a típus kiválasztása
                else:
                    count = use_mask_everywhere()
                    self.status = '%d system%s now use%s this mask' % (count, 's' if count != 1 else '',
                                                                      '' if count != 1 else 's')
                if kind != 'maskall':
                    self.status = 'Saved: it applies from the next game you start'
            except OSError as error:
                self.status = 'Could not save the change'
                log('Shadow mask change failed: %r' % (error,))
            if self.page_name == 'video':
                keep = self.selected
                self.page = self.build('video')
                self.selected = min(keep, len(self.page['items']) - 1)
        elif kind == 'network':
            item.clear()
            item.update(network_tile())  # A: frissítés
        elif kind == 'every':
            every = not show_every_system()
            if not save_setting('show_every_system', every):
                self.status = 'Could not save the change'
            item['sub'] = 'On' if every else 'Off  only with games'
            if self.page_name == 'customize':  # a rendszerlista ettől függ
                keep = self.selected
                self.page = self.build('customize')
                self.selected = keep
        elif kind == 'clones':
            shown = not arcade_clones_shown()
            if not save_setting('arcade_clones', shown):
                self.status = 'Could not save the change'
            item['sub'] = 'Shown' if shown else 'Hidden'
            GAME_COUNTS.pop('arcade', None)  # a darabszám a beállítástól függ
            import threading
            threading.Thread(target=update_counts, args=(self.systems,), daemon=True).start()
        elif kind == 'toggle':
            if value in self.hidden:
                self.hidden.discard(value)
            else:
                self.hidden.add(value)
            item['check'] = value not in self.hidden
            item['sub'] = 'Shown' if item['check'] else 'Hidden'
            if not save_hidden(self.hidden):
                self.status = 'Could not save the change'

    def change_video_mode(self, option):
        """Új felbontás biztonsági visszaállással: a menümag újratöltése után
        15 másodperc van a megerősítésre, különben visszaáll a régire (ha a tévé
        nem mutat képet, magától)."""
        old = read_ini_value('video_mode')
        if option == (old or ''):
            self.back()
            return
        try:
            save_setting('video_pending', {'old': old, 'until': 0})
            write_ini_value('video_mode', option or None)
        except OSError as error:
            self.status = 'Could not save the change'
            log('MiSTer.ini write failed: %r' % (error,))
            return
        log('Video mode %s -> %s, reloading the menu core.' % (old, option))
        self.status = 'Changing the resolution'
        self.render()
        try:
            launch(os.path.join(ROOT, 'menu.rbf'))
            self.result = 'launched'
        except OSError as error:
            self.status = 'Restart to apply the resolution'
            log('Menu core reload failed: %r' % (error,))

    def finish_video_mode(self, keep):
        pending = load_settings().get('video_pending') or {}
        save_setting('video_pending', None)
        self.video_until = 0
        if keep:
            log('Video mode kept.')
            self.stack = []
            self.open('home', push=False)
            self.open('settings')
            self.open('video')
            return
        try:
            write_ini_value('video_mode', pending.get('old'))
            log('Video mode reverted to %s.' % pending.get('old'))
            launch(os.path.join(ROOT, 'menu.rbf'))
            self.result = 'launched'
        except OSError as error:
            log('Video mode revert failed: %r' % (error,))

    def set_arrangement(self, value):
        if not save_setting('arrange', value):
            self.status = 'Could not save the change'
        keep = (self.selected, self.header_index)
        self.page = self.build(self.page_name, self.page_arg)
        self.selected, self.header_index = keep

    def set_all(self, value):
        """Az oldalon látható összes rendszer egyszerre: elrejtés vagy megjelenítés."""
        for other in self.page['items']:
            if other['do'][0] != 'toggle':
                continue
            if value:
                self.hidden.discard(other['do'][1])
            else:
                self.hidden.add(other['do'][1])
            other['check'] = value
            other['sub'] = 'Shown' if value else 'Hidden'
        if not save_hidden(self.hidden):
            self.status = 'Could not save the change'
        self.render()

    def start(self, path, name, seen, starter=None):
        self.status = 'Launching'
        self.render()
        try:
            (starter or (lambda: launch(path)))()
        except OSError as error:
            self.status = 'Could not launch %s' % error.strerror
            log('Launch error %s: %r' % (path, error))
            return
        mark_seen(seen)
        self.result = 'launched'

    def is_detail(self):
        return self.page.get('layout') == 'detail'

    def grid_top(self):
        return self.GRID_Y

    def grid_bar(self):
        """ABC-sáv a főmenü alján, ha a rendszerek nem férnek ki egy képernyőre."""
        return False  # a 320x240-es terven a rendszerek görgetve érhetők el

    def bottom_buttons(self):
        """Az oldal alján lévő szöveges gombok (Customize: Hide all, Show all)."""
        return [(n, label, value) for n, (label, (kind, value)) in enumerate(self.page.get('toolbar') or [])
                if kind == 'all']

    def rows(self):
        bottom = 48 if self.grid_bar() else self.MARGIN_Y
        if self.bottom_buttons():
            bottom = 24 + self.MARGIN_Y // 2  # a gombsor helye alul
        if self.page.get('strip'):
            bottom = self.STRIP_H + self.FOOT_H
        return max(1, (self.H - self.grid_top() - bottom + self.GAP) // self.PITCH_Y)

    def keep_visible(self):
        if self.is_detail():
            return
        row = self.selected // self.COLUMNS
        if row < self.scroll:
            self.scroll = row
        elif row >= self.scroll + self.rows():
            self.scroll = row - self.rows() + 1

    ALPHABET = '#ABCDEFGHIJKLMNOPQRSTUVWXYZ'  # '#': számmal (vagy nem betűvel) kezdődő címek

    def letters(self):
        """Minden játék kezdőbetűje (a zárójelek és írásjelek nélküli cím szerint)."""
        items = self.page['items']
        cached = self.page.get('_letters')
        if cached and cached[0] is items:
            return cached[1]
        import unicodedata
        letters = []
        for item in items:
            title = re.sub(r'^[^0-9A-Za-z\u00c0-\u024f]+', '', strip_tags(item['name'])[0])
            first = unicodedata.normalize('NFKD', title[:1])[:1].upper()
            letters.append(first if 'A' <= first <= 'Z' else '#')  # pl. 1941, 1944: a '#' alá
        self.page['_letters'] = (items, letters)
        return letters

    def bar_jump(self, action):
        """Az ABC-sávon balra/jobbra: az előző/következő betű első elemére."""
        letters = self.letters()
        present = sorted(set(letters) & set(self.ALPHABET))
        current = letters[self.selected]
        if current in self.ALPHABET:
            options = [c for c in present if (c > current if action == 'right' else c < current)]
        else:  # számmal kezdődő elemnél az A-tól indulunk
            options = present if action == 'right' else []
        if options:
            self.selected = letters.index(options[0] if action == 'right' else options[-1])

    def enter_bar(self):
        """A sávra lépéskor rögtön legyen kijelölt betű."""
        self.in_bar = True
        letters = self.letters()
        if letters[self.selected] not in self.ALPHABET:
            present = sorted(set(letters) & set(self.ALPHABET))
            if present:
                self.selected = letters.index(present[0])

    def draw_bar(self):
        """ABC-sáv a játéknézet alján: a betűk egyenletesen a 15..305 közti sávban,
        a mostani játék betűje fehér, a többi szürke (ami nincs, sötétebb)."""
        base = self.H - 10
        self.rect(0, self.H - 24, self.W, 24, BLACK)
        letters = self.letters()
        current = letters[self.selected] if letters else ''
        chars = self.ALPHABET
        font = self.smaller_bold
        top = font.band_top(base)
        widths = [font.width(c) for c in chars]
        gap = (self.W - 2 * self.GRID_X - sum(widths)) / (len(chars) - 1)  # egyenletes közök
        for number, char in enumerate(chars):
            x = self.GRID_X + sum(widths[:number]) + int(number * gap + 0.5)
            if char == current and self.in_bar:
                font.box(x, top, char, WHITE)
                font.draw_top(x, top, char, BLACK, WHITE)
                continue
            font.draw_top(x, top, char, WHITE if char == current else GRAY_DETAIL, BLACK)

    BACK = ('', 'back_home', None)  # balra nyíl a cím előtt: egy szinttel feljebb

    def header_icons(self):
        """A fejléc kiválasztható elemei balról jobbra. A főmenüben jobbra a ×
        (kilépés); bent a cím előtt balra nyíl visz a főmenübe, és nincs ×.
        Aktív keresésnél a nyíl után a keresés címkéje jön: rajta az A törli."""
        if self.page_name == 'home':
            return self.ICONS
        # A × helye nem marad üresen: a többi ikon egy hellyel jobbra csúszik.
        # Bent (Settings, Customize stb.) nincsenek jobb oldali ikonok: azok a
        # főmenühöz tartoznak. A fülek egy közös állomás, a gombok külön-külön.
        if not self.is_detail():
            toolbar = self.page.get('toolbar') or []
            entries = []
            if any(kind == 'arrange' for _, (kind, _) in toolbar):
                entries.append((None, ('tabs',), None))
            return [self.BACK] + entries  # a többi gomb (Hide all, Show all) alul van
        chip = [(None, 'clear', None)] if self.page.get('query') else []
        return [self.BACK] + chip + [(g, s, r - self.ICON_PITCH) for g, s, r in self.DETAIL_ICONS if s != 'close']

    def move(self, action):
        count, cols = len(self.page['items']), self.COLUMNS
        if self.in_strip:
            self.strip_move(action)
            return
        if self.in_header:
            stop = self.header_icons()[self.header_index][1]
            tabs = [value for _, (kind, value) in (self.page.get('toolbar') or []) if kind == 'arrange']
            if stop == ('tabs',) and action in ('left', 'right'):
                # A füleken balra-jobbra csak a kijelölés lép (az A választ);
                # a szélső fülön túl lépve megy tovább a kijelölés.
                target = self.tab_focus + (1 if action == 'right' else -1)
                if 0 <= target < len(tabs):
                    self.tab_focus = target
                    return
            if action == 'left':
                self.header_index = max(0, self.header_index - 1)
                self.tab_focus = len(tabs) - 1  # balról érkezve a fülekre: a jobb szélső
            elif action == 'right':
                self.header_index = min(len(self.header_icons()) - 1, self.header_index + 1)
                self.tab_focus = 0
            elif action == 'down' and (count or self.is_detail()):
                self.in_header = False
            elif action == 'down' and self.bottom_buttons():
                self.in_header, self.in_toolbar = False, True
            elif action == 'down' and self.page.get('strip'):
                self.in_header, self.in_strip = False, True
            return
        if self.in_toolbar:  # az alsó gombsor
            if action == 'left':
                self.toolbar_index = max(0, self.toolbar_index - 1)
            elif action == 'right':
                self.toolbar_index = min(len(self.bottom_buttons()) - 1, self.toolbar_index + 1)
            elif action == 'up':
                self.in_toolbar = False
                if not count:
                    self.in_header, self.header_index = True, 0
            return
        if self.in_bar and not self.is_detail():  # a főmenü ABC-sávja
            if action in ('left', 'right'):
                self.bar_jump(action)
                self.keep_visible()
            elif action == 'up':
                self.in_bar = False
            return
        if self.is_detail():
            if self.in_bar:  # az ABC-sávon: a betűk között lépve a lista odaugrik
                if action in ('left', 'right'):
                    self.bar_jump(action)
                elif action == 'up':
                    self.in_bar = False
                return
            if action == 'up':
                self.in_header, self.header_index = True, 0
            elif action == 'down' and count:
                self.enter_bar()  # számmal kezdődő játéknál rögtön az első betűre
            elif action == 'left' and count:
                self.selected = max(0, self.selected - 1)
            elif action == 'right' and count:
                self.selected = min(count - 1, self.selected + 1)
            return
        index = self.selected
        if action == 'left' and index % cols:
            index -= 1
        elif action == 'right' and index % cols < cols - 1 and index + 1 < count:
            index += 1
        elif action == 'up':
            if index >= cols:
                index -= cols
            elif self.page.get('toolbar'):
                # Oszloponként: bal oldalt a vissza nyíl, középen a fülek, jobbra a gombok.
                self.in_header = True
                self.header_index = min(index % cols, len(self.header_icons()) - 1)
                tabs = [value for _, (kind, value) in self.page['toolbar'] if kind == 'arrange']
                self.tab_focus = tabs.index(arrangement()) if arrangement() in tabs else 0
                return
            else:
                self.in_header = True
                self.header_index = min(index % cols, len(self.header_icons()) - 1)
                return
        elif action == 'down':
            if index + cols < count:
                index += cols
            elif count and index // cols < (count - 1) // cols:
                index = count - 1
            elif self.page.get('strip'):
                self.in_strip, self.strip_close = True, False  # a legalsó sorból a sávra
                return
            elif self.bottom_buttons():
                self.in_toolbar = True  # a legalsó sorból az alsó gombsorra
                self.toolbar_index = min(self.toolbar_index, len(self.bottom_buttons()) - 1)
                return
            elif self.grid_bar():
                self.enter_bar()
                self.keep_visible()
                return
        self.selected = index
        self.keep_visible()

    def handle(self, action):
        if self.learner:
            return  # tanulás közben a gombnyomások a kombinációhoz tartoznak
        self.status = ''
        if self.keyboard:
            self.keyboard_action(action)
        elif self.in_strip and action == 'ok':
            self.strip_activate()
        elif self.in_strip and action == 'back':
            self.in_strip = self.strip_close = False
        elif self.in_bar and action in ('back', 'ok'):
            self.in_bar = False
        elif self.in_toolbar and action == 'back':
            self.in_toolbar = False
        elif self.in_toolbar and action == 'ok':
            buttons = self.bottom_buttons()
            if buttons:
                self.set_all(buttons[min(self.toolbar_index, len(buttons) - 1)][2])
        elif action == 'back':
            if self.page.get('query'):
                self.clear_search()
            else:
                self.back()
        elif action == 'ok':
            self.activate()
        else:
            if not self.page['items'] and action == 'up' and not self.is_detail():
                self.in_header = True
            self.move(action)

    # -- keresés --
    def close_detail(self):
        """A × a játékoknál: ha van keresés, azt törli, különben vissza."""
        if self.page.get('query'):
            self.clear_search()
        else:
            self.back()

    def run_search(self, query):
        query = ' '.join(query.split())
        page = self.page
        if not query:
            self.clear_search()
            return
        if 'all' not in page:  # az eredeti állapot, amire a törlés visszaáll
            page['all'], page['all_empty'], page['saved'] = page['items'], page['empty'], self.selected
        words = re.sub(r'[^a-z0-9]+', ' ', query.lower()).split()

        def found(item):
            text = ' ' + re.sub(r'[^a-z0-9]+', ' ', item['name'].lower()) + ' '
            return all(word in text for word in words)
        page['items'] = [item for item in page['all'] if found(item)]
        page['query'], page['empty'] = query, 'No results for ' + query
        self.selected, self.in_header, self.in_bar = 0, False, False
        log('Search %s in %s: %d results.' % (query, page['title'], len(page['items'])))

    def clear_search(self):
        page = self.page
        if 'all' in page:
            page['items'], page['empty'] = page.pop('all'), page.pop('all_empty')
            self.selected = min(page.pop('saved'), max(0, len(page['items']) - 1))
        page.pop('query', None)
        self.in_header = self.in_bar = False

    def key_box(self, row, col):
        """(x, y, szélesség, felirat) a tervben."""
        x0 = (self.W - (10 * self.KEY_W + 9 * self.KEY_GAP)) // 2
        start = sum(units for _, units in self.KEYS[row][:col])
        label, units = self.KEYS[row][col]
        return (x0 + start * (self.KEY_W + self.KEY_GAP), self.KB_Y + row * (self.KEY_H + self.KEY_GAP),
                units * self.KEY_W + (units - 1) * self.KEY_GAP, label)

    def draw_key(self, row, col, active):
        x, y, w, label = self.key_box(row, col)
        fill = WHITE if active else TILE
        self.rect(x, y, w, self.KEY_H, fill)
        color = BLACK if active else WHITE
        if len(label) == 1:
            self.large.draw(x + (w - self.large.width(label)) // 2, y + 14, label, color, fill)
        else:
            self.small.draw(x + (w - self.small.width(label)) // 2, y + 14, label, color, fill)
        return y

    def draw_field(self):
        x = (self.W - (10 * self.KEY_W + 9 * self.KEY_GAP)) // 2
        w = 10 * self.KEY_W + 9 * self.KEY_GAP
        y = self.FIELD_Y
        self.rect(x, y, w, 20, TILE)
        text = self.large.normalize(self.keyboard['text'])
        while text and self.large.width(text) > w - 24:
            text = text[1:]  # hosszú szövegnél a vége látszik
        used = self.large.draw(x + 7, y + 14, text, WHITE, TILE) if text else 0
        if self.keyboard['text'].endswith(' ') and text:
            used += self.large.space + 1
        self.rect(x + 7 + used + (2 if used else 0), y + 15, 5, 2, WHITE)  # kurzor (aláhúzás)

    def draw_learner(self, progress_only=False):
        bar_w, y = 120, self.H // 2
        x = (self.W - bar_w) // 2
        if not progress_only:
            shot = getattr(self, 'learner_target', 'exit') == 'screenshot'
            self.draw_header('Screenshot combo' if shot else 'Exit game combo', icons=[])
            lines = ['Hold the buttons you want to use',
                     'for screenshots for 2 seconds' if shot else 'to leave a game for 2 seconds']
            for number, line in enumerate(lines):
                self.smaller.draw((self.W - self.smaller.width(line)) // 2, y - 22 + number * 11, line, WHITE, BLACK)
        self.rect(x, y, bar_w, 2, TILE)
        self.rect(x, y, int(bar_w * self.learner.progress), 2, WHITE)
        self.present(y, y + 2)

    def tick(self):
        """A menü ciklusa hívja: a felbontás-visszaszámlálás és a gombkombináció tanulása."""
        if (self.page_name == 'home' and not self.keyboard and not self.learner
                and getattr(self, 'shown_minute', None) not in (None, time.strftime('%H:%M'))):
            self.render()  # percenként frissül az óra
        if self.video_until:  # a visszaszámlálás akkor is fut, ha elnavigált az oldalról
            left = int(self.video_until - time.time() + 0.999)
            if left <= 0:
                self.finish_video_mode(False)
            elif left != getattr(self, 'shown_left', None) and self.page_name == 'keepvideo':
                self.shown_left = left
                keep = self.selected
                self.page = self.build('keepvideo')
                self.selected = keep
                self.render()
            return
        if not self.learner:
            return
        before = self.learner.progress
        result = self.learner.poll()
        if result is None:
            if self.learner.progress != before:
                self.draw_learner(progress_only=True)
            return
        self.learner.close()
        self.learner = None
        SHOT_STATE['learning'] = False
        if result:
            hid_id, masks = result
            shot = getattr(self, 'learner_target', 'exit') == 'screenshot'
            key = 'screenshot_combo' if shot else 'exit_combo'
            saved = save_setting(key, {'id': hid_id, 'masks': {str(k): v for k, v in masks.items()}})
            label = 'Screenshot combo' if shot else 'Exit game combo'
            self.status = label + ' saved' if saved else 'Could not save the change'
            log('%s learned: %s %r' % (label, hid_id, masks))
        else:
            self.status = 'No buttons held try again'
        keep = self.selected
        self.page = self.build('settings')
        self.selected = keep
        self.render()

    def render_keyboard(self):
        # A cím előtt vissza nyíl (row -1 = kijelölve): az A vagy a B bezárja a keresést.
        on_back = self.keyboard.get('row') == -1
        saved = self.in_header, self.header_index
        self.in_header, self.header_index = on_back, 0
        self.draw_header('Search ' + self.page['title'], icons=[self.BACK])
        self.in_header, self.header_index = saved
        self.draw_field()
        for row in range(len(self.KEYS)):
            for col in range(len(self.KEYS[row])):
                self.draw_key(row, col, (row, col) == (self.keyboard['row'], self.keyboard['col']))

    def keyboard_action(self, action):
        kb = self.keyboard
        if kb['row'] == -1:  # a fejléc vissza nyilán
            if action == 'down':
                kb['row'] = 0
                self.render_keyboard()
                self.present()
            elif action in ('ok', 'back'):
                self.keyboard = None
            return
        if action == 'up' and kb['row'] == 0:
            kb['row'] = -1
            self.render_keyboard()
            self.present()
            return
        if action in ('left', 'right', 'up', 'down'):
            row, col = kb['row'], kb['col']
            if action == 'left':
                col = max(0, col - 1)
            elif action == 'right':
                col = min(len(self.KEYS[row]) - 1, col + 1)
            else:
                row = max(0, min(len(self.KEYS) - 1, row + (1 if action == 'down' else -1)))
                start = 0  # az az oszlop, amelyik az előző helyen van
                for col, (_, units) in enumerate(self.KEYS[row]):
                    if start <= kb['unit'] < start + units:
                        break
                    start += units
            if (row, col) == (kb['row'], kb['col']):
                return
            if action in ('left', 'right'):
                start = sum(units for _, units in self.KEYS[row][:col])
                kb['unit'] = start + self.KEYS[row][col][1] / 2
            ys = [self.draw_key(kb['row'], kb['col'], False), self.draw_key(row, col, True)]
            kb['row'], kb['col'] = row, col
            self.present(min(ys), max(ys) + self.KEY_H)
            return
        if action == 'ok':
            label = self.KEYS[kb['row']][kb['col']][0]
            if label == 'Search':
                self.keyboard = None
                self.run_search(kb['text'])
                return
            if label == 'Del':
                kb['text'] = kb['text'][:-1]
            elif label == 'Space':
                if kb['text'] and not kb['text'].endswith(' '):
                    kb['text'] += ' '
            elif len(kb['text']) < 30:
                kb['text'] += label
        elif action == 'back':
            if not kb['text']:
                self.keyboard = None  # üres mezőnél a B bezárja a keresést
                return
            kb['text'] = kb['text'][:-1]
        self.draw_field()
        self.present(self.FIELD_Y, self.FIELD_Y + 50)

    # -- rajzolás --
    def tile_active(self, index):
        return index == self.selected and not (self.in_header or self.in_toolbar or self.in_bar or self.in_strip)

    # -- What's new / Last played sáv a főmenü alján --
    STRIP_H, FOOT_H = 210, 40   # a sáv, és fölötte a felnyomott lábléc
    CARD_MIN_W, CARD_H, CARD_GAP = 140, 114, 22  # a köz ugyanannyi, mint a csempék között
    SQUARES = [(150, 60, 40), (60, 110, 60), (70, 70, 140), (110, 60, 120), (140, 110, 40),
               (40, 100, 120), (130, 70, 90), (90, 120, 70), (60, 90, 140), (140, 80, 50)]

    def strip_content(self):
        """A főmenü alsó sávja: ha van újdonság, a What's new, különben a Last
        played. Amit a felhasználó ×-szel elvett, az nem látszik."""
        data = whatsnew_load()
        systems = {system['id']: system for system in self.systems}

        def short(system):
            return system['name'].upper()
        if data.get('items') and not data.get('new_hidden'):
            cards = []
            for item in data['items']:
                system = systems.get(item['system'])
                if not system:
                    continue
                card = {'kind': item['kind'], 'system': system, 'group': short(system),
                        'played': item.get('played'), 'path': item.get('path')}
                if item['kind'] == 'game':
                    if not os.path.exists(item['path']):
                        continue
                    card.update(title=strip_tags(item['name'])[0] or item['name'], sub='New game', name=item['name'])
                elif item['kind'] == 'system':
                    card.update(title=system['name'], sub='New system', name=system['name'])
                else:
                    tried = item.get('try')
                    card.update(title=system['name'], name=system['name'],
                                sub='Core updated, try %s' % strip_tags(tried['name'])[0] if tried else 'Core updated')
                    card['path'] = tried['path'] if tried else None
                    card['try_name'] = tried['name'] if tried else None
                cards.append(card)
            if cards:
                oldest = min(item.get('added', 0) for item in data['items'])
                unplayed = sum(1 for c in cards if not c['played'])
                note = ('%d new since %s' % (unplayed, time.strftime('%d %b', time.localtime(oldest)).lstrip('0'))
                        if unplayed else 'All tried')
                return {'kind': 'new', 'title': "WHAT'S NEW", 'note': note, 'cards': cards}
        if data.get('recent') and not data.get('recent_hidden'):
            cards = []
            for entry in data['recent']:
                system = systems.get(entry['system'])
                if not system or not os.path.exists(entry['path']):
                    continue
                cards.append({'kind': 'game', 'system': system, 'group': None, 'played': False,
                              'path': entry['path'], 'name': entry['name'],
                              'title': strip_tags(entry['name'])[0] or entry['name'], 'sub': system['name']})
            if cards:
                return {'kind': 'recent', 'title': 'LAST PLAYED', 'note': '', 'cards': cards}
        return None

    def strip_layout(self):
        """Egész számú, egyforma kártya fér ki: a szélek 20 pontosak, mint a
        csempéknél, a közök mindenhol egyformák."""
        room = self.W - 40
        count = max(1, (room + self.CARD_GAP) // (self.CARD_MIN_W + self.CARD_GAP))
        width = (room - (count - 1) * self.CARD_GAP) // count
        return count, width

    def strip_keep_visible(self):
        # strip_scroll: az első látható kártya sorszáma (egész kártyánként görget)
        count, _ = self.strip_layout()
        if self.strip_index >= self.strip_scroll + count:
            self.strip_scroll = self.strip_index - count + 1
        if self.strip_index < self.strip_scroll:
            self.strip_scroll = self.strip_index

    def resume_strip(self):
        """A sávból indított játék után a főmenüben a sáv következő eleme a kijelölt."""
        resume = load_settings().get('strip_resume')
        if not resume:
            return
        save_setting('strip_resume', None)
        strip = self.page.get('strip')
        if strip and strip['kind'] == resume.get('kind') and strip['cards']:
            self.in_strip = True
            self.strip_index = min(resume.get('index', 0), len(strip['cards']) - 1)
            self.strip_keep_visible()

    def strip_move(self, action):
        cards = self.page['strip']['cards']
        if self.strip_close:
            if action == 'down':
                self.strip_close = False
            elif action == 'up':
                self.in_strip = self.strip_close = False
                if not self.page['items']:
                    self.in_header, self.header_index = True, 0
            return
        if action == 'left':
            self.strip_index = max(0, self.strip_index - 1)
        elif action == 'right':
            self.strip_index = min(len(cards) - 1, self.strip_index + 1)
        elif action == 'up':
            self.strip_close = True
        self.strip_keep_visible()

    def strip_activate(self):
        strip = self.page['strip']
        if self.strip_close:  # ×: a sáv eltűnik (a Settingsből visszatehető)
            key = 'new_hidden' if strip['kind'] == 'new' else 'recent_hidden'
            whatsnew_update(lambda data: data.__setitem__(key, True))
            self.page = self.build('home')
            self.in_strip = self.strip_close = False
            self.selected = min(self.selected, max(0, len(self.page['items']) - 1))
            self.keep_visible()
            return
        card = strip['cards'][self.strip_index]
        system = card['system']
        if card['kind'] == 'system':
            whatsnew_update(lambda data: [item.__setitem__('played', True) for item in data.get('items', [])
                                          if item['kind'] == 'system' and item['system'] == system['id']])
            if system['type'] in ('list', 'games'):
                self.open('list', system)
            else:
                self.start(system['path'], system['name'], [system['path']])
            return
        path = card.get('path')
        if not path:
            return
        name = card.get('try_name') or card['name']
        if system['type'] == 'games':
            game = next((g for g in core_games(system, set())[0] if g['path'] == path), None)
            if not game:
                self.status = 'Game not found'
                return
            self.start(path, name, [path], lambda: launch_game(system, game))
        else:
            self.start(path, name, [path])
        if self.result:
            remember_played(system, name, path)
            nxt = self.strip_index + 1 if strip['kind'] == 'new' else 0
            save_setting('strip_resume', {'kind': strip['kind'], 'index': nxt})

    def square_color(self, name):
        import zlib
        return self.SQUARES[zlib.crc32(name.encode('utf-8', 'surrogateescape')) % len(self.SQUARES)]

    def draw_strip(self):
        strip = self.page['strip']
        top = self.H - self.STRIP_H
        self.rect(0, top, self.W, self.STRIP_H, BLACK)
        self.rect(0, top, self.W, 1, (60, 60, 60))
        x = 20 + self.small.draw(20, top + 29, strip['title'], WHITE, BLACK)
        if strip['note']:
            self.small.draw(x + 14, top + 29, strip['note'], GRAY, BLACK)
        close = '\ue002'
        cx = self.W - 20 - self.small.width(close)
        if self.in_strip and self.strip_close:
            self.rect(cx - 5, top + 14, self.small.width(close) + 10, 20, WHITE)
            self.small.draw(cx, top + 29, close, BLACK, WHITE)
        else:
            self.small.draw(cx, top + 29, close, WHITE, BLACK)
        count, width = self.strip_layout()
        cy = top + 76
        first = self.strip_scroll
        previous = None
        for slot, card in enumerate(strip['cards'][first:first + count]):
            number = first + slot
            x = 20 + slot * (width + self.CARD_GAP)
            if card['group'] and card['group'] != previous:
                self.small.draw(x, top + 64, self.small.fit(card['group'], width), GRAY, BLACK)
            previous = card['group']
            active = self.in_strip and not self.strip_close and number == self.strip_index
            dim = card['played'] and not active
            fill = WHITE if active else TILE
            self.rect(x, cy, width, self.CARD_H, fill)
            color = self.square_color(card['name'])
            self.rect(x + 12, cy + 12, 40, 40, tuple(c // 2 for c in color) if dim else color)
            title = BLACK if active else HALF if dim else WHITE
            sub = BLACK if active else DIM if dim else GRAY
            for line_no, line in enumerate(self.small.wrap(card['title'], width - 24, 2)):
                self.small.draw(x + 12, cy + 72 + line_no * 14, line, title, fill)
            self.small.draw(x + 12, cy + self.CARD_H - 12, self.small.fit(card['sub'], width - 24), sub, fill)

    def render_strip(self):
        self.draw_strip()
        self.present(self.H - self.STRIP_H, self.H)

    def draw_toolbar(self, left, right, stops, focus):
        """A fejlécben jobbra a fülek: a kiválasztott fehér, a többi félig átlátszó,
        háttér nélkül. stops: a fejléc-állomások; focus: a kijelölt állomás sorszáma."""
        toolbar = self.page.get('toolbar')
        if not toolbar:
            return
        focused = stops[focus] if 0 <= focus < len(stops) else None
        current = arrangement()
        tabs = [(label, value) for label, (kind, value) in toolbar if kind == 'arrange']
        font = self.smaller
        top = font.band_top(self.HEAD_BASE)
        x = self.W - self.HEAD_X - (sum(font.width(label) for label, _ in tabs) + 10 * (len(tabs) - 1))
        for number, (label, value) in enumerate(tabs):
            w = font.width(label)
            if focused == ('tabs',) and number == self.tab_focus:
                font.box(x, top, label, WHITE)  # oldalt 4, fölött és alatt 3 betűpixel
                font.draw_top(x, top, label, BLACK, WHITE)
            else:
                font.draw_top(x, top, label, WHITE if value == current else HALF, BLACK)
            x += w + 10

    def draw_bottom_buttons(self):
        """Alul, balra a szöveges gombok (Hide all, Show all); kijelölve fehér háttérrel."""
        buttons = self.bottom_buttons()
        if not buttons:
            return
        base = self.H - 10
        self.rect(0, self.H - 24, self.W, 24, BLACK)
        font = self.smaller
        top = font.band_top(base)
        x = self.HEAD_X
        for number, (_, label, _) in enumerate(buttons):
            w = font.width(label)
            if self.in_toolbar and number == self.toolbar_index:
                font.box(x, top, label, WHITE)  # oldalt 4, fölött és alatt 3 betűpixel
                font.draw_top(x, top, label, BLACK, WHITE)
            else:
                font.draw_top(x, top, label, WHITE, BLACK)
            x += w + 12

    def tile_origin(self, index):
        row, col = divmod(index - self.scroll * self.COLUMNS, self.COLUMNS)
        if not 0 <= row < self.rows():
            return None
        return self.GRID_X + col * self.PITCH_X, self.grid_top() + row * self.PITCH_Y

    def draw_tile(self, index, active):
        origin = self.tile_origin(index)
        if not origin:
            return None
        x, y = origin
        item = self.page['items'][index]
        fill = WHITE if active else TILE
        self.rect(x, y, self.TILE_W, self.TILE_H, fill)
        if item.get('center'):
            w = self.small.width(item['name'])
            self.small.draw(x + (self.TILE_W - w) // 2, y + (self.TILE_H + self.small.ascent) // 2,
                            item['name'], BLACK if active else WHITE, fill)
            return y
        off = tile_off(item)
        title = BLACK if active else HALF if off else WHITE
        icon = system_icon(item['do'][1]) if item['do'][0] == 'system' else None
        scale = 1  # a rendszerikonok 1x méretben, a terv szerint
        visible = (icon[0] * scale + 1) // 2 if icon else 0  # a fele lóg ki a csempéből
        # A szöveg ne érjen az ikonba: előtte 8 képpont hely marad.
        pad = self.TILE_PAD
        room = (self.TILE_W - pad - visible - 8) if icon else self.TILE_W - 2 * pad
        # Hosszú név két sorban; a 40 magas csempén ilyenkor minden feljebb kerül
        # (felül 4, a sorok és az alcím között 4-4 pont).
        lines = self.large.wrap(item['name'], room, 2)
        first, sub_base = self.TITLE_BASE, self.SUB_BASE
        if len(lines) > 1 and self.TILE_H < 50:
            first, sub_base = 11, self.TILE_H - 7
        for number, line in enumerate(lines):
            self.large.draw(x + pad, y + first + number * self.TITLE_LINE, line, title, fill)
        if icon:
            # Rendszerikon háromszoros méretben: a közepe a csempe jobb szélén van
            # (a jobb fele levágva), függőlegesen középen; ha magasabb a csempénél,
            # felül 9 képpont marad. Kijelölve fekete, egyébként fehér 30%-on.
            w, h, runs = icon
            left = x + self.TILE_W - visible
            top = y + (self.TILE_H - h * scale + 1) // 2
            right, bottom = x + self.TILE_W, y + self.TILE_H
            color = BLACK if active else ICON_OFF if off else ICON_GRAY
            for rx, ry, length in runs:
                px0, py0 = left + rx * scale, top + ry * scale
                if px0 >= right or py0 >= bottom:
                    continue
                self.rect(px0, py0, min(length * scale, right - px0), min(scale, bottom - py0), color)
        base = y + sub_base
        sub_x = x + pad
        if item.get('sub'):
            sub = self.smaller.fit(item['sub'], room)
            sub_x += self.smaller.draw(sub_x, base, sub, BLACK if active else DIM if off else GRAY, fill) + 8
        if item.get('badge'):
            self.smaller.draw(sub_x, base, self.smaller.fit(item['badge'], x + pad + room - sub_x),
                            BLACK if active else WHITE, fill)
        return y

    def draw_header(self, title, counter=None, icons=None):
        """icons: a fejléc elemei (alapból header_icons()); a balra nyíl és a
        keresési címke a bal oldalon, a többi ikon jobbra."""
        items = self.header_icons() if icons is None else icons
        self.rect(0, 0, self.W, self.HEAD_H, BLACK)
        base, mark_top, mark_h = self.HEAD_BASE, self.MARK_TOP, self.MARK_H
        focus = self.header_index if self.in_header else -1
        x = left = self.HEAD_X
        if items and items[0][1] == 'back_home':
            active = focus == 0
            focus -= 1
            w = self.small.width(items[0][0])
            if active:
                self.icon_box(x, base, items[0][0])
            self.small.draw(x, base, items[0][0], BLACK if active else WHITE, WHITE if active else BLACK)
            x += w + 9  # a kijelölés négyzete után 4 pont a címig
            items = items[1:]
        used = x - left + self.large.draw(x, base, self.large.fit(title, 150), WHITE, BLACK)
        toolbar = [entry for entry in items if isinstance(entry[1], tuple)]
        if toolbar:  # fülek és szöveges gombok a címmel egy sorban
            items = items[len(toolbar):]
            icons_left = min((self.W - right for _, _, right in items), default=self.W - left + 24)
            self.draw_toolbar(left + used + 12, icons_left - 10, [entry[1] for entry in toolbar], focus)
            focus -= len(toolbar)
        chip = items and items[0][1] == 'clear' and self.page.get('query')
        if chip:  # az aktív keresés címkéje egy ×-szel; kiválasztva törli a keresést
            items = items[1:]
            active = focus == 0
            focus -= 1
            fill, color = (WHITE, BLACK) if active else (TILE, WHITE)
            x = left + used + 6
            close = self.small.width('\ue002')
            text = self.small.fit(chip, max(20, self.W - 40 - close - x))
            w = self.small.width(text)
            self.rect(x, mark_top, w + close + 13, mark_h, fill)
            self.small.draw(x + 4, base, text, color, fill)
            self.small.draw(x + 4 + w + 5, base, '\ue002', color, fill)
        if counter:
            font = self.smaller
            font.draw_top(self.W // 2 - font.width(counter) // 2, font.band_top(base), counter, WHITE, BLACK)
        for number, (glyph, _, right) in enumerate(items):
            x = self.W - right
            active = number == focus
            fill = WHITE if active else BLACK
            w = self.small.width(glyph)
            if active:
                self.icon_box(x, base, glyph)
            self.small.draw(x, base, glyph, BLACK if active else WHITE, fill)

    ICON_BOX = 13  # minden fejléc-ikon kijelölése ugyanekkora négyzet

    def icon_box(self, x, base, glyph):
        """A kijelölt fejléc-ikon fehér négyzete: mindig 13x13, az ikon a közepén
        (páratlan méretű ikon pontosan, páros méretű fél ponttal balra/felfelé)."""
        _, lsb, _, w, _, _ = self.small.glyphs[glyph]
        size = self.ICON_BOX
        # Függőlegesen minden négyzet ugyanott (a 7 pontos ikonsáv körül 3-3 pont).
        left = (size - w + 1) // 2 if glyph == '\ue003' else (size - w) // 2  # a nagyító 1 ponttal jobbra
        self.rect(x + lsb - left, base - 10, size, size, WHITE)

    def draw_status(self):
        if True:  # a 320x240-es terven nincs lábléc: az üzenet a fejléc közepén
            if self.status:  # üzenet: a csempék darabszámával egyező méretben
                font = self.smaller
                text = font.fit(self.status, self.W // 2)
                font.draw_top(self.W // 2 - font.width(text) // 2, font.band_top(self.HEAD_BASE), text, WHITE, BLACK)
            return
        bottom = self.H
        if self.page_name == 'home' and self.page.get('strip'):
            self.draw_strip()
            bottom = self.H - self.STRIP_H  # a lábléc a sáv fölé kerül, mintha felnyomná
        self.rect(0, bottom - 40, self.W, 40, BLACK)
        if self.page_name == 'home':
            self.draw_home_footer(base=bottom - 16)
        if self.status:
            text = self.small.fit(self.status, self.W - 40)
            self.small.draw(self.W // 2 - self.small.width(text) // 2, bottom - 16, text, WHITE, BLACK)

    def home_summary(self):
        systems = [item['do'][1] for item in self.page['items'] if item['do'][0] == 'system']
        games = sum(GAME_COUNTS.get(system['id'], (0,))[0] or 0 for system in systems)
        return '%d game%s in %d system%s' % (games, '' if games == 1 else 's',
                                              len(systems), '' if len(systems) == 1 else 's')

    def draw_home_footer(self, bar_left=None, bar_right=None, base=None):
        """A főmenü alja: balra a játékok és rendszerek száma, jobbra az idő.
        Ha alul ABC-sáv is van, csak az kerül ki, ami mellette elfér."""
        if base is None:
            base = self.H - 16 if bar_left is None else self.H - 20
        clock = time.strftime('%H:%M')
        self.shown_minute = clock
        clock_x = self.W - 20 - self.small.width(clock)
        if bar_right is None or clock_x > bar_right + 16:
            self.small.draw(clock_x, base, clock, GRAY, BLACK)
        if self.status and bar_left is None:
            return  # az üzenet középen: a bal oldali összegzés most nem kell
        summary = self.home_summary()
        if bar_left is None or 20 + self.small.width(summary) < bar_left - 16:
            self.small.draw(20, base, summary, GRAY, BLACK)

    def draw_cover(self, with_image):
        x, y, w, h = self.COVER
        self.rect(x, y, w, h, BLACK)
        items = self.page['items']
        if not items:
            return
        image = None
        if with_image and self.s.bpp == 32:
            item = items[self.selected]
            image = Images.load(boxart_path(self.page['system'], item['name']), w * self.scale, h * self.scale)
        if image:
            iw, ih, data = image
            px = self.ox + (x + w // 2) * self.sx - iw * (self.sx // self.scale) // 2
            py = self.oy + (y + h // 2) * self.scale - ih // 2
            self.blit_image(px, py, image)
            return
        # Nincs szürke háttér: lapozás közben fekete marad a hely (nem villan fel),
        # és ha nincs borító, csak egy halk felirat jelenik meg.
        if with_image:
            label = 'No box art'
            font = self.smaller  # ugyanakkora, mint a gyártó neve
            font.draw_top(x + (w - font.width(label)) // 2, font.band_top(y + h // 2 + 4), label, GRAY, BLACK)

    def draw_detail(self, with_image):
        """A játéknézet a 320x240-es terv szerint: balra a borító (110x165), mellette
        függőlegesen a borító közepére igazítva az év, a cím, a gyártó és a Play."""
        page, items = self.page, self.page['items']
        self.draw_header(page['title'], self.status or None)
        self.rect(0, self.HEAD_H, self.W, self.H - self.HEAD_H, BLACK)
        if items:
            self.draw_bar()
        if not items:
            for number, line in enumerate(self.smaller.wrap(page['empty'], self.W - 2 * self.GRID_X, 6)):
                self.smaller.draw(self.GRID_X, 45 + number * 11, line, GRAY, BLACK)
            return
        self.draw_cover(with_image)
        item = items[self.selected]
        title, year, publisher = game_info(item)
        if not publisher and item.get('sub'):
            publisher = item['sub']
        core = game_core(item)
        lines = self.large.wrap(title, self.TEXT_W, 3)
        # Év, cím (soronként 11), gyártó, Play: a blokk a borító közepére igazítva.
        # Az év, a cím és a gyártó között egyformán 5 pont a köz.
        height = 19 + 11 * (len(lines) - 1) + 12 + 8 + 19
        x, (_, cy, _, ch) = self.TEXT_X, self.COVER
        top = (2 * cy + ch - height + 1) // 2
        base = top + 19
        sm, ps = self.smaller, self.scale
        year_top = self.oy + (base - 7 - 5) * ps - 7 * sm.scale  # 5 tervpont a cím fölött
        used = sm.draw_top(x, year_top, year, GRAY_DETAIL, BLACK) if year else 0
        if item.get('new'):
            sm.draw_top(x + (used + 5 if used else 0), year_top, 'New', WHITE, BLACK)
        for number, line in enumerate(lines):
            self.large.draw(x, base + number * 11, line, WHITE, BLACK)
        base += 11 * (len(lines) - 1) + 12
        if publisher or core:
            # A gyártó mellett zárójelben a core is: 'Taito, (jtcps1)'.
            text = ', '.join(t for t in (publisher, '(%s)' % core if core else '') if t)
            sm.draw_top(x, self.oy + (base - 12 + 5) * ps, sm.fit(text, self.TEXT_W), GRAY_DETAIL, BLACK)
        top = base + 8
        label, arrow = 'Play', '\ue006'
        w = 7 + self.large.width(label) + 4 + self.large.width(arrow) + 7
        # 19 magas gomb: a kisbetűk (x-magasság, 5 pont) fölött 8, alatt 6 pont.
        self.rect(x, top, w, 19, WHITE)
        used = self.large.draw(x + 7, top + 13, label, BLACK, WHITE)  # a felirat 1 ponttal lejjebb
        self.large.draw(x + 7 + used + 4, top + 13, arrow, BLACK, WHITE)  # a nyíl (7) fölött és alatt 6-6 pont

    def view_state(self):
        return (id(self.page), self.scroll, self.in_header, self.header_index, self.status, self.in_bar,
                self.in_strip, self.strip_close, self.strip_scroll,
                self.in_toolbar, self.toolbar_index,
                self.learner is not None,
                self.keyboard is not None, self.page.get('query'), len(self.page['items']))

    def render_selection(self, old, new):
        """Mozgáskor csak az érintett rész rajzolódik újra: ez a gyors út."""
        if self.is_detail():
            self.draw_detail(with_image=False)  # a borító megálláskor töltődik be
            self.image_pending = True
            self.present(0, self.H)
            return
        ys = [y for y in (self.draw_tile(i, self.tile_active(i))
                          for i in (old, new) if 0 <= i < len(self.page['items'])) if y is not None]
        if ys:
            self.present(min(ys), max(ys) + self.TILE_H)
        if self.grid_bar() and self.page['items']:  # a sávon a mostani betű kiemelése
            self.draw_bar()
            self.present(self.H - 40, self.H)

    def idle(self):
        """Ha megállt a lapozás: a borító betöltése."""
        if self.image_pending and self.is_detail():
            self.image_pending = False
            self.draw_detail(with_image=True)  # a borító és a logó
            self.present(0, self.H)

    def render(self):
        s, page = self.s, self.page
        s.rect(0, 0, s.width, s.height, BLACK)
        self.image_pending = False
        if self.learner:
            self.draw_learner()
            s.present()
            return
        if self.keyboard:
            self.render_keyboard()
        elif self.is_detail():
            self.draw_detail(with_image=True)
        else:
            # Ha alul ABC-sáv van, az üzenet a fejléc közepére kerül.
            self.draw_header(page['title'], self.status if self.grid_bar() else None)
            items = page['items']
            if not items and page['empty']:
                for number, line in enumerate(self.smaller.wrap(page['empty'], self.W - 2 * self.GRID_X, 6)):
                    self.smaller.draw(self.GRID_X, 45 + number * 11, line, GRAY, BLACK)
            first = self.scroll * self.COLUMNS
            rows, top = self.rows(), self.grid_top()
            for index in range(first, min(len(items), first + rows * self.COLUMNS)):
                self.draw_tile(index, self.tile_active(index))
            total_rows = (len(items) + self.COLUMNS - 1) // self.COLUMNS
            if total_rows > rows:  # görgetősáv jobbra
                track = rows * self.PITCH_Y - (self.PITCH_Y - self.TILE_H)
                thumb = max(10, track * rows // total_rows)
                ty = top + (track - thumb) * self.scroll // max(1, total_rows - rows)
                self.rect(self.W - 6, top, 2, track, TILE)
                self.rect(self.W - 6, ty, 2, thumb, GRAY)
            self.draw_bottom_buttons()
            if self.grid_bar() and items:
                self.draw_bar()
                if self.page_name == 'home':
                    half = len(self.ALPHABET) * 22 // 2
                    self.draw_home_footer(self.W // 2 - half, self.W // 2 + half)
        if not ((self.is_detail() or self.grid_bar()) and not self.keyboard):
            self.draw_status()
        if getattr(self, 'transition', False) and not self.keyboard:
            self.transition = False
            s.mask_in()
        else:
            self.transition = False
            s.present()


T0 = time.time()


# ---- Globális képeffekt (MiSTer.ini preset_default) ---------------------------
# A MiSTer.ini [MiSTer] része minden magra érvényes: egyetlen preset_default sor
# állítja a skálázó szűrőt, scanline-t, maszkot és gammát (Presets/*.ini). A mag
# minden indításkor újraolvassa, így a következő játékindítástól érvényes.
MISTER_INI = os.path.join(ROOT, 'MiSTer.ini')
PRESETS = os.path.join(ROOT, 'Presets')


def list_presets():
    """(relatív útvonal .ini nélkül, megjelenő név, mappa) a Presets mappából."""
    found = []
    for base, dirs, files in os.walk(PRESETS):
        dirs.sort()
        for name in sorted(files):
            if name.lower().endswith('.ini'):
                rel = os.path.relpath(os.path.join(base, name), PRESETS)[:-4].replace(os.sep, '/')
                folder = os.path.dirname(rel)
                found.append((rel, os.path.basename(rel).replace('_', ' '), folder.replace('_', ' ')))
    return found


def read_ini_value(key):
    try:
        with open(MISTER_INI, encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
    except OSError:
        return None
    section = None
    for line in lines:
        text = line.strip()
        if text.startswith('['):
            section = text.lower()
        elif section == '[mister]' and '=' in text and not text.startswith(';'):
            name, value = text.split('=', 1)
            if name.strip().lower() == key:
                return value.split(';')[0].strip()
    return None


def write_ini_value(key, value):
    """Egy kulcs beállítása (value=None: törlés) a [MiSTer] részben; a fájl többi
    sora érintetlen. Az eredeti értéket az első módosításkor feljegyezzük, hogy az
    eltávolítás visszaállíthassa."""
    try:
        with open(MISTER_INI, encoding='utf-8', errors='replace', newline='') as f:
            text = f.read()
    except OSError:
        text = ''
    settings = load_settings()
    originals = settings.get('ini_originals', {})
    if key not in originals:
        originals[key] = read_ini_value(key)
        save_setting('ini_originals', originals)
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip().lower() == '[mister]'), None)
    if start is None:
        lines = ['[MiSTer]'] + lines
        start = 0
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith('[')), len(lines))
    hit = None
    for i in range(start + 1, end):
        name = lines[i].strip().split('=', 1)[0].strip().lower()
        if '=' in lines[i] and name == key:
            hit = i
    if value is None:
        if hit is not None:
            del lines[hit]
    elif hit is not None:
        lines[hit] = '%s=%s' % (key, value)
    else:
        lines.insert(end, '%s=%s' % (key, value))
    with open(MISTER_INI + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(newline.join(lines) + newline)
    os.replace(MISTER_INI + '.tmp', MISTER_INI)
    log('MiSTer.ini: %s=%s' % (key, value))
    export_user_ini()


# A MiSTer a felbontás-infót (video_info) videómód-váltáskor mutatja. A dosi-dosi
# megnyitásakor ez zavaró, játékban hasznos: ezért csak a menümag saját [Menu]
# részébe írunk video_info=0-t, a [MiSTer] rész (a játékok) érintetlen marad.
def menu_section_value(key, value, record=True):
    """Egy kulcs beállítása (value=None: törlés) a MiSTer.ini [Menu] részében.
    Az eredeti értéket (None: nem volt) az első módosításkor feljegyezzük."""
    try:
        with open(MISTER_INI, encoding='utf-8', errors='replace', newline='') as f:
            text = f.read()
    except OSError:
        return
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip().lower() == '[menu]'), None)
    hit, current = None, None
    if start is not None:
        end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith('[')), len(lines))
        for i in range(start + 1, end):
            text_i = lines[i].strip()
            if '=' in text_i and not text_i.startswith(';') and text_i.split('=', 1)[0].strip().lower() == key:
                hit, current = i, text_i.split('=', 1)[1].split(';')[0].strip()
    if current == value:
        return
    if record:
        originals = load_settings().get('ini_originals_menu', {})
        if key not in originals:
            originals[key] = current
            save_setting('ini_originals_menu', originals)
    if value is None:
        if hit is not None:
            del lines[hit]
            # A csak általunk létrehozott, üres [Menu] rész is menjen.
            if start is not None and (start + 1 >= len(lines) or lines[start + 1].strip().startswith('[')):
                del lines[start]
                while start > 0 and start <= len(lines) and not lines[start - 1].strip():
                    del lines[start - 1]
                    start -= 1
    elif hit is not None:
        lines[hit] = '%s=%s' % (key, value)
    elif start is not None:
        lines.insert(start + 1, '%s=%s' % (key, value))
    else:
        while lines and not lines[-1].strip():
            lines.pop()
        lines += ['', '[Menu]', '%s=%s' % (key, value)]
    with open(MISTER_INI + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(newline.join(lines) + newline)
    os.replace(MISTER_INI + '.tmp', MISTER_INI)
    log('MiSTer.ini [Menu]: %s=%s' % (key, value))


def hide_menu_video_info():
    try:
        menu_section_value('video_info', '0')
    except OSError as error:
        log('MiSTer.ini [Menu]: %r' % (error,))


def effect_name():
    value = read_ini_value('preset_default')
    if not value:
        return 'Off'
    return os.path.basename(value[:-4] if value.lower().endswith('.ini') else value).replace('_', ' ')


# ---- Video és rendszerbeállítások ------------------------------------------------
# A MiSTer.ini-s kulcsok a [MiSTer] részbe kerülnek (write_ini_value), az eredeti
# értéket az eltávolítás visszaállítja. A választható értékek a MiSTer.ini
# mintafájl dokumentációja szerint.
VIDEO_MODES = [('Auto  best for the TV', ''), ('1280x720 60Hz', '0'), ('1024x768 60Hz', '1'), ('720x480 60Hz', '2'), ('720x576 50Hz', '3'),
               ('1280x1024 60Hz', '4'), ('800x600 60Hz', '5'), ('640x480 60Hz', '6'), ('1280x720 50Hz', '7'),
               ('1920x1080 60Hz', '8'), ('1920x1080 50Hz', '9'), ('1366x768 60Hz', '10'),
               ('1024x600 60Hz', '11'), ('1920x1440 60Hz', '12'), ('2048x1536 60Hz', '13'),
               ('2560x1440 60Hz', '14')]
CHOICES = {
    'video_mode': ('Resolution', VIDEO_MODES),
    'vscale_mode': ('Scaling', [('Fit the screen', '0'), ('Integer', '1'), ('Half steps', '2'),
                                ('Quarter steps', '3')]),
    'vsync_adjust': ('Low latency', [('Off', '0'), ('Match the original', '1'), ('Low latency', '2')]),
    'hdmi_limited': ('HDMI color range', [('Full 0-255', '0'), ('Limited 16-235', '1'), ('16-255', '2')]),
    'dvi_mode': ('DVI mode', [('Auto  from the TV', ''), ('Off  HDMI with sound', '0'), ('On  no sound over HDMI', '1')]),
    'bootcore': ('Start with the last core', [('Off', ''), ('Last core', 'lastcore')]),
    'recents': ('Recent files', [('Off', '0'), ('On  more SD card writes', '1')]),
}
VIDEO_KEYS = ('video_mode', 'vscale_mode', 'vsync_adjust', 'hdmi_limited', 'dvi_mode')
KEEP_SECONDS = 15
SAMBA_ON = os.path.join(ROOT, 'linux', 'samba.sh')
SAMBA_OFF = os.path.join(ROOT, 'linux', '_samba.sh')
TIMEZONE = os.path.join(ROOT, 'linux', 'timezone')
ZONEINFO = '/usr/share/zoneinfo'
TZ_REGIONS = ('Africa', 'America', 'Antarctica', 'Asia', 'Atlantic', 'Australia', 'Europe', 'Indian', 'Pacific')


def choice_label(key):
    """Az aktuális érték neve, vagy 'Default', ha a kulcs nincs beállítva."""
    value = read_ini_value(key)
    if (value is None or value == '') and key in INI_DEFAULTS:
        value = INI_DEFAULTS[key]  # a Main alapértéke, ha a sor nincs megadva
    if value is None or value == '':
        unset = [label for label, option in CHOICES[key][1] if option == '']
        return unset[0] if unset else 'Default'
    return next((label for label, option in CHOICES[key][1] if option == value), value)


def samba_on():
    return os.path.exists(SAMBA_ON)


def set_samba(on):
    """A MiSTer Samba-indítója: linux/_samba.sh (ki) vagy samba.sh (be)."""
    settings = load_settings()
    if 'samba_original' not in settings:
        save_setting('samba_original', samba_on())
    source, target = (SAMBA_OFF, SAMBA_ON) if on else (SAMBA_ON, SAMBA_OFF)
    if os.path.exists(source) and not os.path.exists(target):
        os.replace(source, target)
    log('Samba %s.' % ('on' if on else 'off'))
    export_user_ini()


def tz_zones(region):
    """Egy régió városai a zoneinfo-ból (alkönyvtárakkal, pl. America/Argentina/...)."""
    zones = []
    base = os.path.join(ZONEINFO, region)
    for folder, dirs, files in os.walk(base):
        dirs.sort()
        for name in sorted(files):
            zones.append(os.path.relpath(os.path.join(folder, name), ZONEINFO).replace(os.sep, '/'))
    return zones


def set_timezone(zone):
    """A MiSTer a linux/timezone fájlt használja (a zoneinfo fájl másolata)."""
    import shutil
    backup = os.path.join(STATE_DIR, 'timezone.original')
    settings = load_settings()
    if 'timezone_original' not in settings:
        existed = os.path.exists(TIMEZONE)
        if existed:
            os.makedirs(STATE_DIR, exist_ok=True)
            shutil.copyfile(TIMEZONE, backup)
        save_setting('timezone_original', existed)
    shutil.copyfile(os.path.join(ZONEINFO, zone), TIMEZONE + '.tmp')
    os.replace(TIMEZONE + '.tmp', TIMEZONE)
    save_setting('timezone_name', zone)
    log('Time zone: %s' % zone)


def restore_system_settings():
    """Eltávolításkor: a Samba és az időzóna eredeti állapota."""
    import shutil
    settings = load_settings()
    if 'samba_original' in settings:
        set_samba(settings['samba_original'])
    if 'timezone_original' in settings:
        backup = os.path.join(STATE_DIR, 'timezone.original')
        if settings['timezone_original'] and os.path.exists(backup):
            shutil.copyfile(backup, TIMEZONE)
        elif not settings['timezone_original']:
            try:
                os.remove(TIMEZONE)
            except OSError:
                pass


def run_update():
    """Update All a szöveges konzolon (látszik a kimenete), utána vissza a menübe.
    Az újdonságok megjelölése a dosi-dosi-tools.sh update-tel történik."""
    import subprocess
    script = os.path.join(ROOT, 'Scripts', 'dosi-dosi-tools.sh')
    try:
        tty = os.open('/dev/tty0', os.O_RDWR | os.O_NOCTTY)
    except OSError:
        tty = None
    try:
        if tty is not None:
            os.write(tty, b'\033[2J\033[H\033[?25hUpdate All\n\n')
        log('Update All started.')
        subprocess.run(['bash', script, 'update'], cwd=os.path.dirname(script),
                       stdin=tty, stdout=tty, stderr=tty)
        log('Update All finished.')
        if tty is not None:
            os.write(tty, b'\n\nDone. Back to the menu...\n')
        time.sleep(3)
    finally:
        if tty is not None:
            os.close(tty)


# ---- Kontroller beállítások -----------------------------------------------------
# Egyszerű kulcsok a CHOICES-ban; a játékos-hozzárendelés (player_N_controller) és
# a holtjáték (deadzone) kontrollerenként, több sorban is szerepelhet a MiSTer.ini-ben.
CHOICES.update({
    'gamepad_defaults': ('Button layout', [('By name  A is A', '0'), ('By position  A is right', '1')]),
    'controller_info': ('Button map popup', [('Off', '0'), ('3 s', '3'), ('6 s', '6'), ('10 s', '10')]),
    'bt_auto_disconnect': ('Bluetooth sleep', [('Never', '0'), ('After 5 min', '5'), ('After 10 min', '10'),
                                               ('After 15 min', '15'), ('After 30 min', '30'),
                                               ('After 60 min', '60')]),
    'dpad_threshold': ('Stick as d-pad', [('Light push 25%', '25'), ('Half way 50%', '50'),
                                          ('Far push 75%', '75')]),
    'disable_autofire': ('Autofire', [('On', '0'), ('Off', '1')]),
    'controller_unique_mapping': ('Mapping per controller', [('Off  same model shares buttons', '0'),
                                                             ('On  map every controller', '1')]),
})
CONTROLLER_KEYS = ('gamepad_defaults', 'controller_info', 'dpad_threshold', 'disable_autofire',
                   'bt_auto_disconnect', 'controller_unique_mapping')
PLAYERS = 4
INI_DEFAULTS = {'vscale_mode': '0', 'vsync_adjust': '0', 'hdmi_limited': '0', 'recents': '0',
                'gamepad_defaults': '0', 'controller_info': '6', 'dpad_threshold': '50', 'disable_autofire': '0',
                'bt_auto_disconnect': '0', 'controller_unique_mapping': '0'}
DEADZONES = [('Default', None), ('Small 5', '5'), ('Medium 10', '10'), ('Large 15', '15'), ('Huge 25', '25')]
PROC_INPUT = os.environ.get('MISTER_MENU_PROC_INPUT', '/proc/bus/input/devices')


def connected_controllers():
    """A csatlakoztatott játékvezérlők (js kezelővel) a Main azonosítója szerint.
    uid: a Main által is egyezésre használt rész (vezetékesnél a port, inputX nélkül,
    Bluetooth-nál a kontroller MAC-címe), ami újraindítás után is ugyanaz."""
    found = []
    try:
        with open(PROC_INPUT, encoding='utf-8', errors='replace') as f:
            blocks = f.read().split('\n\n')
    except OSError:
        return found
    for block in blocks:
        info = {}
        for line in block.splitlines():
            if len(line) > 3 and line[1] == ':' and '=' in line:
                field, value = line[3:].split('=', 1)
                info.setdefault(field.split()[0] if field.split() else field, value.strip())
        handlers = info.get('Handlers', '').split()
        sysfs = info.get('Sysfs', '')
        if not any(h.startswith('js') for h in handlers) or '/virtual/' in sysfs:
            continue
        name = info.get('Name', '').strip('"') or 'Controller'
        phys, uniq = info.get('Phys', ''), info.get('Uniq', '')
        if uniq and 'bluetooth' in sysfs.lower():
            uid = uniq
        elif phys:
            uid = phys.rsplit('/', 1)[0] + '/' if '/' in phys else phys
        else:
            uid = uniq
        if uid and all(c['uid'] != uid for c in found):
            found.append({'name': name, 'uid': uid, 'wireless': bool(uniq and 'bluetooth' in sysfs.lower())})
    return found


def read_ini_values(key):
    """Egy többször is megadható kulcs összes értéke a [MiSTer] részből."""
    values = []
    try:
        with open(MISTER_INI, encoding='utf-8', errors='replace') as f:
            lines = f.read().splitlines()
    except OSError:
        return values
    section = None
    for line in lines:
        text = line.strip()
        if text.startswith('['):
            section = text.lower()
        elif section == '[mister]' and '=' in text and not text.startswith(';'):
            name, value = text.split('=', 1)
            if name.strip().lower() == key:
                values.append(value.split(';')[0].strip())
    return values


def write_ini_values(key, values):
    """A kulcs összes sorát lecseréli a megadott értékekre (üres lista: törlés).
    Az eredeti sorokat az első módosításkor feljegyezzük az eltávolításhoz."""
    try:
        with open(MISTER_INI, encoding='utf-8', errors='replace', newline='') as f:
            text = f.read()
    except OSError:
        text = ''
    settings = load_settings()
    originals = settings.get('ini_originals_multi', {})
    if key not in originals:
        originals[key] = read_ini_values(key)
        save_setting('ini_originals_multi', originals)
    newline = '\r\n' if '\r\n' in text else '\n'
    lines = text.splitlines()
    start = next((i for i, line in enumerate(lines) if line.strip().lower() == '[mister]'), None)
    if start is None:
        lines = ['[MiSTer]'] + lines
        start = 0
    end = next((i for i in range(start + 1, len(lines)) if lines[i].strip().startswith('[')), len(lines))
    hits = [i for i in range(start + 1, end) if '=' in lines[i] and not lines[i].strip().startswith(';')
            and lines[i].strip().split('=', 1)[0].strip().lower() == key]
    at = hits[0] if hits else end
    for i in reversed(hits):
        del lines[i]
    lines[at:at] = ['%s=%s' % (key, value) for value in values]
    with open(MISTER_INI + '.tmp', 'w', encoding='utf-8', newline='') as f:
        f.write(newline.join(lines) + newline)
    os.replace(MISTER_INI + '.tmp', MISTER_INI)
    log('MiSTer.ini: %s=%s' % (key, values))
    export_user_ini()


def controller_player(uid):
    for n in range(1, PLAYERS + 1):
        if any(v.lower() == uid.lower() for v in read_ini_values('player_%d_controller' % n)):
            return n
    return 0


def set_controller_player(uid, player):
    """A kontrollert egy játékoshoz köti (0: automatikus); más játékostól elveszi."""
    for n in range(1, PLAYERS + 1):
        key = 'player_%d_controller' % n
        values = read_ini_values(key)
        kept = [v for v in values if v.lower() != uid.lower()]
        if n == player:
            kept = [uid]  # egy játékos = egy kontroller; a korábbit automatikusra teszi
        if kept != values:
            write_ini_values(key, kept[:8])


def deadzone_entry(value):
    parts = value.replace(',', ' ').split()
    return (parts[0], parts[-1]) if len(parts) >= 2 else (value, '')


def controller_deadzone(uid):
    for value in read_ini_values('deadzone'):
        who, size = deadzone_entry(value)
        if who.lower() == uid.lower():
            return size
    return None


def set_controller_deadzone(uid, size):
    values = [v for v in read_ini_values('deadzone') if deadzone_entry(v)[0].lower() != uid.lower()]
    if size:
        values.append('%s, %s' % (uid, size))
    write_ini_values('deadzone', values)


def restore_multi_ini():
    for key, values in load_settings().get('ini_originals_multi', {}).items():
        write_ini_values(key, values)


# ---- dosi-dosi.ini: a beállítások kézzel is szerkeszthető másolata -----------------
# A menü minden változtatás után kiírja (/media/fat/dosi-dosi.ini). Induláskor, ha
# a fájlt azóta valaki kézzel átírta (más a tartalma, mint amit a menü írt),
# a benne lévő értékeket érvényesíti, és utána újra kiírja rendezett formában.
USER_INI = os.path.join(STATE_DIR, 'dosi-dosi.ini')
KNOWN_SYSTEMS = []  # a menü rendszerlistája ([systems] szakasz)
INI_EXPORT = {'off': False}
INI_MISTER_SECTIONS = [
    ('video', ['video_mode', 'vscale_mode', 'vsync_adjust', 'hdmi_limited', 'dvi_mode',
               'shmask_mode_default', 'shmask_default']),
    ('controllers', list(CONTROLLER_KEYS)),
    ('system', ['bootcore', 'recents']),
]
INI_MULTI = ['player_%d_controller' % n for n in range(1, PLAYERS + 1)] + ['deadzone']
INI_NOTES = {
    'shmask_mode_default': '0 off, 1 1x, 2 2x, 3 1x rotated, 4 2x rotated',
    'shmask_default': 'file in the Shadow_Masks folder, for example Simple (Monochrome)/Sony Trinitron [Flipped].txt',
    'deadzone': 'controller, size; several separated with |',
}


def combo_text(combo):
    if not isinstance(combo, dict) or not combo.get('masks'):
        return ''
    return combo['id'] + ' ' + ' '.join('%s:0x%02X' % (k, int(v)) for k, v in sorted(
        combo['masks'].items(), key=lambda kv: int(kv[0])))


def parse_combo(text):
    parts = text.split()
    if len(parts) < 2:
        return None
    masks = {}
    for part in parts[1:]:
        byte, _, bits = part.partition(':')
        masks[str(int(byte))] = int(bits, 0)
    return {'id': parts[0], 'masks': masks}


def ini_note(key):
    if key in INI_NOTES:
        return INI_NOTES[key]
    if key in CHOICES:
        return ', '.join('%s %s' % (value or 'empty', ' '.join(label.split()))
                         for label, value in CHOICES[key][1])
    return ''


def ini_line(key, value, note=''):
    line = '%s = %s' % (key, value)
    return line + (' ' * max(1, 40 - len(line)) + '; ' + note if note else '')


def user_ini_text():
    settings = load_settings()
    hidden = set(settings.get('hidden', []))
    lines = ['; dosi-dosi settings. The menu rewrites this file whenever you change something.',
             '; You can edit it by hand: the changes apply the next time the menu starts.',
             '; Empty value: not set (the MiSTer default).', '',
             '[menu]',
             ini_line('arrange', 'games' if settings.get('arrange') == 'games' else 'abc', 'abc or games'),
             ini_line('show_every_system', int(bool(settings.get('show_every_system'))),
                      '1: also systems without games'),
             ini_line('arcade_clones', int(bool(settings.get('arcade_clones'))), '1: show arcade clones'),
             ini_line('exit_game_combo', combo_text(settings.get('exit_combo')),
                      'controller, then byte:bits held; empty: off'),
             ini_line('screenshot_combo', combo_text(settings.get('screenshot_combo')),
                      'same format; saved to dosi-dosi/screenshots'), '',
             '[systems]', '; 1 shown, 0 hidden. Only systems with games are listed',
             '; (all of them when show_every_system = 1).']
    every = bool(settings.get('show_every_system'))
    for system in sorted((s for s in KNOWN_SYSTEMS if every or has_games(s)), key=lambda s: s['name'].lower()):
        lines.append(ini_line(system['name'], 0 if system['id'] in hidden else 1))
    for section, keys in INI_MISTER_SECTIONS:
        lines += ['', '[%s]' % section, '; ' + ('bootcore and recents go to MiSTer.ini' if section == 'system'
                                              else 'written to MiSTer.ini, applies from the next core you start')]
        for key in keys:
            lines.append(ini_line(key, read_ini_value(key) or '', ini_note(key)))
        if section == 'controllers':
            for key in INI_MULTI:
                lines.append(ini_line(key, ' | '.join(read_ini_values(key)), ini_note(key)))
        if section == 'system':
            lines.append(ini_line('file_sharing', int(samba_on()), '1: Samba on (after a restart)'))
            lines.append(ini_line('time_zone', settings.get('timezone_name') or '',
                                  'for example Europe/Budapest (after a restart)'))
    return '\n'.join(lines) + '\n'


def export_user_ini():
    """A dosi-dosi.ini kiírása, ha a tartalma változott."""
    if INI_EXPORT['off']:
        return
    if not KNOWN_SYSTEMS:
        log('dosi-dosi.ini: no system list yet, not written.')
        return
    import hashlib
    try:
        text = user_ini_text()
        try:
            with open(USER_INI, encoding='utf-8') as f:
                if f.read() == text:
                    return
        except OSError:
            pass
        with open(USER_INI + '.tmp', 'w', encoding='utf-8') as f:
            f.write(text)
        os.replace(USER_INI + '.tmp', USER_INI)
        log('dosi-dosi.ini written.')
        INI_EXPORT['off'] = True  # a mentés maga ne írja újra a fájlt
        try:
            save_setting('user_ini_hash', hashlib.sha1(text.encode()).hexdigest())
        finally:
            INI_EXPORT['off'] = False
    except Exception as error:  # noqa: BLE001 - a menü emiatt ne álljon le
        log('dosi-dosi.ini write failed: %r' % (error,))


def read_user_ini():
    data, section = {}, None
    with open(USER_INI, encoding='utf-8', errors='replace') as f:
        for line in f:
            text = line.strip()
            if not text or text.startswith(';') or text.startswith('#'):
                continue
            if text.startswith('[') and text.endswith(']'):
                section = text[1:-1].strip().lower()
                continue
            if '=' in text and section:
                key, value = text.split('=', 1)
                value = value.split(' ;')[0].split('\t;')[0].strip()
                data.setdefault(section, {})[key.strip()] = value
    return data


def import_user_ini():
    """Ha a dosi-dosi.ini-t kézzel átírták, az értékei érvényesek lesznek.
    Visszatérés: True, ha valami változott."""
    import hashlib
    try:
        with open(USER_INI, encoding='utf-8', errors='replace') as f:
            text = f.read()
    except OSError:
        return False
    if hashlib.sha1(text.encode()).hexdigest() == load_settings().get('user_ini_hash'):
        return False  # nem nyúltak hozzá
    log('dosi-dosi.ini was edited, applying it.')
    data = read_user_ini()
    settings = load_settings()
    changed = False
    INI_EXPORT['off'] = True
    try:
        menu = data.get('menu', {})

        def flag(value, current):
            return current if value not in ('0', '1') else value == '1'

        if menu.get('arrange') in ('abc', 'games') and menu['arrange'] != settings.get('arrange', 'abc'):
            save_setting('arrange', menu['arrange'])
            changed = True
        every = flag(menu.get('show_every_system'), bool(settings.get('show_every_system')))
        if every != bool(settings.get('show_every_system')):
            save_setting('show_every_system', every)
            changed = True
        clones = flag(menu.get('arcade_clones'), bool(settings.get('arcade_clones')))
        if clones != bool(settings.get('arcade_clones')):
            save_setting('arcade_clones', clones)
            GAME_COUNTS.pop('arcade', None)  # a darabszám ettől függ
            changed = True
        if 'exit_game_combo' in menu and menu['exit_game_combo'] != combo_text(settings.get('exit_combo')):
            try:
                save_setting('exit_combo', parse_combo(menu['exit_game_combo']))
                changed = True
            except ValueError:
                log('dosi-dosi.ini: exit_game_combo not understood: %r' % menu['exit_game_combo'])
        if 'screenshot_combo' in menu and menu['screenshot_combo'] != combo_text(settings.get('screenshot_combo')):
            try:
                save_setting('screenshot_combo', parse_combo(menu['screenshot_combo']))
                changed = True
            except ValueError:
                log('dosi-dosi.ini: screenshot_combo not understood: %r' % menu['screenshot_combo'])
        if data.get('systems') and KNOWN_SYSTEMS:
            by_name = {s['name'].lower(): s['id'] for s in KNOWN_SYSTEMS}
            hidden = set(settings.get('hidden', []))
            for name, value in data['systems'].items():
                sid = by_name.get(name.lower())
                if sid and value in ('0', '1'):
                    (hidden.add if value == '0' else hidden.discard)(sid)
            if hidden != set(settings.get('hidden', [])):
                save_hidden(hidden)
                changed = True
        for section, keys in INI_MISTER_SECTIONS:
            values = data.get(section, {})
            for key in keys:
                if key in values and values[key] != (read_ini_value(key) or ''):
                    write_ini_value(key, values[key] or None)
                    changed = True
            if section == 'controllers':
                for key in INI_MULTI:
                    if key in values:
                        wanted = [v.strip() for v in values[key].split('|') if v.strip()]
                        if wanted != read_ini_values(key):
                            write_ini_values(key, wanted)
                            changed = True
            if section == 'system':
                if values.get('file_sharing') in ('0', '1') and (values['file_sharing'] == '1') != samba_on():
                    set_samba(values['file_sharing'] == '1')
                    changed = True
                zone = values.get('time_zone', '')
                if zone and zone != settings.get('timezone_name') and \
                        os.path.isfile(os.path.join(ZONEINFO, zone)):
                    set_timezone(zone)
                    changed = True
    except Exception as error:  # noqa: BLE001
        log('dosi-dosi.ini apply failed: %r' % (error,))
    finally:
        INI_EXPORT['off'] = False
    export_user_ini()  # rendezett formában vissza (és az új ujjlenyomat)
    return changed


def controllers_sub():
    count = len(connected_controllers())
    return 'No controller connected' if not count else '%d controller%s connected' % (count, 's' if count > 1 else '')


# ---- Shadow mask (árnyékmaszk) minden rendszerre ----------------------------------
# A Main a shmask_default (fájl a Shadow_Masks mappához képest) és a
# shmask_mode_default (0 nincs, 1 1x, 2 2x, 3 1x forgatva, 4 2x forgatva) kulcsot
# csak azoknál a core-oknál használja, amelyeknek nincs saját, OSD-ben mentett
# config/<core>_shmask.cfg fájlja. Ezeket a "Use for every system" félreteszi
# (mentésbe), az eltávolítás visszahozza.
SHMASKS = os.path.join(ROOT, 'Shadow_Masks')
CONFIG_DIR = os.path.join(ROOT, 'config')
MASK_BACKUP = os.path.join(STATE_DIR, 'shmask_backup')


FLIP_TAG = '[flipped]'


def mask_base(name):
    """Fájlnévből a típus neve: .txt és [Flipped] nélkül."""
    base = name[:-4] if name.lower().endswith('.txt') else name
    i = base.lower().find(FLIP_TAG)
    if i >= 0:
        base = base[:i] + base[i + len(FLIP_TAG):]
    return ' '.join(base.replace('_', ' ').split())


def mask_split(name):
    """'Sony Trinitron (1968)' -> ('Sony Trinitron', '1968'); a ~ (kb.) 'about' lesz."""
    import re
    match = re.search(r'\s*\((~?)(\d{4})\)\s*$', name)
    if not match:
        return name, ''
    return name[:match.start()], ('about ' if match.group(1) else '') + match.group(2)


def mask_folder(folder):
    """Egy Shadow_Masks almappa: (almappák, típusok). Egy típus a normál és a
    [Flipped] változat párja: [(név, {'normal': rel, 'flipped': rel})]."""
    path = os.path.join(SHMASKS, folder)
    try:
        names = sorted(os.listdir(path), key=str.lower)
    except OSError:
        return [], []
    dirs = [n for n in names if os.path.isdir(os.path.join(path, n))]
    types = {}
    for name in names:
        if name.lower().endswith('.txt') and os.path.isfile(os.path.join(path, name)):
            rel = (folder + '/' + name) if folder else name
            flipped = FLIP_TAG in name.lower()
            types[(mask_base(name), flipped)] = rel  # a normál és a flipped külön csempe
    return dirs, sorted(types.items(), key=lambda t: (t[0][0].lower(), t[0][1]))


def mask_mode():
    try:
        mode = int(read_ini_value('shmask_mode_default') or 0)
    except ValueError:
        mode = 0
    return mode if 0 <= mode <= 4 else 0


def current_mask():
    rel = read_ini_value('shmask_default')
    return rel if rel and mask_mode() else None


def mask_name():
    rel = current_mask()
    if not rel:
        return 'Off'
    name = mask_split(mask_base(os.path.basename(rel)))[0].replace('~', '')
    return name + (' Flipped' if FLIP_TAG in os.path.basename(rel).lower() else '')


def mask_size():
    return '2x' if mask_mode() in (2, 4) else '1x'


def mask_rotated():
    return mask_mode() in (3, 4)


def set_mask_mode(size2x, rotated):
    write_ini_value('shmask_mode_default', str(1 + (1 if size2x else 0) + (2 if rotated else 0)))


def own_mask_systems():
    """Azok a core-ok, amelyeknek saját (OSD-ben mentett) maszk-beállítása van."""
    try:
        return sorted(name[:-len('_shmask.cfg')] for name in os.listdir(CONFIG_DIR)
                      if name.endswith('_shmask.cfg'))
    except OSError:
        return []


def use_mask_everywhere():
    """A core-ok saját maszk-beállításait félreteszi, így a központi érvényes."""
    os.makedirs(MASK_BACKUP, exist_ok=True)
    moved = 0
    for core in own_mask_systems():
        name = core + '_shmask.cfg'
        target = os.path.join(MASK_BACKUP, name)
        if os.path.exists(target):  # a legelső (eredeti) mentést őrizzük meg
            os.remove(os.path.join(CONFIG_DIR, name))
        else:
            os.replace(os.path.join(CONFIG_DIR, name), target)
        moved += 1
    log('Shadow mask: %d own settings set aside' % moved)
    return moved


def restore_masks():
    try:
        names = os.listdir(MASK_BACKUP)
    except OSError:
        return
    os.makedirs(CONFIG_DIR, exist_ok=True)
    for name in names:
        os.replace(os.path.join(MASK_BACKUP, name), os.path.join(CONFIG_DIR, name))
    try:
        os.rmdir(MASK_BACKUP)
    except OSError:
        pass


MASK_MODES = [('Off', 0), ('1x', 1), ('2x', 2), ('1x rotated', 3), ('2x rotated', 4)]


def mask_tiles():
    own = own_mask_systems()
    mode = mask_mode()
    rel = read_ini_value('shmask_default')
    tiles = [{'name': 'Shadow mask', 'sub': dict((v, l) for l, v in MASK_MODES)[mode], 'do': ('open', 'maskmode')}]
    if mode:
        tiles.append({'name': 'Mask type', 'sub': mask_name() if rel else 'Not set  press A',
                      'do': ('open', 'masks')})
    if own:
        tiles.append({'name': 'Mask for every system',
                      'sub': '%d system%s use%s its own  press A' % (len(own), 's' if len(own) > 1 else '',
                                                                       '' if len(own) > 1 else 's'),
                      'do': ('maskall', None)})
    return tiles


def network_info():
    """(típus, IP, Wi-Fi-név) az első csatlakozott hálózathoz; a LAN előnyben.
    Típus: 'LAN', 'Wi-Fi', vagy None, ha nincs kapcsolat."""
    import socket
    found = []
    try:
        names = sorted(os.listdir('/sys/class/net'))
    except OSError:
        names = []
    for name in names:
        if name.startswith(('eth', 'en')):
            kind = 'LAN'
        elif name.startswith(('wlan', 'wl')):
            kind = 'Wi-Fi'
        else:
            continue
        try:
            with open('/sys/class/net/%s/operstate' % name) as f:
                if f.read().strip() not in ('up', 'unknown'):
                    continue
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
                packed = fcntl.ioctl(s.fileno(), 0x8915, struct.pack('256s', name[:15].encode()))  # SIOCGIFADDR
            ip = socket.inet_ntoa(packed[20:24])
        except OSError:
            continue  # nincs IP-címe
        ssid = ''
        if kind == 'Wi-Fi':
            import subprocess
            for command in (['iwgetid', '-r', name], ['wpa_cli', '-i', name, 'status']):
                try:
                    out = subprocess.run(command, capture_output=True, text=True, timeout=2).stdout
                except (OSError, subprocess.SubprocessError):
                    continue
                if command[0] == 'iwgetid':
                    ssid = out.strip()
                else:
                    ssid = next((line[5:] for line in out.splitlines() if line.startswith('ssid=')), '')
                if ssid:
                    break
        found.append((kind, ip, ssid))
    found.sort(key=lambda entry: entry[0] != 'LAN')
    return found[0] if found else (None, '', '')


def network_tile():
    kind, ip, ssid = network_info()
    if not kind:
        return {'name': 'Network', 'sub': 'Not connected', 'do': ('network', None)}
    return {'name': kind, 'sub': ip, 'badge': ssid or None, 'do': ('network', None)}


def download_status():
    if DOWNLOAD['running']:
        if not DOWNLOAD['total']:
            return 'Downloading %s' % DOWNLOAD['system']
        return 'Downloading %d of %d' % (DOWNLOAD['done'], DOWNLOAD['total'])
    # A látható rendszerek változásakor újra megnézzük (háttérben), minden megvan-e.
    key = (frozenset(load_hidden()), show_every_system())
    if key != COMPLETE_CHECK['key']:
        COMPLETE_CHECK['key'] = key
        if DOWNLOAD['message'] == COMPLETE_MESSAGE:
            DOWNLOAD['message'] = ''
        import threading
        threading.Thread(target=check_download_complete, args=(key,), daemon=True).start()
    return DOWNLOAD['message'] or 'For the shown systems'


def since_start():
    return '%.1f s' % (time.time() - T0)


def menu_session():
    """A menümag betöltésének azonosítója: a MiSTer minden magbetöltéskor újraírja
    a /tmp/CORENAME-et, így a módosítási idő új menümenetet jelez."""
    try:
        st = os.stat('/tmp/CORENAME')
        return core_name().upper(), st.st_mtime_ns
    except OSError:
        return '', 0


def run_menu(keyboard=None, switched=False):
    """Egy menümenet. Visszatérés: 'launched', 'update' vagy 'exit'.
    switched: a Linux-képernyő már látszik (pl. az Update All után)."""
    already = False
    if keyboard and not switched:
        # Bekapcsoláskor a kis indító szkript már átválthatott: ilyenkor egy újabb
        # F9 visszakapcsolna a gyári menüre.
        waited = time.time()
        while fast_switch_running() and not os.path.exists(FAST_SWITCH_DONE) and time.time() - waited < 10:
            time.sleep(0.02)
        # A jelzőfájl csak az első menümenetre érvényes (a /tmp minden indításkor
        # üres): a MiSTer a /tmp/CORENAME-et induláskor többször is újraírja, ezért
        # nem az időbélyeget hasonlítjuk, hanem a fájl meglétét, és utána töröljük.
        try:
            with open(FAST_SWITCH_MARK) as f:
                already = f.read().strip() == 'switched'
        except OSError:
            already = False
        if os.path.exists(FAST_SWITCH_MARK):
            try:
                os.remove(FAST_SWITCH_MARK)
            except OSError:
                pass
        if already:
            log('Already switched by the fast switch (%s).' % since_start())
        elif not keyboard.opened_by_mister():
            log('MiSTer has not opened the virtual keyboard, trying anyway.')
        if not already and not switch_to_linux_screen(keyboard):
            log('MiSTer did not switch to the Linux screen; the menu will not open.')
            return 'failed'
        log('Switched (%s).' % since_start())
    # Teljes felbontáson rajzolunk (a régi felezés-visszaállítás kikerült: 768 soros
    # képernyőn feleslegesen 1,5 másodpercet várt egy soha be nem következő váltásra).
    screen = Screen()
    console = Console()
    app = controls = None
    SHOT_STATE['screen'] = screen  # képernyőkép: a mi menünk látszik
    try:
        # A menü feketéből úszik be: az átváltás után fekete marad a kép, amíg a
        # menü elkészül, aztán beúsztatjuk.
        screen.rect(0, 0, screen.width, screen.height, (0, 0, 0))
        screen.present()
        screen.hold = True
        log('Black screen shown (%s).' % since_start())
        if PREPARED is not None and not PREPARED_DONE.is_set():
            while not PREPARED_DONE.is_set() and PREPARED.is_alive():
                time.sleep(0.02)  # a rendszerlista elkészültéig
        app = App(screen)
        app.render()
        screen.fade_in()
        log('Menu opened %dx%d (%s).' % (screen.width, screen.height, since_start()))
        controls = Input(grab=True)
        if not controls.devices:
            app.status = 'No controller or keyboard found.'
            app.render()
            time.sleep(5)
            return 'exit'
        refreshed = time.time()
        last_input = time.time()
        shown_status = DOWNLOAD['message']
        # Ha az előfutár váltott: újraindítás után (meleg indítás) a MiSTer pár
        # tized másodperccel később visszaveheti a képet. Ilyenkor újra lefoglalja
        # a kontrollert; ezt az első 4 másodpercben figyeljük, és újra váltunk.
        verify_until = 0
        if keyboard and SWITCH_UNCHECKED['value']:
            verify_until = time.time() + 20  # az eszközök később jelennek meg: tovább figyeljük
        elif keyboard and already:
            verify_until = time.time() + 4
        next_check = time.time() + 0.3
        while app.result is None:
            actions = controls.poll(0.02)
            app.tick()
            if verify_until and time.time() >= next_check:
                next_check = time.time() + 0.3
                if time.time() > verify_until:
                    verify_until = 0
                elif mister_released_input(controls.grabbed) is False:
                    log('The stock menu took the screen back; switching again.')
                    if switch_to_linux_screen(keyboard, skip=controls.grabbed):
                        console.reassert()
                        app.render()
                        # Az oda-vissza váltás a MiSTer indulása közben elronthatja a kép
                        # ütemét (hullámzó, kígyózó kép): kicsit később újra beállítjuk.
                        VIDEO_REFRESH['due'] = time.time() + 1.5
                    verify_until = 0
            if actions:
                last_input = time.time()
            elif app.image_pending and time.time() - last_input > 0.12:
                app.idle()  # megállt a lapozás: jöhet a borító
            elif app.page_name == 'settings' and (DOWNLOAD['running'] or shown_status != DOWNLOAD['message']) \
                    and time.time() - refreshed > 1:
                shown_status = DOWNLOAD['message']
                keep = app.selected
                app.page = app.build('settings')
                app.selected = keep
                app.render()
                refreshed = time.time()
            if SHOT_STATE['saved']:
                SHOT_STATE['saved'] = None
                app.status = 'Screenshot saved'
                app.render()
            if VIDEO_REFRESH['due'] and time.time() >= VIDEO_REFRESH['due']:
                VIDEO_REFRESH['due'] = 0
                refresh_video_output(screen)
                app.render()
            global SYSTEMS_UPDATE
            if SYSTEMS_UPDATE is not None:
                app.systems, SYSTEMS_UPDATE = SYSTEMS_UPDATE, None
                KNOWN_SYSTEMS[:] = app.systems
                export_user_ini()
                if app.page_name in ('home', 'customize'):
                    keep = app.selected
                    app.page = app.build(app.page_name, app.page_arg)
                    app.selected = min(keep, max(0, len(app.page['items']) - 1))
                    app.keep_visible()
                    app.render()
            if not actions:
                # A rendszerindítás végén (bejelentkező képernyő, betűkészlet) a konzol
                # belerajzolhat a képbe: az első fél percben időnként újra kitesszük.
                if time.time() - refreshed > 2 and float(uptime()) < 45:
                    console.reassert()
                    screen.present()
                    refreshed = time.time()
                continue
            before, old, old_strip = app.view_state(), app.selected, app.strip_index
            for action in actions:
                app.handle(action)
                if app.result:
                    break
            if app.result is None:
                if app.view_state() == before:
                    if app.selected != old:
                        app.render_selection(old, app.selected)
                    if app.strip_index != old_strip and app.page.get('strip'):
                        app.render_strip()  # a sávon lépve csak a sáv rajzolódik újra
                else:
                    app.render()
        return app.result
    finally:
        SHOT_STATE['screen'] = None  # innentől a core képe látszik
        if controls:
            controls.close()
        launched = app is not None and app.result in ('launched', 'update')
        if app and not launched:
            app.leave()
            screen.rect(0, 0, screen.width, screen.height, (0, 0, 0))
            screen.present()
        console.restore()
        if keyboard and not launched:
            return_to_mister_menu(keyboard)


def return_to_mister_menu(keyboard):
    """F12: a MiSTer kikapcsolja a Linux-képernyőt és megnyitja a menüjét (OSD).
    Ha a gyári menü visszakapta a kontrollert, sikerült."""
    for key in (KEY_F12, KEY_F12, KEY_F9):
        keyboard.press(key)
        for _ in range(15):
            time.sleep(0.1)
            if mister_released_input() is not True:
                log('Back to the MiSTer menu (%s).' % ('F12' if key == KEY_F12 else 'F9'))
                return
    log('The MiSTer menu did not take the controller back.')


PREPARED = None  # az előkészítő szál (bekapcsoláskor)


class _Flag:
    def __init__(self):
        self.value = False

    def set(self):
        self.value = True

    def is_set(self):
        return self.value


PREPARED_DONE = _Flag()
CACHE = os.path.join(STATE_DIR, 'menu-cache.pickle')
SYSTEMS_UPDATE = None  # a háttérben frissített rendszerlista, ha változott


def cache_stamp():
    st = os.stat(os.path.abspath(__file__))
    return (st.st_size, int(st.st_mtime))


def load_cache():
    """Kibontott betűk és rendszerlista az előző indításból (egy lépésben)."""
    global _systems_cache
    import pickle
    try:
        with open(CACHE, 'rb') as f:
            data = pickle.load(f)
        # A darabszámok a menü új változatánál is jók (a mappák aláírása ellenőrzi
        # őket), így induláskor nem villan fel minden rendszer.
        GAME_COUNTS.update(data.get('counts', {}))
        if data.get('stamp') != cache_stamp():
            return False
        _systems_cache = data['systems']
        GAME_COUNTS.update(data.get('counts', {}))
        return True
    except Exception:  # noqa: BLE001 - sérült vagy régi gyorsítótár: újraépítjük
        return False


def save_cache(systems):
    import pickle
    try:
        tmp = CACHE + '.tmp'
        with open(tmp, 'wb') as f:
            pickle.dump({'stamp': cache_stamp(), 'systems': systems, 'counts': dict(GAME_COUNTS)}, f,
                        protocol=pickle.HIGHEST_PROTOCOL)
        os.replace(tmp, CACHE)
    except OSError as error:
        log('Could not save cache: %r' % (error,))


def loading_screen(screen):
    """Fekete kép „Betöltés…” felirattal: azonnal eltakarja a gyári menüt."""
    screen.rect(0, 0, screen.width, screen.height, (0, 0, 0))
    font = PixelFont(screen, 'small')
    text = 'Loading'
    w, h = canvas_size(screen)
    font.draw((w - font.width(text)) // 2, h // 2 + 5, text, GRAY, BLACK)
    screen.present()


def save_boot_log():
    """A rendszer saját naplója (melyik indítószkript mikor futott), a
    hibakereséshez: /media/fat/dosi-dosi/dosi-dosi-boot.log"""
    try:
        with open('/var/log/messages', encoding='utf-8', errors='replace') as f:
            text = f.read()[-60000:]
        with open(os.path.join(STATE_DIR, 'dosi-dosi-boot.log'), 'w', encoding='utf-8') as f:
            f.write('uptime: %s s\n%s' % (uptime(), text))
    except OSError:
        pass


def prepare(height):
    """A bitképes betűknek nincs előkészítése (a régi, élsimított betűk helyett)."""
    return None


FAST_SWITCH_PATH = os.path.join(STATE_DIR, 'fast_switch.py')
FAST_SWITCH_MARK = '/tmp/dosi-dosi-switched'
FAST_SWITCH_DONE = '/tmp/dosi-dosi-fastdone'  # az előfutár befejezte a váltási kísérletet
KEY_PIPE = '/tmp/dosi-dosi-keys'  # ezen kérjük az előfutártól a billentyűnyomást
# A régi Python-előfutár helye (ha egy korábbi telepítésből ott maradt, töröljük).



# Az előfutár lefordított (ARM) változata: ezredmásodpercek alatt indul, míg a
# Python bekapcsoláskor 1,5-2 mp alatt. Forrás: fast_switch.c.
FAST_SWITCH_BIN = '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IG5vdCBlbXB0eQBDb25uZWN0aW9uIHJlc2V0IGJ5IHBlZXIAT3BlcmF0aW9uIHRpbWVkIG91dABDb25uZWN0aW9uIHJlZnVzZWQASG9zdCBpcyBkb3duAEhvc3QgaXMgdW5yZWFjaGFibGUAQWRkcmVzcyBpbiB1c2UAQnJva2VuIHBpcGUASS9PIGVycm9yAE5vIHN1Y2ggZGV2aWNlIG9yIGFkZHJlc3MAQmxvY2sgZGV2aWNlIHJlcXVpcmVkAE5vIHN1Y2ggZGV2aWNlAE5vdCBhIGRpcmVjdG9yeQBJcyBhIGRpcmVjdG9yeQBUZXh0IGZpbGUgYnVzeQBFeGVjIGZvcm1hdCBlcnJvcgBJbnZhbGlkIGFyZ3VtZW50AEFyZ3VtZW50IGxpc3QgdG9vIGxvbmcAU3ltYm9saWMgbGluayBsb29wAEZpbGVuYW1lIHRvbyBsb25nAFRvbyBtYW55IG9wZW4gZmlsZXMgaW4gc3lzdGVtAE5vIGZpbGUgZGVzY3JpcHRvcnMgYXZhaWxhYmxlAEJhZCBmaWxlIGRlc2NyaXB0b3IATm8gY2hpbGQgcHJvY2VzcwBCYWQgYWRkcmVzcwBGaWxlIHRvbyBsYXJnZQBUb28gbWFueSBsaW5rcwBObyBsb2NrcyBhdmFpbGFibGUAUmVzb3VyY2UgZGVhZGxvY2sgd291bGQgb2NjdXIAU3RhdGUgbm90IHJlY292ZXJhYmxlAFByZXZpb3VzIG93bmVyIGRpZWQAT3BlcmF0aW9uIGNhbmNlbGVkAEZ1bmN0aW9uIG5vdCBpbXBsZW1lbnRlZABObyBtZXNzYWdlIG9mIGRlc2lyZWQgdHlwZQBJZGVudGlmaWVyIHJlbW92ZWQARGV2aWNlIG5vdCBhIHN0cmVhbQBObyBkYXRhIGF2YWlsYWJsZQBEZXZpY2UgdGltZW91dABPdXQgb2Ygc3RyZWFtcyByZXNvdXJjZXMATGluayBoYXMgYmVlbiBzZXZlcmVkAFByb3RvY29sIGVycm9yAEJhZCBtZXNzYWdlAEZpbGUgZGVzY3JpcHRvciBpbiBiYWQgc3RhdGUATm90IGEgc29ja2V0AERlc3RpbmF0aW9uIGFkZHJlc3MgcmVxdWlyZWQATWVzc2FnZSB0b28gbGFyZ2UAUHJvdG9jb2wgd3JvbmcgdHlwZSBmb3Igc29ja2V0AFByb3RvY29sIG5vdCBhdmFpbGFibGUAUHJvdG9jb2wgbm90IHN1cHBvcnRlZABTb2NrZXQgdHlwZSBub3Qgc3VwcG9ydGVkAE5vdCBzdXBwb3J0ZWQAUHJvdG9jb2wgZmFtaWx5IG5vdCBzdXBwb3J0ZWQAQWRkcmVzcyBmYW1pbHkgbm90IHN1cHBvcnRlZCBieSBwcm90b2NvbABBZGRyZXNzIG5vdCBhdmFpbGFibGUATmV0d29yayBpcyBkb3duAE5ldHdvcmsgdW5yZWFjaGFibGUAQ29ubmVjdGlvbiByZXNldCBieSBuZXR3b3JrAENvbm5lY3Rpb24gYWJvcnRlZABObyBidWZmZXIgc3BhY2UgYXZhaWxhYmxlAFNvY2tldCBpcyBjb25uZWN0ZWQAU29ja2V0IG5vdCBjb25uZWN0ZWQAQ2Fubm90IHNlbmQgYWZ0ZXIgc29ja2V0IHNodXRkb3duAE9wZXJhdGlvbiBhbHJlYWR5IGluIHByb2dyZXNzAE9wZXJhdGlvbiBpbiBwcm9ncmVzcwBTdGFsZSBmaWxlIGhhbmRsZQBSZW1vdGUgSS9PIGVycm9yAFF1b3RhIGV4Y2VlZGVkAE5vIG1lZGl1bSBmb3VuZABXcm9uZyBtZWRpdW0gdHlwZQBNdWx0aWhvcCBhdHRlbXB0ZWQAUmVxdWlyZWQga2V5IG5vdCBhdmFpbGFibGUAS2V5IGhhcyBleHBpcmVkAEtleSBoYXMgYmVlbiByZXZva2VkAEtleSB3YXMgcmVqZWN0ZWQgYnkgc2VydmljZQAAAG0AhQCfAA0BCwIVAqUCggIdAzEDJQHxAFsAQgMvAv8ArwBTAUUCVAJkApQC4QL/AlEAcwJOA9kARgFlAV0D/wErADgAfwPPAmwD2gN7AbwCAADzAw4EAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAhBDUERwRWBAAAAAAAAG8EAAAAAAAAhQQLBwAAlAS7AAAAoAQAAAAAAAAAAAAAAAAVAAAAAAAAAL0EygTnBPkEGAUvBUYFYAVuBYwF8AG1BcsF2wXvBQsGjwEeBjgGTAZhBgAAqAG8Ac8B3AGDBqEGtwYAAAAAAAAAAMkG2gbpBvkGxwMeBzkHSQdeB7MDnQMAAAIAAMADAADABAAAwAUAAMAGAADABwAAwAgAAMAJAADACgAAwAsAAMAMAADADQAAwA4AAMAPAADAEAAAwBEAAMASAADAEwAAwBQAAMAVAADAFgAAwBcAAMAYAADAGQAAwBoAAMAbAADAHAAAwB0AAMAeAADAHwAAwAAAALMBAADDAgAAwwMAAMMEAADDBQAAwwYAAMMHAADDCAAAwwkAAMMKAADDCwAAwwwAAMMNAADTDgAAww8AAMMAAAy7AQAMwwIADMMDAAzDBAAM2wEAAgADAAQABQAGAAcACAAJAAoADAAPABIAFAAZAB8AJAAqADIAPwBIAFQAZgB/AJIAqgDMAP8AJAFUAZkB/wFIAqoCMgP/A5EEVAVlBv8HJAmqCswM/w9IElQVmBn/H/////////////////////////////////////////////////////////////////8AAQIDBAUGBwgJ/////////woLDA0ODxAREhMUFRYXGBkaGxwdHh8gISIj////////CgsMDQ4PEBESExQVFhcYGRobHB0eHyAhIiP/////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////////AAECBAcDBgUAAAAAAAAAALCg4wDgoOMQEJ/lARCP4A0AoOEPwMDjDNCg4QAAAOsMAAAAAEgt6QjQTeIAIKDhAACg4wQQkuQEAI3lIACf5QAAn+cAAI3lGACf5QAAn+cUMJ/lAzCf5zEGAOsI0I3iAIi96NC5AQDIuQEAxLkBABFALekc0E3iBABS47IAADoAMGHiAzAT4gcAAAqDz7DhAyBC4AEw0UQBQNEkAcDRJAEwwEQBQMAkAcDAJAHAIOADABzjJwAAGuAPjegAMGDiHDAT4goAAAoCAFPhHDACggPOsOHwALEoAAOxSPAAoCgAA6BIBAAT4wSgkRQEoIAUAyBC4CAgUuIEAAA68A+x6CAgUuLwD6Do+///KiAgguIfABLjDAAACgLOsOHwALEoAAOxSPAAoCgAA6BIAs+w4QQwkSSyQNFABDCAJLJAwEABABLjADDRFQAwwBXgD73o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'
FAST_SWITCH_BIN_PATH = os.path.join(STATE_DIR, 'fast_switch')


def write_fast_switch():
    """A lefordított előfutár kiírása, ha hiányzik vagy régi; a régi Python-
    változat törlése (különben a két előfutár egymásra küldené az F9-et)."""
    try:
        os.remove(FAST_SWITCH_PATH)
        log('Old fast switch script removed.')
    except OSError:
        pass
    import base64
    data = base64.b64decode(FAST_SWITCH_BIN)
    try:
        with open(FAST_SWITCH_BIN_PATH, 'rb') as f:
            if f.read() == data:
                return
    except OSError:
        pass
    try:
        os.makedirs(os.path.dirname(FAST_SWITCH_BIN_PATH), exist_ok=True)
        with open(FAST_SWITCH_BIN_PATH + '.tmp', 'wb') as f:
            f.write(data)
        os.replace(FAST_SWITCH_BIN_PATH + '.tmp', FAST_SWITCH_BIN_PATH)
        log('Fast switch program written.')
    except OSError as error:
        log('Could not write the fast switch program: %r' % (error,))


def fast_switch_running():
    for cmdline in glob.glob('/proc/[0-9]*/cmdline'):
        try:
            with open(cmdline, 'rb') as f:
                if b'fast_switch' in f.read():
                    return True
        except OSError:
            pass
    return False


EARLY_SCRIPT = '/etc/init.d/S03dosi-dosi'
LEGACY_EARLY_SCRIPTS = ['/etc/init.d/S03mistermenu', '/etc/init.d/S03dosidosi']  # korábbi nevek
EARLY_CONTENT = '''#!/bin/sh
# dosi-dosi menu for MiSTer: early start (written by dosi-dosi.py --install-early).
# Runs before networking and Wi-Fi so the stock menu is not visible for long.
case "$1" in
    start)
        mkdir -p /media/fat/dosi-dosi
        echo "[$(cut -d' ' -f1 /proc/uptime) s] S03dosi-dosi: start" >> /media/fat/dosi-dosi/dosi-dosi.log 2>/dev/null
        # First a tiny compiled program that only hides the stock menu (it starts
        # in milliseconds). Copied to /tmp because the SD card may not allow running it.
        if [ -f /media/fat/dosi-dosi/fast_switch ]; then
            cp /media/fat/dosi-dosi/fast_switch /tmp/fast_switch && chmod +x /tmp/fast_switch &&
                /tmp/fast_switch >> /media/fat/dosi-dosi/dosi-dosi.log 2>&1 &
        fi
        # Loaded as a module so the compiled bytecode is cached between boots.
        # (A kötőjeles fájlnév nem importálható közvetlenül, ezért a fájlból töltjük be.)
        [ -f /media/fat/Scripts/dosi-dosi.py ] &&
            python3 -S -c 'import sys, importlib.util as u; sys.pycache_prefix = "/media/fat/dosi-dosi/pycache"; sys.argv = ["dosi-dosi", "--boot"]; s = u.spec_from_file_location("dosi_dosi", "/media/fat/Scripts/dosi-dosi.py"); m = u.module_from_spec(s); s.loader.exec_module(m); m.cli()' >> /media/fat/dosi-dosi/dosi-dosi.log 2>&1 &
        ;;
esac
'''


def remount_root(mode):
    import subprocess  # csak itt kell: induláskor ne lassítson
    result = subprocess.run(['mount', '-o', 'remount,' + mode, '/'], capture_output=True, text=True)
    if result.returncode:
        raise OSError('mount -o remount,%s /: %s' % (mode, result.stderr.strip()))


def install_early(remove=False):
    """A korai indítószkript beírása a MiSTer Linux-rendszerébe (linux.img).
    Egy Linux-frissítés felülírja: a user-startup.sh minden induláskor
    ellenőrzi, és ha hiányzik, visszaírja."""
    try:
        with open(EARLY_SCRIPT) as f:
            current = f.read()
    except OSError:
        current = None
    if (current == EARLY_CONTENT) != remove:
        return  # már rendben van
    try:
        remount_root('rw')
    except OSError as error:
        log('Early start: the system is not writable (%s).' % error)
        return
    try:
        if remove:
            os.remove(EARLY_SCRIPT)
            log('Early start removed.')
        else:
            tmp = EARLY_SCRIPT + '.tmp'
            with open(tmp, 'w') as f:
                f.write(EARLY_CONTENT)
            os.chmod(tmp, 0o755)
            os.replace(tmp, EARLY_SCRIPT)
            log('Early start installed: %s (active from the next power-on).' % EARLY_SCRIPT)
        os.sync()
    except OSError as error:
        log('Early start: write error (%r).' % (error,))
    finally:
        try:
            remount_root('ro')
        except OSError as error:
            log('Early start: %s' % error)


def single_instance():
    """Csak egy figyelő futhat (a korai szkript és a user-startup.sh is indítja)."""
    global _lock
    for path in ('/tmp/dosi-dosi.lock', '/run/dosi-dosi.lock', '/dev/shm/dosi-dosi.lock'):
        try:
            _lock = open(path, 'w')
        except OSError:
            continue
        try:
            fcntl.flock(_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return True
        except OSError:
            log('A watcher is already running; this instance exits.')
            return False
    log('Could not create lock file; the watcher runs without it.')
    return True


def hidraw_devices():
    """(útvonal, HID_ID) párok. A kontroller nyers USB-jelentései itt játék közben
    is olvashatók: a MiSTer a /dev/input eszközt lefoglalja, a hidraw-t nem."""
    found = []
    for path in sorted(glob.glob('/dev/hidraw*')):
        hid_id = ''
        try:
            with open('/sys/class/hidraw/%s/device/uevent' % os.path.basename(path)) as f:
                for line in f:
                    if line.startswith('HID_ID='):
                        hid_id = line.split('=', 1)[1].strip()
        except OSError:
            pass
        found.append((path, hid_id))
    return found


def read_reports(fd):
    """A legutolsó jelentés (a régebbiek kimaradnak), vagy None; kihúzáskor OSError."""
    last = None
    while True:
        try:
            data = os.read(fd, 256)
        except BlockingIOError:
            return last
        if not data:
            return last
        last = data


def load_combo():
    combo = load_settings().get('exit_combo')
    if isinstance(combo, dict) and combo.get('masks'):
        return combo['id'], {int(k): v for k, v in combo['masks'].items()}
    return None


class ComboLearner:
    """Settings, Exit combo: megjegyzi, mely gombok vannak 2 másodpercig együtt
    nyomva (a nyers jelentés mely bitjei). Bármilyen kontrollerrel működik."""
    HOLD, TIMEOUT = 2.0, 15.0

    def __init__(self):
        self.devices = {}
        for path, hid_id in hidraw_devices():
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
            except OSError:
                continue
            self.devices[fd] = {'id': hid_id, 'base': None, 'seen': None, 'pattern': {}, 'since': 0.0}
        self.started = time.time()
        self.progress = 0.0

    def close(self):
        for fd in self.devices:
            try:
                os.close(fd)
            except OSError:
                pass
        self.devices = {}

    def poll(self):
        """None: még tart; (id, maszkok): kész; False: lejárt az idő."""
        now = time.time()
        ready = select.select(list(self.devices), [], [], 0)[0] if self.devices else []
        for fd in ready:
            device = self.devices[fd]
            try:
                report = read_reports(fd)
            except OSError:
                continue
            if not report:
                continue
            if device['base'] is None or len(report) != len(device['base']):
                device['base'] = bytearray(report)  # az első jelentés: semmi sincs nyomva
                device['seen'] = [{b} for b in report]
                continue
            pattern = {}
            for i, value in enumerate(report):
                device['base'][i] &= value
                device['seen'][i].add(value)
                if len(device['seen'][i]) > 6:
                    continue  # analóg tengely: sokféle érték, nem gomb
                bits = value & ~device['base'][i] & 0xFF
                if bits:
                    pattern[i] = bits
            if pattern != device['pattern']:
                device['pattern'], device['since'] = pattern, now
        self.progress = 0.0
        for device in self.devices.values():
            pattern = device['pattern']
            if sum(bin(m).count('1') for m in pattern.values()) < 2:
                continue  # legalább két gomb kell, hogy játék közben véletlenül ne jöjjön elő
            held = now - device['since']
            self.progress = max(self.progress, min(1.0, held / self.HOLD))
            if held >= self.HOLD:
                return device['id'], dict(pattern)
        if now - self.started > self.TIMEOUT:
            return False
        return None


# ---- Képernyőkép gombkombinációval ---------------------------------------------
# A Settings-ben megtanított két gombot 2 másodpercig nyomva tartva bárhol
# képernyőkép készül a dosi-dosi/screenshots mappába. Játék közben a MiSTer
# saját képernyőkép-funkciója dolgozik (a core képe), a mi menünkben a Linux-
# képernyő tartalmát mentjük el mi magunk.
SCREENSHOTS = os.path.join(STATE_DIR, 'screenshots')
MISTER_SCREENSHOTS = os.path.join(ROOT, 'screenshots')
SHOT_STATE = {'screen': None, 'learning': False, 'saved': None}


def load_shot_combo():
    combo = load_settings().get('screenshot_combo')
    if isinstance(combo, dict) and combo.get('masks'):
        return combo['id'], {int(k): v for k, v in combo['masks'].items()}
    return None


def write_png(path, width, height, rows):
    """Egyszerű PNG-író (RGB, szűrő nélkül): nincs szükség külső könyvtárra."""
    import zlib
    raw = b''.join(b'\x00' + row for row in rows)

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    with open(path + '.tmp', 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n')
        f.write(chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)))
        f.write(chunk(b'IDAT', zlib.compress(raw, 6)))
        f.write(chunk(b'IEND', b''))
    os.replace(path + '.tmp', path)


def shot_name(prefix):
    stamp = time.strftime('%Y%m%d_%H%M%S')
    name = '%s_%s.png' % (prefix, stamp)
    number = 2
    while os.path.exists(os.path.join(SCREENSHOTS, name)):
        name = '%s_%s_%d.png' % (prefix, stamp, number)
        number += 1
    return name


def save_menu_screenshot(screen):
    """A mi menünk képe a Linux-képernyőről (32 bites, BGRA)."""
    if screen.bpp != 32:
        raise OSError('unsupported screen format: %d bit' % screen.bpp)
    os.makedirs(SCREENSHOTS, exist_ok=True)
    rows = []
    for y in range(screen.height):
        start = y * screen.stride
        line = screen.fb[start:start + screen.width * 4]
        rgb = bytearray(screen.width * 3)
        rgb[0::3], rgb[1::3], rgb[2::3] = line[2::4], line[1::4], line[0::4]
        rows.append(bytes(rgb))
    path = os.path.join(SCREENSHOTS, shot_name('dosi-dosi'))
    write_png(path, screen.width, screen.height, rows)
    return path


def save_core_screenshot():
    """Játék közben: a MiSTer elkészíti (a /media/fat/screenshots-ba), mi
    átrakjuk a dosi-dosi/screenshots mappába."""
    core = current_core_name() or 'core'
    name = shot_name(''.join(c if c.isalnum() or c in '-_' else '_' for c in core))
    existed = os.path.isdir(MISTER_SCREENSHOTS)
    # Ha a fájlnevet mi adjuk meg, a MiSTer nem hozza létre a mappát (enélkül a
    # mentés 'Screenshot failed' hibával leáll), ezért előbb mi készítjük el.
    os.makedirs(MISTER_SCREENSHOTS, exist_ok=True)
    # 'scaled': a képernyőn látható méretben és képarányban. A nyers változat
    # a core belső felbontása, ami sok gépnél torz (pl. kétszer olyan magas).
    send_command('screenshot scaled ' + name)
    source = os.path.join(MISTER_SCREENSHOTS, name)
    deadline = time.time() + 8
    size = -1
    while time.time() < deadline:
        time.sleep(0.25)
        try:
            now = os.path.getsize(source)
        except OSError:
            continue
        if now and now == size:  # a MiSTer befejezte az írást
            break
        size = now
    else:
        raise OSError('the MiSTer did not save the screenshot')
    os.makedirs(SCREENSHOTS, exist_ok=True)
    target = os.path.join(SCREENSHOTS, name)
    os.replace(source, target)
    if not existed:
        try:
            os.rmdir(MISTER_SCREENSHOTS)  # a MiSTer hozta létre most: ne maradjon üres mappa
        except OSError:
            pass
    return target


def current_core_name():
    try:
        with open('/tmp/CORENAME') as f:
            return f.read().strip()
    except OSError:
        return ''


def take_screenshot():
    screen = SHOT_STATE['screen']
    try:
        path = save_menu_screenshot(screen) if screen is not None else save_core_screenshot()
        log('Screenshot saved: %s' % path)
        SHOT_STATE['saved'] = time.time()
    except Exception as error:  # noqa: BLE001
        log('Screenshot failed: %r' % (error,))


def screenshot_hotkey_loop():
    """Háttérszál: a képernyőkép-kombinációt figyeli minden kontrolleren
    (a nyers jelentéseket csak olvassa, a játék ugyanúgy megkapja őket)."""
    devices, combo, scanned, since, fired = {}, None, 0.0, None, 0.0
    while True:
        try:
            now = time.time()
            if now - scanned > 2:
                scanned = now
                combo = load_shot_combo()
                if not combo:
                    for fd in devices:
                        os.close(fd)
                    devices = {}
                else:
                    known = {path for path, _ in devices.values()}
                    for path, hid_id in hidraw_devices():
                        if path not in known and hid_id == combo[0]:
                            try:
                                devices[os.open(path, os.O_RDONLY | os.O_NONBLOCK)] = [path, b'']
                            except OSError:
                                pass
            if not devices:
                time.sleep(0.5)
                continue
            for fd in select.select(list(devices), [], [], 0.1)[0]:
                try:
                    report = read_reports(fd)
                except OSError:
                    os.close(fd)
                    devices.pop(fd, None)
                    continue
                if report:
                    devices[fd][1] = report
            masks = combo[1]
            pressed = not SHOT_STATE['learning'] and any(
                report and all(i < len(report) and report[i] & m == m for i, m in masks.items())
                for _, report in devices.values())
            # A kép a lenyomás pillanatában készül (nem kell nyomva tartani: addigra
            # már más látszana). Egy lenyomás egy kép; újra elengedés után.
            now = time.time()
            if not pressed:
                since = None
            elif since is None:
                since = now
                if now - fired > 1:
                    fired = now
                    take_screenshot()
        except Exception as error:  # noqa: BLE001 - a szál ne álljon le
            log('Screenshot hotkey: %r' % (error,))
            time.sleep(2)


class ExitHotkey:
    """Játék közben a Settings-ben beállított gombkombinációt 2 másodpercig
    nyomva tartva visszavisz a menübe: betölti a menümagot, amire a figyelő
    megnyitja a saját menüt. A nyers jelentéseket csak olvassuk, a játék
    ugyanúgy megkapja a gombnyomásokat."""
    HOLD = 2.0
    MENU_CORE = os.path.join(ROOT, 'menu.rbf')

    def __init__(self):
        self.devices = {}  # fd -> [útvonal, utolsó jelentés]
        self.combo = None
        self.scanned = 0.0
        self.since = None
        self.fired = 0.0

    def scan(self):
        self.scanned = time.time()
        self.combo = load_combo()
        if not self.combo:
            self.close()
            return
        known = {path for path, _ in self.devices.values()}
        for path, hid_id in hidraw_devices():
            if path in known or (self.combo[0] and hid_id != self.combo[0]):
                continue
            try:
                self.devices[os.open(path, os.O_RDONLY | os.O_NONBLOCK)] = [path, b'']
            except OSError:
                pass

    def close(self):
        for fd in list(self.devices):
            try:
                os.close(fd)
            except OSError:
                pass
        self.devices, self.since = {}, None

    def poll(self, timeout):
        if time.time() - self.scanned > 2:
            self.scan()
        if not self.devices:
            time.sleep(timeout)
            return
        for fd in select.select(list(self.devices), [], [], timeout)[0]:
            try:
                report = read_reports(fd)
            except OSError:  # kihúzták
                os.close(fd)
                self.devices.pop(fd, None)
                continue
            if report:
                self.devices[fd][1] = report
        masks = self.combo[1]
        now = time.time()
        pressed = any(report and all(i < len(report) and report[i] & m == m for i, m in masks.items())
                      for _, report in self.devices.values())
        if not pressed:
            self.since = None
        elif self.since is None:
            self.since = now
        elif now - self.since >= self.HOLD and now - self.fired > 5:
            self.fired, self.since = now, None
            log('Exit combo held: loading the menu core.')
            try:
                launch(self.MENU_CORE)
            except OSError as error:
                log('Exit combo failed: %r' % (error,))


REOPEN_FLAG = '/tmp/dosi-dosi-reopen'
STARTED_MARK = '/tmp/dosi-dosi-started'  # a /tmp bekapcsoláskor kiürül


def stop_fast_switch():
    """A háttérben maradt gyorsindító (gombküldő) leállítása."""
    import subprocess
    try:
        subprocess.run(['killall', 'fast_switch'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
    except (OSError, subprocess.SubprocessError):
        pass


def watch():
    """Bekapcsoláskor indul, és a háttérben marad: valahányszor a MiSTer betölti
    a menümagot (bekapcsolás, újraindítás a menüből, kilépés egy játékból),
    megnyitja a saját menüt. Az X-szel való kilépés után leáll (a gyári menü
    marad); a Scripts menü dosi-dosi-start szkriptje indítja újra."""
    log('Watcher started (%s).' % since_start())
    write_fast_switch()
    hide_menu_video_info()
    # A virtuális billentyűzet már most létrejön: a MiSTer induláskor megnyitja.
    keyboard = None
    try:
        keyboard = make_keyboard()
    except OSError as error:
        log('Virtual keyboard: %r' % (error,))
    global PREPARED
    cached = load_cache()
    cached_systems_list = _systems_cache
    log('Cache: %s (%s).' % ('loaded' if cached else 'missing, building', since_start()))

    def background():
        global _systems_cache, SYSTEMS_UPDATE
        prepare(max(framebuffer_size()[1], 1200))
        catalog()
        systems = find_systems()
        if not cached:
            _systems_cache = systems
            if any(s['type'] != 'core' and s['id'] not in GAME_COUNTS for s in systems):
                # Első indulás: a darabszámok nélkül minden rendszer látszana, ezért
                # előbb megszámoljuk, és csak utána jelenik meg a főmenü.
                update_counts(systems)
            PREPARED_DONE.set()
        elif systems != cached_systems_list:
            SYSTEMS_UPDATE = systems  # a menü frissíti a főmenüt
        if not cached or systems != cached_systems_list:
            save_cache(systems)
        log('Prepared (%s).' % since_start())
        if update_counts(systems):  # csak a megváltozott mappák számolódnak újra
            SYSTEMS_UPDATE = systems
            save_cache(systems)
            log('Game counts updated (%s).' % since_start())
        if whatsnew_scan(systems):  # új játékok, rendszerek, magok: a főmenü sávja
            SYSTEMS_UPDATE = systems
        log("What's new checked (%s)." % since_start())
    import threading
    PREPARED = threading.Thread(target=background, daemon=True)
    PREPARED.start()
    if cached:
        PREPARED_DONE.set()  # a gyorsítótárból azonnal indulhat a menü
    handled = None
    if os.path.exists(REOPEN_FLAG):
        # A dosi-dosi-start.sh indított: a Scripts menü még látszik, a menü a menümag
        # újratöltése után jön (a szkript kéri), nem most rögtön.
        try:
            os.remove(REOPEN_FLAG)
        except OSError:
            pass
        handled = menu_session()
    hotkey = ExitHotkey()
    import threading
    threading.Thread(target=screenshot_hotkey_loop, daemon=True).start()
    while True:
        session = menu_session()
        if session[0] == 'MENU' and session != handled and os.path.exists(COMMAND_PIPE):
            hotkey.close()
            handled = session
            log('Menu core loaded (%s).' % since_start())
            try:
                if keyboard is None:
                    keyboard = make_keyboard()
                result = run_menu(keyboard)
                log('Menu closed: %s.' % result)
                while result == 'update':  # Update All a konzolon, utána vissza a menübe
                    run_update()
                    whatsnew_scan(find_systems())
                    result = run_menu(keyboard, switched=True)
                    log('Menu closed: %s.' % result)
                if result == 'exit':
                    # X: a dosi-dosi teljesen leáll, a gyári menü marad. Vissza a
                    # Scripts menü dosi-dosi-start szkriptjével (vagy újraindítással).
                    hotkey.close()
                    stop_fast_switch()
                    log('Exited with X; dosi-dosi stopped.')
                    return
            except Exception:  # noqa: BLE001
                log(traceback.format_exc())
            handled = menu_session() if menu_session()[0] == 'MENU' else handled
        if session[0] and session[0] != 'MENU':
            hotkey.poll(0.05)  # játék közben: Select + Start a menübe visz
        else:
            hotkey.close()
            time.sleep(0.05)


# ---- Telepítés és eltávolítás ---------------------------------------------------
# Telepítés: a fájlok felmásolása után egyszer a MiSTer Scripts menüjéből a
# dosi-dosi-install (vagy: python3 dosi-dosi.py --install); utána újraindul.
# Eltávolítás: Settings, Uninstall (vagy dosi-dosi-uninstall / --uninstall):
# minden visszaáll az eredetire. A telepítő feljegyzi, mi volt a gépen előtte.
MANIFEST = os.path.join(STATE_DIR, 'install.json')
USER_STARTUP = os.path.join(ROOT, 'linux', 'user-startup.sh')
BLOCK_START, BLOCK_END = '# >>> dosi-dosi >>>', '# <<< dosi-dosi <<<'
LEGACY_BLOCKS = [('# >>> mister-menu >>>', '# <<< mister-menu <<<')]
STARTUP_BLOCK = BLOCK_START + """
# dosi-dosi menu for MiSTer (remove with Settings > Uninstall, or dosi-dosi-uninstall.sh)
[ "$1" = "start" ] && [ -f /media/fat/Scripts/dosi-dosi.py ] && {
    mkdir -p /media/fat/dosi-dosi
    python3 /media/fat/Scripts/dosi-dosi.py --boot >> /media/fat/dosi-dosi/dosi-dosi.log 2>&1 &
    python3 /media/fat/Scripts/dosi-dosi.py --install-early >> /media/fat/dosi-dosi/dosi-dosi.log 2>&1 &
}
""" + BLOCK_END + '\n'
# A névváltás előtti (mister_menu) fájlok: a telepítő és az eltávolítás is törli.
LEGACY_FILES = [os.path.join(ROOT, 'Scripts', name) for name in (
    'mister_menu.py', 'mister_menu_install.sh', 'mister_menu_uninstall.sh',
    'mister-alap.sh', 'update_all_new_items.sh', 'update_all_ujdonsagokkal.sh')]
LEGACY_LOGS = [os.path.join(ROOT, name) for name in (
    'mister-menu.log', 'mister-alap-indulas.log', 'mister-rendszer-indulas.log')]
OUR_FILES = LEGACY_FILES + [os.path.join(ROOT, 'Scripts', name) for name in (
    'dosi_dosi.py', 'dosi_dosi_install.sh', 'dosi_dosi_uninstall.sh',  # aláhúzásos korábbi nevek
    'dosi_dosi_tools.sh', 'dosi_dosi_update.sh',
    'dosi-dosi.py', 'dosi-dosi.sh', 'dosi-dosi-start.sh', 'dosi-dosi-install.sh', 'dosi-dosi-uninstall.sh',
    'dosi-dosi-tools.sh', 'dosi-dosi-update.sh',
    # a fejlesztés közbeni, kézzel bemásolt próbafájlok (ha még ott vannak)
    'mister_menu.sh', 'tesztkep.py', 'tesztkep.sh', 'grafikus_proba.py', 'grafikus_proba.sh',
    'mister_alap_ellenorzes.sh', 'gomb_teszt.py', 'gomb_teszt2.py')]
OUR_LOGS = LEGACY_LOGS + [os.path.join(ROOT, name) for name in ('dosi-dosi.log', 'dosi-dosi-boot.log')] + \
    [os.path.join(STATE_DIR, name) for name in ('dosi-dosi.log', 'dosi-dosi-boot.log')]


def say(message):
    """Telepítéskor a képernyőre (Scripts menü) és a naplóba is."""
    print(message, flush=True)
    log(message)


def strip_block(text):
    """A saját blokkunk kivétele a user-startup.sh-ból (a régebbi, kézzel bemásolt
    változat soraival együtt); a többi sor érintetlen marad."""
    for start, end in [(BLOCK_START, BLOCK_END)] + LEGACY_BLOCKS:
        if start in text and end in text:
            before, rest = text.split(start, 1)
            text = before + rest.split(end, 1)[1].lstrip('\n')
    return ''.join(line for line in text.splitlines(True)
                   if 'mister_menu.py' not in line and 'dosi_dosi.py' not in line and 'dosi-dosi.py' not in line)


def remove_legacy_early():
    old = [path for path in LEGACY_EARLY_SCRIPTS if os.path.exists(path)]
    if not old:
        return
    try:
        remount_root('rw')
    except OSError as error:
        log('Old early start: the system is not writable (%s).' % error)
        return
    try:
        for path in old:
            os.remove(path)
        os.sync()
        log('Old early start removed.')
    except OSError as error:
        log('Old early start: %r' % (error,))
    finally:
        try:
            remount_root('ro')
        except OSError:
            pass


def install():
    say('Installing dosi-dosi...')
    remove_legacy_early()  # a korábbi nevű korai indító ne fusson kétszer
    os.makedirs(STATE_DIR, exist_ok=True)
    manifest = {}
    try:
        with open(MANIFEST, encoding='utf-8') as f:
            manifest = json.load(f)  # újratelepítés: az eredeti állapot feljegyzése marad
    except (OSError, ValueError):
        pass
    try:
        with open(USER_STARTUP, encoding='utf-8') as f:
            # A menü korábbi, kézzel bemásolt user-startup.sh-ja: az egész a miénk volt.
            old_ours = 'mister-alap-indulas.log' in f.read()
    except OSError:
        old_ours = False
    if old_ours:
        with open(USER_STARTUP, 'w', encoding='utf-8') as f:
            f.write('#!/bin/sh\n')
    if 'installed' not in manifest:
        manifest = {'installed': time.strftime('%Y-%m-%d %H:%M'),
                    'boxart_existed': os.path.isdir(BOXART),
                    'user_startup_existed': os.path.exists(USER_STARTUP) and not old_ours}
        with open(MANIFEST, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, indent=1)
    # Indítás: a user-startup.sh-ba egy megjelölt blokk kerül, a többi sor marad.
    try:
        with open(USER_STARTUP, encoding='utf-8') as f:
            text = f.read()
    except OSError:
        text = '#!/bin/sh\n'
    text = strip_block(text).rstrip('\n') + '\n\n' + STARTUP_BLOCK
    os.makedirs(os.path.dirname(USER_STARTUP), exist_ok=True)
    with open(USER_STARTUP + '.tmp', 'w', encoding='utf-8') as f:
        f.write(text)
    os.replace(USER_STARTUP + '.tmp', USER_STARTUP)
    say('Added the start entry to linux/user-startup.sh')
    write_fast_switch()
    install_early()
    os.sync()
    say('Done. The MiSTer will restart now.')


def uninstall(remove_boxart=False):
    INI_EXPORT['off'] = True  # a visszaállítás közben ne írja újra a dosi-dosi.ini-t
    """Minden visszaáll a telepítés előtti állapotra."""
    import shutil
    say('Removing dosi-dosi...')
    manifest = {}
    try:
        with open(MANIFEST, encoding='utf-8') as f:
            manifest = json.load(f)
    except (OSError, ValueError):
        pass
    install_early(remove=True)
    remove_legacy_early()
    try:
        restore_system_settings()
    except OSError as error:
        log('Restoring system settings: %r' % (error,))
    # A menüből átírt MiSTer.ini-kulcsok eredeti értéke vissza.
    try:
        restore_masks()
    except OSError:
        pass
    try:
        restore_multi_ini()
        say('Restored the controller lines in MiSTer.ini')
    except OSError:
        pass
    for key, value in load_settings().get('ini_originals', {}).items():
        try:
            write_ini_value(key, value)
            say('Restored %s in MiSTer.ini' % key)
        except OSError:
            pass
    for key, value in load_settings().get('ini_originals_menu', {}).items():
        try:
            menu_section_value(key, value, record=False)
            say('Restored %s in the [Menu] part of MiSTer.ini' % key)
        except OSError:
            pass
    try:
        with open(USER_STARTUP, encoding='utf-8') as f:
            text = f.read()
        old_ours = 'mister-alap-indulas.log' in text  # a korábbi, kézzel bemásolt változat
        text = strip_block(text)
        if old_ours or (not manifest.get('user_startup_existed', True) and text.strip() in ('', '#!/bin/sh')):
            os.remove(USER_STARTUP)  # mi hoztuk létre, és más nincs benne
        else:
            with open(USER_STARTUP, 'w', encoding='utf-8') as f:
                f.write(text.rstrip('\n') + '\n')
        say('Removed the start entry from linux/user-startup.sh')
    except OSError:
        pass
    # A képek csak külön kérésre törlődnek: letöltésük sokáig tart.
    if remove_boxart:
        try:
            os.remove(USER_INI)  # a beállítások mentése is csak külön kérésre törlődik
        except OSError:
            pass
    if remove_boxart:
        say('Removing the dosi-dosi folder with the box art...')
        LOG_STATE['off'] = True
        shutil.rmtree(STATE_DIR, ignore_errors=True)
    else:
        # A dosi-dosi mappában csak a képek és a dosi-dosi.ini marad meg.
        LOG_STATE['off'] = True
        keep = {os.path.basename(BOXART), os.path.basename(USER_INI), os.path.basename(SCREENSHOTS)}
        for name in os.listdir(STATE_DIR) if os.path.isdir(STATE_DIR) else []:
            if name in keep:
                continue
            path = os.path.join(STATE_DIR, name)
            if os.path.isdir(path):
                shutil.rmtree(path, ignore_errors=True)
            else:
                try:
                    os.remove(path)
                except OSError:
                    pass
    shutil.rmtree(LEGACY_STATE_DIR, ignore_errors=True)
    for path in OUR_FILES + OUR_LOGS + glob.glob(os.path.join(ROOT, 'Scripts', '__pycache__', 'mister_menu*')) + \
            glob.glob(os.path.join(ROOT, 'Scripts', '__pycache__', 'dosi*')):
        try:
            os.remove(path)
        except OSError:
            pass
    try:
        os.rmdir(os.path.join(ROOT, 'Scripts', '__pycache__'))  # csak ha üres
    except OSError:
        pass
    os.sync()
    print('Done. The MiSTer will restart with the stock menu.', flush=True)


def restart_now():
    """Hideg újraindítás, ugyanúgy, mint a MiSTer saját menüje: a teljes chip
    (az FPGA is) alaphelyzetbe áll. A Linux 'reboot' parancsa csak a Linuxot
    indítja újra, az FPGA a régi képbeállítással fut tovább, ettől
    hullámozhat, ugrálhat a kép, amíg a MiSTer újra be nem állítja."""
    import mmap
    import subprocess
    subprocess.run(['sync'])
    time.sleep(0.5)
    try:
        fd = os.open('/dev/mem', os.O_RDWR | os.O_SYNC)
        try:
            # Hideg indítás jelzése a MiSTer indítójának (0x1FFFF000 + 0xF08 = 0).
            flag = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0x1FFFF000)
            flag[0xF08:0xF0C] = struct.pack('<I', 0)
            flag.close()
            # Reset manager (0xFFD05000), ctrl regiszter: 1 = hideg újraindítás.
            regs = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ | mmap.PROT_WRITE, offset=0xFFD05000)
            regs[4:8] = struct.pack('<I', 1)
            regs.close()
        finally:
            os.close(fd)
        time.sleep(5)  # a chip ennyi idő alatt biztosan újraindul
    except (OSError, ValueError) as error:
        log('Cold restart failed (%r); using reboot.' % (error,))
    subprocess.Popen(['reboot'])


def main():
    if '--install' in sys.argv:
        install()
        if '--no-restart' not in sys.argv:
            time.sleep(3)
            restart_now()
    elif '--uninstall' in sys.argv:
        uninstall(remove_boxart='--remove-boxart' in sys.argv)
        if '--no-restart' not in sys.argv:
            time.sleep(3)
            restart_now()
    elif '--install-early' in sys.argv:
        install_early()
    elif '--remove-early' in sys.argv:
        install_early(remove=True)
    elif '--download-boxart' in sys.argv:
        download_boxart(find_systems(), load_hidden(),
                        report=lambda: print('\r%d/%d  found: %d  %s   ' % (
                            DOWNLOAD['done'], DOWNLOAD['total'], DOWNLOAD['found'], DOWNLOAD['system']), end=''))
        print()
        print(DOWNLOAD['message'])
    elif '--boot' in sys.argv:
        log('Start --boot (pid %d, parent %d).' % (os.getpid(), os.getppid()))
        # Bekapcsoláskor két helyről is indul (korai szkript és user-startup.sh).
        # Ha ebben a bekapcsolásban már futott egy (és az X-szel leállították), a
        # később induló ne hozza vissza; csak a dosi-dosi-start.sh szkript indíthatja újra.
        if os.path.exists(STARTED_MARK) and not os.path.exists(REOPEN_FLAG):
            log('dosi-dosi already ran since power-on; this instance exits.')
            return
        if single_instance():
            try:
                open(STARTED_MARK, 'w').close()
            except OSError:
                pass
            watch()
    else:
        run_menu()


def cli():
    try:
        main()
    except Exception:  # noqa: BLE001
        log(traceback.format_exc())
        print('An error occurred, details:', LOG)
        sys.exit(1)


if __name__ == '__main__':
    cli()
