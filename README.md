# Proyek Robot ROS 2 & Arduino

Repositori ini berisi kode program ROS 2 pada Raspberry Pi dan firmware mikrokontroler Arduino untuk pembacaan sensor ultrasonik.

## Struktur Folder

- `ros2_ws/` : Workspace ROS 2 (termasuk node `ultrasonic_ros`).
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
