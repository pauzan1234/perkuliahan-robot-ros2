#!/usr/bin/env python3
"""
PEREKAM DATASET ROBOT (Raspberry Pi 3B+, Ubuntu 22.04)
Kendali: keyboard + mouse wireless (dongle di Pi). Motor: Arduino via serial.

Kontrol (pakai keyboard/mouse WIRELESS, bukan keyboard laptop):
  W / panah atas      : maju selama ditahan
  S / panah bawah     : mundur selama ditahan
  C                   : jalan terus (cruise) on/off -> cukup fokus mengarahkan
  A / D, panah kiri/kanan : belok (kembali lurus saat dilepas).
                        Saat robot diam: putar di tempat
  Geser mouse         : belok halus, klik kanan = lurus
  + / -               : naik / turun kecepatan
  R / klik kiri       : mulai / berhenti REKAM (tiap mulai = sesi baru)
  Spasi               : STOP darurat (motor berhenti, rekam berhenti)
  Q / Esc             : keluar

Hasil: ~/dataset/sesi_YYYYmmdd_HHMMSS/images/*.jpg + labels.csv
Live view: http://IP_RASPI:8000
"""
import csv
import selectors
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import serial
from evdev import InputDevice, ecodes, list_devices

# ================= KONFIGURASI =================
PORT_SERIAL = "/dev/ttyUSB0"
BAUD = 9600
TUKAR_KIRI_KANAN = True  # ubah ke True kalau tekan D robot malah belok kiri

PWM_MIN = 90              # PWM terkecil agar motor mulai berputar
PWM_MAKS = 255
KECEPATAN_AWAL = 0.5      # 0.1 - 1.0
GAIN_BELOK = 0.6          # ketajaman belok saat jalan
GAIN_PUTAR = 0.6          # kecepatan putar di tempat

HZ_KONTROL = 20           # update motor per detik
HZ_REKAM = 10             # foto disimpan per detik
KAMERA_LEBAR, KAMERA_TINGGI = 320, 240
SIMPAN_LEBAR, SIMPAN_TINGGI = 160, 120
SIMPAN_SAAT_DIAM = False  # False: foto saat robot diam tidak disimpan
JARAK_STOP_CM = 15        # stop otomatis jika ada halangan dekat (0 = mati)

FOLDER_DATASET = Path.home() / "dataset"
PORT_STREAM = 8000        # 0 = tanpa live view

LAJU_BELOK = 2.0          # perubahan steering keyboard per detik
LAJU_LURUS = 3.0          # kecepatan kembali lurus
SENS_MOUSE = 0.004        # steering per piksel gerakan mouse
# ===============================================


def batas(x, lo=-1.0, hi=1.0):
    return max(lo, min(hi, x))


# ---------------- KAMERA ----------------
class Kamera:
    def __init__(self):
        self.cap = cv2.VideoCapture(0, cv2.CAP_V4L2)
        if not self.cap.isOpened():
            raise SystemExit("ERROR: kamera tidak bisa dibuka (dipakai program lain?)")
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, KAMERA_LEBAR)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, KAMERA_TINGGI)
        self.cap.set(cv2.CAP_PROP_FPS, 20)
        self.lock = threading.Lock()
        self.frame = None
        self.id = 0
        self.jalan = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while self.jalan:
            ok, frame = self.cap.read()
            if not ok:
                time.sleep(0.05)
                continue
            with self.lock:
                self.frame = frame
                self.id += 1

    def ambil(self):
        with self.lock:
            return self.frame, self.id

    def tutup(self):
        self.jalan = False
        time.sleep(0.1)
        self.cap.release()


# ---------------- ARDUINO ----------------
class Arduino:
    def __init__(self):
        try:
            self.ser = serial.Serial(PORT_SERIAL, BAUD, timeout=0)
        except serial.SerialException as e:
            raise SystemExit(f"ERROR: gagal membuka {PORT_SERIAL}: {e}\n"
                             "Pastikan node ROS 2 sudah dimatikan dan user ada di grup 'dialout'.")
        print(f"Arduino: {PORT_SERIAL}, menunggu reset...")
        time.sleep(2.0)               # Arduino reset saat port dibuka
        self.ser.reset_input_buffer()
        self.sisa = b""
        self.jarak = None
        self.waktu_jarak = 0.0

    def kirim_motor(self, kiri, kanan):
        try:
            self.ser.write(f"M,{kiri},{kanan}\n".encode())
        except serial.SerialException as e:
            print(f"\nGagal kirim ke Arduino: {e}")

    def baca(self):
        try:
            n = self.ser.in_waiting
            if n:
                self.sisa += self.ser.read(n)
        except serial.SerialException:
            return
        *baris, self.sisa = self.sisa.split(b"\n")
        for b in baris:
            try:
                nilai = float(b.strip())
            except ValueError:
                continue
            self.jarak = nilai
            self.waktu_jarak = time.monotonic()

    def jarak_valid(self):
        if self.jarak is None or self.jarak < 0:
            return None
        if time.monotonic() - self.waktu_jarak > 1.0:
            return None
        return self.jarak

    def stop(self):
        try:
            self.ser.write(b"S\n")
            self.ser.flush()
        except serial.SerialException:
            pass

    def tutup(self):
        self.stop()
        self.ser.close()


def ke_pwm(v):
    if abs(v) < 0.02:
        return 0
    besar = PWM_MIN + abs(v) * (PWM_MAKS - PWM_MIN)
    return int(round(besar if v > 0 else -besar))


def hitung_motor(steering, throttle, putar):
    """steering -1 (kiri)..+1 (kanan), throttle -1..1, putar -1/0/+1."""
    if abs(throttle) > 0.01:
        belok = steering * GAIN_BELOK * abs(throttle)
        kiri, kanan = throttle + belok, throttle - belok
    elif putar:
        kiri, kanan = putar * GAIN_PUTAR, -putar * GAIN_PUTAR
    else:
        kiri = kanan = 0.0
    m = max(1.0, abs(kiri), abs(kanan))
    kiri, kanan = kiri / m, kanan / m
    if TUKAR_KIRI_KANAN:
        kiri, kanan = kanan, kiri
    return ke_pwm(kiri), ke_pwm(kanan)


# ---------------- PEREKAM ----------------
class Perekam:
    def __init__(self):
        self.aktif = False
        self.file = None
        self.writer = None
        self.folder = None
        self.n = 0

    def mulai(self):
        nama = f"sesi_{datetime.now():%Y%m%d_%H%M%S}"
        self.folder = FOLDER_DATASET / nama
        (self.folder / "images").mkdir(parents=True, exist_ok=True)
        self.file = open(self.folder / "labels.csv", "w", newline="")
        self.writer = csv.writer(self.file)
        self.writer.writerow(["filename", "timestamp", "steering", "throttle",
                              "pwm_kiri", "pwm_kanan", "jarak_cm"])
        self.n = 0
        self.aktif = True
        print(f"\n>>> REKAM MULAI: {self.folder}")

    def simpan(self, frame, steering, throttle, pwm_kiri, pwm_kanan, jarak):
        kecil = cv2.resize(frame, (SIMPAN_LEBAR, SIMPAN_TINGGI),
                           interpolation=cv2.INTER_AREA)
        nama = f"{self.n:06d}.jpg"
        cv2.imwrite(str(self.folder / "images" / nama), kecil,
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
        self.writer.writerow([nama, f"{time.time():.3f}", f"{steering:.3f}",
                              f"{throttle:.3f}", pwm_kiri, pwm_kanan,
                              "" if jarak is None else f"{jarak:.1f}"])
        self.n += 1
        if self.n % 20 == 0:
            self.file.flush()

    def berhenti(self):
        if not self.aktif:
            return
        self.aktif = False
        self.file.close()
        print(f"\n>>> REKAM BERHENTI: {self.n} foto di {self.folder}")


# ---------------- LIVE VIEW ----------------
status = {"steering": 0.0, "throttle": 0.0, "rec": False, "n": 0, "jarak": None}

HTML = b"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Robot</title>
<meta name="viewport" content="width=device-width, initial-scale=1"></head>
<body style="margin:0;background:#111;text-align:center">
<img src="/stream" style="width:100%;max-width:640px;image-rendering:pixelated">
</body></html>"""


def buat_handler(kamera):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path == "/":
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                self.wfile.write(HTML)
                return
            if self.path != "/stream":
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=frame")
            self.end_headers()
            try:
                while True:
                    frame, _ = kamera.ambil()
                    if frame is None:
                        time.sleep(0.1)
                        continue
                    img = frame.copy()
                    h, w = img.shape[:2]
                    # garis steering (hanya di live view, tidak ikut tersimpan)
                    x = int(w / 2 + status["steering"] * w / 2 * 0.9)
                    cv2.line(img, (w // 2, h - 5), (x, h - 40), (0, 255, 255), 3)
                    teks = f"S{status['steering']:+.2f} T{status['throttle']:+.2f}"
                    if status["jarak"] is not None:
                        teks += f" {status['jarak']:.0f}cm"
                    cv2.putText(img, teks, (5, 18), cv2.FONT_HERSHEY_SIMPLEX,
                                0.5, (255, 255, 255), 1, cv2.LINE_AA)
                    if status["rec"]:
                        cv2.circle(img, (w - 15, 15), 7, (0, 0, 255), -1)
                        cv2.putText(img, str(status["n"]), (w - 70, 20),
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
                    ok, buf = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 70])
                    if ok:
                        jpg = buf.tobytes()
                        self.wfile.write(b"--frame\r\nContent-Type: image/jpeg\r\n"
                                         b"Content-Length: " + str(len(jpg)).encode()
                                         + b"\r\n\r\n" + jpg + b"\r\n")
                    time.sleep(0.1)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def log_message(self, *args):
            pass
    return Handler


# ---------------- INPUT ----------------
def cari_input():
    hasil = []
    for path in list_devices():
        dev = InputDevice(path)
        caps = dev.capabilities()
        if (ecodes.KEY_A in caps.get(ecodes.EV_KEY, [])
                or ecodes.REL_X in caps.get(ecodes.EV_REL, [])):
            hasil.append(dev)
    return hasil


def bar(nilai, lebar=8):
    pos = int(round((nilai + 1) / 2 * (2 * lebar)))
    s = [" "] * (2 * lebar + 1)
    s[lebar] = "|"
    s[pos] = "#"
    return "[" + "".join(s) + "]"


# ---------------- PROGRAM UTAMA ----------------
def main():
    devs = cari_input()
    if not devs:
        raise SystemExit("Keyboard/mouse tidak ditemukan (cek grup 'input').")

    arduino = Arduino()
    kamera = Kamera()
    perekam = Perekam()

    server = None
    if PORT_STREAM:
        server = ThreadingHTTPServer(("0.0.0.0", PORT_STREAM), buat_handler(kamera))
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()

    sel = selectors.DefaultSelector()
    for d in devs:
        print(f"Input: {d.name}")
        try:
            d.grab()
        except OSError:
            pass
        sel.register(d, selectors.EVENT_READ)

    print(__doc__)
    if PORT_STREAM:
        print(f"Live view: http://IP_RASPI:{PORT_STREAM}\n")

    ditekan = set()
    steering, kecepatan = 0.0, KECEPATAN_AWAL
    cruise = False
    sumber_belok = "keyboard"
    keluar = False
    dt = 1.0 / HZ_KONTROL
    berikut = time.monotonic()
    waktu_rekam = 0.0
    id_tersimpan = -1

    try:
        while not keluar:
            # ----- baca keyboard & mouse -----
            sisa = max(0.0, berikut - time.monotonic())
            for key, _ in sel.select(timeout=sisa):
                try:
                    events = list(key.fileobj.read())
                except OSError:
                    continue
                for e in events:
                    if e.type == ecodes.EV_KEY:
                        if e.value == 1:
                            ditekan.add(e.code)
                            if e.code in (ecodes.KEY_Q, ecodes.KEY_ESC):
                                keluar = True
                            elif e.code in (ecodes.KEY_R, ecodes.BTN_LEFT):
                                if perekam.aktif:
                                    perekam.berhenti()
                                else:
                                    perekam.mulai()
                                    id_tersimpan = -1
                            elif e.code == ecodes.KEY_C:
                                cruise = not cruise
                            elif e.code == ecodes.KEY_SPACE:
                                steering, cruise = 0.0, False
                                arduino.kirim_motor(0, 0)
                                perekam.berhenti()
                            elif e.code == ecodes.BTN_RIGHT:
                                steering = 0.0
                            elif e.code in (ecodes.KEY_EQUAL, ecodes.KEY_KPPLUS):
                                kecepatan = batas(kecepatan + 0.1, 0.1, 1.0)
                            elif e.code in (ecodes.KEY_MINUS, ecodes.KEY_KPMINUS):
                                kecepatan = batas(kecepatan - 0.1, 0.1, 1.0)
                        elif e.value == 0:
                            ditekan.discard(e.code)
                    elif e.type == ecodes.EV_REL and e.code == ecodes.REL_X:
                        steering = batas(steering + e.value * SENS_MOUSE)
                        sumber_belok = "mouse"

            arduino.baca()

            now = time.monotonic()
            if now < berikut:
                continue
            berikut += dt
            if now - berikut > 0.5:
                berikut = now + dt

            # ----- steering -----
            kiri = ecodes.KEY_A in ditekan or ecodes.KEY_LEFT in ditekan
            kanan = ecodes.KEY_D in ditekan or ecodes.KEY_RIGHT in ditekan
            putar = 0
            if kiri and not kanan:
                steering = batas(steering - LAJU_BELOK * dt)
                sumber_belok, putar = "keyboard", -1
            elif kanan and not kiri:
                steering = batas(steering + LAJU_BELOK * dt)
                sumber_belok, putar = "keyboard", 1
            elif sumber_belok == "keyboard":
                if steering > 0:
                    steering = max(0.0, steering - LAJU_LURUS * dt)
                else:
                    steering = min(0.0, steering + LAJU_LURUS * dt)

            # ----- throttle -----
            maju = ecodes.KEY_W in ditekan or ecodes.KEY_UP in ditekan
            mundur = ecodes.KEY_S in ditekan or ecodes.KEY_DOWN in ditekan
            if mundur and not maju:
                throttle = -kecepatan
                cruise = False
            elif maju or cruise:
                throttle = kecepatan
            else:
                throttle = 0.0

            jarak = arduino.jarak_valid()
            halangan = (JARAK_STOP_CM > 0 and jarak is not None
                        and jarak < JARAK_STOP_CM and throttle > 0)
            if halangan:
                throttle = 0.0

            pwm_kiri, pwm_kanan = hitung_motor(steering, throttle, putar)
            arduino.kirim_motor(pwm_kiri, pwm_kanan)

            # ----- rekam -----
            if perekam.aktif and now - waktu_rekam >= 1.0 / HZ_REKAM:
                frame, fid = kamera.ambil()
                bergerak = throttle != 0.0
                if frame is not None and fid != id_tersimpan and (bergerak or SIMPAN_SAAT_DIAM):
                    perekam.simpan(frame, steering, throttle, pwm_kiri, pwm_kanan, jarak)
                    id_tersimpan = fid
                    waktu_rekam = now

            status.update(steering=steering, throttle=throttle, rec=perekam.aktif,
                          n=perekam.n, jarak=jarak)

            info = "REC %5d" % perekam.n if perekam.aktif else "         "
            extra = " HALANGAN!" if halangan else (" CRUISE" if cruise else "")
            jtxt = "  -- cm" if jarak is None else f"{jarak:4.0f} cm"
            print(f"\r{info} steer {steering:+.2f} {bar(steering)} thr {throttle:+.2f} "
                  f"L{pwm_kiri:+4d} R{pwm_kanan:+4d} {jtxt}{extra}      ",
                  end="", flush=True)
    except KeyboardInterrupt:
        pass
    finally:
        arduino.tutup()
        perekam.berhenti()
        for d in devs:
            try:
                d.ungrab()
            except OSError:
                pass
        if server:
            server.shutdown()
        kamera.tutup()
        print("\nSelesai. Motor dihentikan.")


if __name__ == "__main__":
    main()
