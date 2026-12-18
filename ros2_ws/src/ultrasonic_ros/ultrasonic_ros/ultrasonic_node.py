import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, String
import serial


class UltrasonicNode(Node):

    def __init__(self):
        super().__init__('ultrasonic_node')

        # Konfigurasi USB Serial Arduino
        self.port = '/dev/ttyUSB0'
        self.baudrate = 9600

        try:
            self.ser = serial.Serial(
                self.port,
                self.baudrate,
                timeout=0.1
            )

            self.get_logger().info(
                f'Arduino terhubung pada {self.port}'
            )

        except serial.SerialException as e:
            self.get_logger().error(
                f'Gagal membuka serial: {e}'
            )
            raise

        # Publisher ROS 2
        self.publisher = self.create_publisher(
            Float32,
            '/ultrasonic/distance',
            10
        )

        # Subscriber perintah motor
        self.command_sub = self.create_subscription(
            String,
            '/motor_command',
            self.send_motor_command,
            10
        )

        # Timer membaca data serial
        self.timer = self.create_timer(
            0.05,
            self.read_sensor
        )

        self.get_logger().info(
            'Ultrasonic ROS 2 Node aktif'
        )

    def read_sensor(self):

        try:
            if self.ser.in_waiting > 0:

                data = self.ser.readline().decode(
                    'utf-8'
                ).strip()

                if data:

                    distance = float(data)

                    # Abaikan data tidak valid
                    if distance < 0:
                        return

                    # Membuat pesan ROS 2
                    msg = Float32()
                    msg.data = distance

                    # Publish data
                    self.publisher.publish(msg)

                    self.get_logger().info(
                        f'Jarak objek: {distance:.1f} cm'
                    )

        except ValueError:
            self.get_logger().warning(
                'Data serial bukan angka'
            )

        except serial.SerialException as e:
            self.get_logger().error(
                f'Kesalahan komunikasi serial: {e}'
            )

    def send_motor_command(self, msg):
        command = msg.data.strip().upper()

        if command not in ['F', 'B', 'L', 'R', 'S']:
            return

        try:
            self.ser.write((command + '\n').encode('utf-8'))

            self.get_logger().info(
                f'Perintah motor dikirim: {command}'
            )

        except serial.SerialException as e:
            self.get_logger().error(
                f'Gagal mengirim perintah motor: {e}'
            )


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:
        node = UltrasonicNode()
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    except serial.SerialException:
        pass

    finally:
        if node is not None:
            node.ser.close()
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
