# Proyek Robot ROS2 & Arduino

Repositori ini berisi kode program ROS2 pada Raspberry Pi dan firmware mikrokontroler Arduino untuk pembacaan sensor ultrasonik, dan input dari kamera pi

## Struktur Folder

- `ros2_ws/` : Workspace ROS2 (termasuk node `ultrasonic_ros`).
- `arduino_code/` : Kode program (`.ino`) untuk Arduino.

## Cara copy file dari ubuntu server ke laptop via SSH

ingin copy ultrasonic_node.py, jangan lupa sesuaikan ip_address raspinya dengan IP_Address raspi anda. ketikkan:

```bash
   PS C:\Users\Asus> scp raspi@10.104.62.179:/home/raspi/ros2_ws/src/ultrasonic_ros/ultrasonic_ros/ultrasonic_node.py .
```

## Cara copy semua folder dan file di dalam folder ros2_ws ke laptop via SSH

ketikkan sintaks berikut ini:

```bash
   scp -r raspi@10.104.62.179:/home/raspi/ros2_ws .
```

## Cara Menjalankan robot penghindar penghalang

1. Upload kode di dalam folder `arduino_code/avoider_ros2` ke board Arduino menggunakan Arduino IDE.
2. Pada Raspberry Pi, masuk ke folder workspace Bernama ros2_ws dan lakukan build:

   ```bash
      cd ~/ros2_ws

      source /opt/ros/humble/setup.bash

      colcon build --packages-select ultrasonic_ros
   ```

3. Jalankan node ROS 2:
   Jalankan komunikasi dengan Arduino

   ```bash
      source /opt/ros/humble/setup.bash
      source ~/ros2_ws/install/setup.bash

      ros2 run ultrasonic_ros ultrasonic_node
   ```

   jalankan node pengambil keputusan:

   ```bash
      source /opt/ros/humble/setup.bash
      source ~/ros2_ws/install/setup.bash

      ros2 run ultrasonic_ros obstacle_avoidance_node
   ```

## Cara pakai kamera pi

1. buka file konfigurasi boot

```bash
   sudo nano /boot/firmware/config.txt
```

Tambahkan baris ini di paling bawah. Kalau ada baris camera_auto_detect=1, beri tanda # di depannya supaya tidak aktif.

```bash
   start_x=1
   gpu_mem=128
```

2. Lalu instal paket yang dibutuhkan, aktifkan driver setiap boot, dan restart:

```bash
   sudo apt update
   sudo apt install -y ffmpeg v4l-utils libraspberrypi-bin python3-opencv
   echo bcm2835-v4l2 | sudo tee /etc/modules-load.d/bcm2835-v4l2.conf
   sudo usermod -aG video $USER
   sudo reboot
```

3. Setelah restart, cek apakah kamera terdeteksi:

```bash
   vcgencmd get_camera      # harus muncul: supported=1 detected=1
   v4l2-ctl --list-devices  # harus ada /dev/video0
```

4. Install ffmpeg

```bash
   sudo apt update
   sudo apt install -y ffmpeg v4l-utils
```

5. Merekam dengan record_video.sh
   Skrip ini memakai encoder H.264 bawaan GPU Pi, jadi CPU 3B+ tidak terbebani dan resolusi 1080p tetap lancar.

```bash
cat > ~/record_video.sh << 'EOF'
#!/usr/bin/env bash
# Rekam video dari Pi Camera (Ubuntu 22.04, Raspberry Pi 3B+)
# Pakai: ./record_video.sh [durasi] [lebar] [tinggi] [fps]
set -euo pipefail

DURASI="${1:-10}"
LEBAR="${2:-1280}"
TINGGI="${3:-720}"
FPS="${4:-30}"
BITRATE="${BITRATE:-8000000}"
DEVICE="${DEVICE:-/dev/video0}"
OUTDIR="${OUTDIR:-$HOME/Videos}"

mkdir -p "$OUTDIR"
OUTFILE="$OUTDIR/video_$(date +%Y%m%d_%H%M%S).mp4"

if [ ! -e "$DEVICE" ]; then
    echo "Device $DEVICE belum ada, memuat driver bcm2835-v4l2..."
    sudo modprobe bcm2835-v4l2
    sleep 1
fi

if [ ! -e "$DEVICE" ]; then
    echo "ERROR: $DEVICE tidak ditemukan. Cek kabel kamera dan config.txt."
    exit 1
fi

v4l2-ctl -d "$DEVICE" -c video_bitrate="$BITRATE" >/dev/null 2>&1 || true

echo "Merekam ${DURASI} detik, ${LEBAR}x${TINGGI} @ ${FPS} fps -> $OUTFILE"
echo "Tekan Ctrl+C untuk berhenti lebih awal."

ffmpeg -hide_banner -loglevel warning -stats \
    -f v4l2 -input_format h264 \
    -video_size "${LEBAR}x${TINGGI}" -framerate "$FPS" \
    -i "$DEVICE" \
    -c:v copy -t "$DURASI" -movflags +faststart \
    "$OUTFILE"

echo "Selesai: $OUTFILE"
EOF
chmod +x ~/record_video.sh
```

setelah itu, jalankan:

```bash
cd ~
./record_video.sh
```

6. Copy video ke laptop

   Buka windows powershell, ketikkan:

```bash
scp raspi@10.104.62.179:~/Videos/video_20261220_205654.mp4 $HOME\Downloads\
```

7. Mengambil satu foto

```bash
v4l2-ctl --set-fmt-video=width=1920,height=1080,pixelformat=JPEG \
  --stream-mmap --stream-skip=10 --stream-count=1 --stream-to=foto.jpg
```

lalu copy hasilnya, buka windows powershell, ketikkan:

```bash
scp raspi@10.104.62.179:~/foto.jpg $HOME\Downloads\
```

## Stream video pada browser

1. Install opencv
   pada terminal, ketikkan:

   ```bash
   sudo apt install -y python3-opencv
   ```

2. Lalu copas ini di terminal PI

   ```bash

      cat > ~/stream.py <<'EOF'
      #!/usr/bin/env python3

      import argparse
      import threading
      import time
      from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

      import cv2

      HTML = b"""<!DOCTYPE html>
      <html>
      <head>
      <meta charset="utf-8">
      <title>Pi Camera Live</title>
      <meta name="viewport" content="width=device-width, initial-scale=1">
      </head>
      <body style="margin:0;background:#111;color:#ccc;
      font-family:sans-serif;text-align:center">
      <h3>Raspberry Pi Camera Live</h3>
      <p><a style="color:#8cf" href="/snapshot.jpg" download>
      Simpan Foto</a></p>
      <img src="/stream" style="max-width:100%;height:auto">
      </body>
      </html>"""


      class Kamera:

         def __init__(self, idx, lebar, tinggi, fps, kualitas):

            self.cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)

            if not self.cap.isOpened():
                  raise SystemExit("ERROR: Kamera tidak bisa dibuka")

            self.cap.set(
                  cv2.CAP_PROP_FOURCC,
                  cv2.VideoWriter_fourcc(*"MJPG")
            )

            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, lebar)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, tinggi)
            self.cap.set(cv2.CAP_PROP_FPS, fps)

            self.param = [cv2.IMWRITE_JPEG_QUALITY, kualitas]
            self.jpeg = None
            self.cond = threading.Condition()

            threading.Thread(
                  target=self._loop,
                  daemon=True
            ).start()

         def _loop(self):

            while True:

                  ok, frame = self.cap.read()

                  if not ok:
                     time.sleep(0.1)
                     continue

                  ok, buf = cv2.imencode(".jpg", frame, self.param)

                  if not ok:
                     continue

                  with self.cond:
                     self.jpeg = buf.tobytes()
                     self.cond.notify_all()

         def tunggu_frame(self):

            with self.cond:
                  self.cond.wait(timeout=2)
                  return self.jpeg


      kamera = None


      class Handler(BaseHTTPRequestHandler):

         def _kirim(self, tipe, isi):

            self.send_response(200)
            self.send_header("Content-Type", tipe)
            self.send_header("Content-Length", str(len(isi)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(isi)

         def do_GET(self):

            if self.path == "/":

                  self._kirim("text/html; charset=utf-8", HTML)

            elif self.path == "/snapshot.jpg":

                  jpg = kamera.jpeg or kamera.tunggu_frame()

                  if jpg:
                     self._kirim("image/jpeg", jpg)
                  else:
                     self.send_error(503, "Belum ada frame")

            elif self.path == "/stream":

                  self.send_response(200)
                  self.send_header("Cache-Control", "no-cache")
                  self.send_header(
                     "Content-Type",
                     "multipart/x-mixed-replace; boundary=frame"
                  )
                  self.end_headers()

                  try:

                     while True:

                        jpg = kamera.tunggu_frame()

                        if jpg is None:
                              continue

                        self.wfile.write(
                              b"--frame\r\nContent-Type: image/jpeg\r\n"
                              b"Content-Length: "
                              + str(len(jpg)).encode()
                              + b"\r\n\r\n"
                              + jpg
                              + b"\r\n"
                        )

                  except (BrokenPipeError, ConnectionResetError):
                     pass

            else:
                  self.send_error(404)

         def log_message(self, *args):
            pass


      def main():

         global kamera

         p = argparse.ArgumentParser()

         p.add_argument("-W", "--lebar", type=int, default=640)
         p.add_argument("-H", "--tinggi", type=int, default=480)
         p.add_argument("-f", "--fps", type=int, default=20)
         p.add_argument("-q", "--kualitas", type=int, default=70)
         p.add_argument("-p", "--port", type=int, default=8000)

         args = p.parse_args()

         kamera = Kamera(
            0,
            args.lebar,
            args.tinggi,
            args.fps,
            args.kualitas
         )

         server = ThreadingHTTPServer(
            ("0.0.0.0", args.port),
            Handler
         )

         server.daemon_threads = True

         print(
            f"Stream jalan. Buka di browser: "
            f"http://IP_RASPI:{args.port}"
         )

         print("Ctrl+C untuk berhenti.")

         try:
            server.serve_forever()

         except KeyboardInterrupt:
            print("\nBerhenti.")

         finally:
            server.server_close()
            kamera.cap.release()


      if __name__ == "__main__":
         main()
   EOF

   ```

3. Jalankan di terminal

   ```bash
   python3 ~/stream.py
   ```

   file stream.py sudah tersimpan, jadi kalau mau menjalankan lagi cukup ketikkan langkah no.3

4. Buka IP berikut di browser

   ```bash
   http://10.104.62.179:8000
   ```

# Instalasi wireless keyboard

1. Di terminal raspberry, ketikkan:

   ```bash
   ls /dev/input/
   ```

   Sekarang harus muncul beberapa eventX. Kalau tadi belum dilakukan, instal library dan beri izin akses:

   ```bash
   sudo apt install -y python3-evdev
   sudo usermod -aG input $USER
   ```

   Setelah menjalankan usermod, logout lalu login SSH lagi.

2. buat skrip untuk tes apakah keyboard dapat menggerakkan robot atau tidak

   Skrip ini membaca keyboard dan mouse, lalu menampilkan nilai steering dan throttle seperti yang nanti akan disimpan ke dataset. Tempel seluruh blok ini ke terminal Pi:

   ```bash
   cat > ~/kontrol_test.py << 'EOF'
   #!/usr/bin/env python3
   """Tes kendali robot pakai keyboard + mouse wireless (dongle USB di Pi).

   Kontrol:
   W / panah atas    : maju (selama ditahan)
   S / panah bawah   : mundur (selama ditahan)
   A / D, panah kiri/kanan : belok (kembali lurus otomatis saat dilepas)
   Geser mouse kiri/kanan  : belok halus (tetap di posisi, klik kanan = lurus)
   + / -             : naikkan / turunkan kecepatan
   R / klik kiri     : mulai / berhenti REC (di skrip ini hanya tampilan)
   Spasi             : STOP darurat
   Q / Esc           : keluar
   """
   import selectors
   import time

   from evdev import InputDevice, ecodes, list_devices

   HZ = 20                 # update 20x per detik
   LAJU_BELOK = 2.0        # kecepatan perubahan steering keyboard (per detik)
   LAJU_LURUS = 3.0        # kecepatan kembali lurus saat tombol dilepas
   SENS_MOUSE = 0.004      # sensitivitas mouse (steering per piksel)


   def cari_perangkat():
      hasil = []
      for path in list_devices():
         dev = InputDevice(path)
         caps = dev.capabilities()
         keys = caps.get(ecodes.EV_KEY, [])
         rels = caps.get(ecodes.EV_REL, [])
         if ecodes.KEY_A in keys or ecodes.REL_X in rels:
               hasil.append(dev)
      return hasil


   def batas(x, lo=-1.0, hi=1.0):
      return max(lo, min(hi, x))


   def bar(nilai, lebar=10):
      pos = int(round((nilai + 1) / 2 * (2 * lebar)))
      s = [" "] * (2 * lebar + 1)
      s[lebar] = "|"
      s[pos] = "#"
      return "[" + "".join(s) + "]"


   def main():
      devs = cari_perangkat()
      if not devs:
         raise SystemExit("Keyboard/mouse tidak ditemukan. Cek: ls /dev/input/ "
                           "(dan pastikan user ada di grup 'input')")

      sel = selectors.DefaultSelector()
      for d in devs:
         print(f"Dipakai: {d.name} ({d.path})")
         try:
               d.grab()        # supaya ketikan tidak masuk ke console Pi
         except OSError:
               pass
         sel.register(d, selectors.EVENT_READ)

      print(__doc__)
      ditekan = set()
      steering = 0.0
      kecepatan = 0.5
      rec = False
      sumber_belok = "keyboard"
      keluar = False
      dt = 1.0 / HZ
      berikut = time.monotonic()

      try:
         while not keluar:
               sisa = max(0.0, berikut - time.monotonic())
               for key, _ in sel.select(timeout=sisa):
                  for e in key.fileobj.read():
                     if e.type == ecodes.EV_KEY:
                           if e.value == 1:
                              ditekan.add(e.code)
                              if e.code in (ecodes.KEY_Q, ecodes.KEY_ESC):
                                 keluar = True
                              elif e.code in (ecodes.KEY_R, ecodes.BTN_LEFT):
                                 rec = not rec
                              elif e.code == ecodes.KEY_SPACE:
                                 steering, rec = 0.0, False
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

               now = time.monotonic()
               if now < berikut:
                  continue
               berikut += dt
               if now - berikut > 0.5:
                  berikut = now + dt

               kiri = ecodes.KEY_A in ditekan or ecodes.KEY_LEFT in ditekan
               kanan = ecodes.KEY_D in ditekan or ecodes.KEY_RIGHT in ditekan
               if kiri and not kanan:
                  steering = batas(steering - LAJU_BELOK * dt)
                  sumber_belok = "keyboard"
               elif kanan and not kiri:
                  steering = batas(steering + LAJU_BELOK * dt)
                  sumber_belok = "keyboard"
               elif sumber_belok == "keyboard":
                  if steering > 0:
                     steering = max(0.0, steering - LAJU_LURUS * dt)
                  else:
                     steering = min(0.0, steering + LAJU_LURUS * dt)

               maju = ecodes.KEY_W in ditekan or ecodes.KEY_UP in ditekan
               mundur = ecodes.KEY_S in ditekan or ecodes.KEY_DOWN in ditekan
               if ecodes.KEY_SPACE in ditekan:
                  throttle = 0.0
               elif maju and not mundur:
                  throttle = kecepatan
               elif mundur and not maju:
                  throttle = -kecepatan
               else:
                  throttle = 0.0

               status = "REC ●" if rec else "     "
               print(f"\r{status} steer {steering:+.2f} {bar(steering)} "
                     f"throttle {throttle:+.2f}  (maks {kecepatan:.1f}) ",
                     end="", flush=True)
      except KeyboardInterrupt:
         pass
      finally:
         for d in devs:
               try:
                  d.ungrab()
               except OSError:
                  pass
         print("\nSelesai.")


   if __name__ == "__main__":
      main()
   EOF
   ```

3. Jalankan via SSH

   ```bash
   python3 ~/kontrol_test.py
   ```

# Ambil dataset

1. Upload kode bernama `bash robot_dataset.ino` ke arduino
2. buat file bernama `bash rekam_dataset.py` di dalam folder Home di raspberry
3. isi dengan kode yang ada di dalam folder ambil_dataset/rekam_dataset.py
4. persiapan di raspberry, cukup lakukan sekali:

   ```bash
   sudo apt install -y python3-serial python3-opencv python3-evdev
   sudo usermod -aG dialout,input $USER
   ```

   Setelah itu logout lalu login SSH lagi.

5. Lakukan perekaman dataset:

   ```bash
   python3 ~/rekam_dataset.py
   ```

   Keterangan:
   W = maju
   S = Mundur
   A = belok kiri
   D = belok kanan
   R = mulai rekam
   R = stop rekam
   Spasi = Stop robot
   C = robot lurus jalan terus
   Q = Keluar

6. Dataset yang diperoleh bentuknya seperti ini:
   ```bash
   ~/dataset/sesi_20261221_204500/
    images/000000.jpg, 000001.jpg, ...
    labels.csv  -> filename, timestamp, steering, throttle, pwm_kiri, pwm_kanan, jarak_cm
   ```
7. Copas hasilnya ke laptop/komputer:
   ```bash
   scp -r raspi@10.104.62.179:~/dataset $HOME\Downloads\
   ```
