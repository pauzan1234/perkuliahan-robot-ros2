import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, String
import time


class ObstacleAvoidanceNode(Node):

    def __init__(self):
        super().__init__('obstacle_avoidance_node')

        # Parameter robot
        self.batas_jarak = 25.0

        self.durasi_mundur = 0.5
        self.durasi_belok = 0.6

        # Data sensor
        self.jarak = None
        self.waktu_sensor = None

        # State robot
        self.state = 'FORWARD'
        self.deadline = 0.0

        self.perintah_terakhir = None

        # Subscriber sensor
        self.distance_sub = self.create_subscription(
            Float32,
            '/ultrasonic/distance',
            self.distance_callback,
            10
        )

        # Publisher motor
        self.command_pub = self.create_publisher(
            String,
            '/motor_command',
            10
        )

        # Timer kontrol robot
        self.timer = self.create_timer(
            0.05,
            self.control_robot
        )

        self.get_logger().info(
            'Obstacle Avoidance Node aktif'
        )

    # =================================
    # MENERIMA DATA SENSOR
    # =================================

    def distance_callback(self, msg):

        self.jarak = msg.data
        self.waktu_sensor = time.monotonic()

    # =================================
    # MENGIRIM PERINTAH MOTOR
    # =================================

    def kirim_perintah(self, command):

        # Hindari mengirim perintah yang sama berulang kali
        if command == self.perintah_terakhir:
            return

        msg = String()
        msg.data = command

        self.command_pub.publish(msg)

        self.perintah_terakhir = command

        nama = {
            'F': 'MAJU',
            'B': 'MUNDUR',
            'R': 'BELOK KANAN',
            'L': 'BELOK KIRI',
            'S': 'BERHENTI'
        }

        self.get_logger().info(
            f'Keputusan ROS 2: {nama[command]}'
        )

    # =================================
    # ALGORITMA PENGHINDAR PENGHALANG
    # =================================

    def control_robot(self):

        now = time.monotonic()

        # Belum menerima data sensor
        if self.jarak is None:
            self.kirim_perintah('S')
            return

        # Data sensor sudah terlalu lama
        if (self.waktu_sensor is None or
                now - self.waktu_sensor > 1.0):

            self.get_logger().warning(
                'Data sensor timeout!'
            )

            self.kirim_perintah('S')
            return

        # Data sensor tidak valid
        if self.jarak < 0:
            self.kirim_perintah('S')
            return

        # =================================
        # STATE 1: MAJU
        # =================================

        if self.state == 'FORWARD':

            if self.jarak <= self.batas_jarak:

                self.state = 'REVERSE'

                self.deadline = (
                    now + self.durasi_mundur
                )

                self.kirim_perintah('S')

            else:

                self.kirim_perintah('F')

        # =================================
        # STATE 2: MUNDUR
        # =================================

        elif self.state == 'REVERSE':

            if now < self.deadline:

                self.kirim_perintah('B')

            else:

                self.state = 'TURN'

                self.deadline = (
                    now + self.durasi_belok
                )

                self.kirim_perintah('R')

        # =================================
        # STATE 3: BELOK KANAN
        # =================================

        elif self.state == 'TURN':

            if self.jarak > self.batas_jarak:

                # Kembali berjalan maju
                self.state = 'FORWARD'

                self.kirim_perintah('F')

            else:

                # Pastikan robot berbelok minimal
                # selama durasi yang ditentukan
                self.kirim_perintah('R')

                if now >= self.deadline:
                    self.deadline = now + self.durasi_belok


def main(args=None):

    rclpy.init(args=args)

    node = ObstacleAvoidanceNode()

    try:
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    finally:
        node.kirim_perintah('S')
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
