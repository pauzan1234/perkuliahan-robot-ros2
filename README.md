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

## Cara Menjalankan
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
