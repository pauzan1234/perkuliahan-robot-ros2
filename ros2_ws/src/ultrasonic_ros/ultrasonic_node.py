
import rclpy
from rclpy.node import Node
from std_msgs.msg import Float32, String
import serial
import time


class UltrasonicNode(Node):

    def __init__(self):
        super().__init__('ultrasonic_node')

        # Koneksi Arduino
        self.port = '/dev/ttyUSB0'
        self.baudrate = 9600

        self.ser = serial.Serial(
            self.port,
            self.baudrate,
            timeout=0.02
        )

        time.sleep(2)

        self.get_logger().info(
            'Arduino berhasil terhubung'
        )

        # Publisher sensor
        self.distance_pub = self.create_publisher(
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

        self.get_logger().info(
            'Subscriber /motor_command berhasil dibuat'
        )

        # Timer membaca sensor
        self.timer = self.create_timer(
            0.02,
            self.read_sensor
        )

    # BACA SENSOR
    def read_sensor(self):

        try:

            if self.ser.in_waiting > 0:

                data = self.ser.readline().decode(
                    'utf-8',
                    errors='ignore'
                ).strip()

                if data:

                    distance = float(data)

                    msg = Float32()
                    msg.data = distance

                    self.distance_pub.publish(msg)

        except ValueError:
            pass

        except serial.SerialException as e:
            self.get_logger().error(str(e))

    # KIRIM PERINTAH MOTOR
    def send_motor_command(self, msg):

        command = msg.data.strip().upper()

        if command not in ['F', 'B', 'L', 'R', 'S']:
            return

        try:

            self.ser.write(
                (command + '\n').encode('utf-8')
            )

            self.get_logger().info(
                f'Perintah motor: {command}'
            )

        except serial.SerialException as e:
            self.get_logger().error(str(e))

    def destroy_node(self):

        if hasattr(self, 'ser') and self.ser.is_open:

            self.ser.write(b'S\n')
            self.ser.close()

        super().destroy_node()


def main(args=None):

    rclpy.init(args=args)

    node = None

    try:

        node = UltrasonicNode()
        rclpy.spin(node)

    except KeyboardInterrupt:
        pass

    except serial.SerialException as e:
        print(f'Error serial: {e}')

    finally:

        if node is not None:
            node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
