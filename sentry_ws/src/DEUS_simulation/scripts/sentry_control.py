#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from rclpy.parameter import Parameter
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint
import sys, select, termios, tty

msg = """
-----------------------------------------
底盘控制:   w/s (前后)  a/d (左右旋转)  q/e (左右平移)
云台控制:   j (左转)    l (右转)        k (归正)
其他:       space (刹车)  CTRL-C (退出)
-----------------------------------------
"""

class MultiControl(Node):
    def __init__(self):
        #super().__init__('sentry_control')
        super().__init__('sentry_control', parameter_overrides=[
            Parameter('use_sim_time', Parameter.Type.BOOL, True)
        ])
        self.cmd_pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.gimbal_pub = self.create_publisher(JointTrajectory, '/set_gimbal_angle', 10)
        self.gimbal_angle = 0.0
        self.settings = termios.tcgetattr(sys.stdin)

    def get_key(self):
        tty.setraw(sys.stdin.fileno())
        rlist, _, _ = select.select([sys.stdin], [], [], 0.1)
        key = sys.stdin.read(1) if rlist else ''
        termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.settings)
        return key

    def send_gimbal(self, angle):
        """发送云台角度命令到指定角度"""
        self.gimbal_angle = angle
        # 创建关节轨迹消息
        traj = JointTrajectory()
        traj.header.stamp = self.get_clock().now().to_msg()
        traj.header.frame_id = 'base_footprint'
        traj.joint_names = ['base_gimbal_joint']
        p = JointTrajectoryPoint()
        p.positions = [float(self.gimbal_angle)]
        p.time_from_start.sec = 0
        p.time_from_start.nanosec = 200000000 # 0.1秒
        traj.points.append(p)
        self.gimbal_pub.publish(traj)

    def run(self):
        print(msg)
        try:
            while True:
                key = self.get_key()
                twist = Twist()

                # 底盘逻辑
                if key == 'w': twist.linear.x = 0.5
                elif key == 's': twist.linear.x = -0.5
                elif key == 'a': twist.angular.z = 1.0
                elif key == 'd': twist.angular.z = -1.0
                elif key == 'q': twist.linear.y = 0.5
                elif key == 'e': twist.linear.y = -0.5

                # 云台逻辑
                elif key == 'j': self.send_gimbal(self.gimbal_angle + 0.2)
                elif key == 'l': self.send_gimbal(self.gimbal_angle - 0.2)
                elif key == 'k': self.send_gimbal(0.0)

                elif key == ' ': twist = Twist() # 刹车
                elif key == '\x03': break

                self.cmd_pub.publish(twist)
        finally:
            self.cmd_pub.publish(Twist())

def main():
    rclpy.init()
    MultiControl().run()
    rclpy.shutdown()

if __name__ == '__main__':
    main()