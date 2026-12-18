# Proyek Robot ROS 2 & Arduino

Repositori ini berisi kode program ROS 2 pada Raspberry Pi dan firmware mikrokontroler Arduino untuk pembacaan sensor ultrasonik.

## Struktur Folder
- `ros2_ws/` : Workspace ROS 2 (termasuk node `ultrasonic_ros`).
- `arduino_code/` : Kode program (`.ino`) untuk Arduino.

## Cara Menjalankan
1. Upload kode di dalam folder `arduino_code/` ke board Arduino menggunakan Arduino IDE.
2. Pada Raspberry Pi, masuk ke folder workspace dan lakukan build:
   ```bash
   cd ~/ros2_ws
   colcon build
   source install/setup.bash
   ```
3. Jalankan node ROS 2:
   ```bash
   ros2 run ultrasonic_ros ultrasonic_node
   ```
