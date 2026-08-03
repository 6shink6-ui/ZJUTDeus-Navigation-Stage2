#!/usr/bin/env python3

import math

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


class MultiGoalNavigator(Node):
    """依次向 Nav2 发送多个 NavigateToPose 目标。"""

    def __init__(self) -> None:
        super().__init__('multi_goal_nav')

        self._client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose',
        )

        # x, y, yaw
        self._waypoints = [
            (2.4337594509124756, -3.7738020420074463, 0.0),
            (1.1203181743621826, 0.24658165872097015, 0.0),
            (-2.5039119720458984, 4.396397113800049, 0.0),
        ]

        self._current_index = 0
        self._waiting_message_printed = False
        self._start_timer = self.create_timer(
            0.5,
            self._try_start,
        )

        self.get_logger().info(
            f'已加载 {len(self._waypoints)} 个目标点'
        )

    def _try_start(self) -> None:
        if not self._client.server_is_ready():
            if not self._waiting_message_printed:
                self.get_logger().info(
                    '正在等待 Nav2 navigate_to_pose Action Server...'
                )
                self._waiting_message_printed = True
            return

        self._start_timer.cancel()
        self.get_logger().info('Nav2 已就绪，开始多目标导航')
        self._send_current_goal()

    @staticmethod
    def _yaw_to_quaternion(yaw: float) -> tuple[float, float]:
        """将二维偏航角转换为四元数的 z、w 分量。"""
        return math.sin(yaw / 2.0), math.cos(yaw / 2.0)

    def _send_current_goal(self) -> None:
        if self._current_index >= len(self._waypoints):
            self.get_logger().info('全部目标点导航完成')
            rclpy.shutdown()
            return

        x, y, yaw = self._waypoints[self._current_index]
        quaternion_z, quaternion_w = self._yaw_to_quaternion(yaw)

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.position.z = 0.0

        goal.pose.pose.orientation.x = 0.0
        goal.pose.pose.orientation.y = 0.0
        goal.pose.pose.orientation.z = quaternion_z
        goal.pose.pose.orientation.w = quaternion_w

        number = self._current_index + 1
        total = len(self._waypoints)

        self.get_logger().info(
            f'发送目标点 {number}/{total}：'
            f'x={x:.3f}, y={y:.3f}, yaw={yaw:.3f}'
        )

        future = self._client.send_goal_async(goal)
        future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future) -> None:
        try:
            goal_handle = future.result()
        except Exception as exc:
            self.get_logger().error(f'目标发送异常：{exc}')
            rclpy.shutdown()
            return

        if not goal_handle.accepted:
            self.get_logger().error(
                f'目标点 {self._current_index + 1} 被 Nav2 拒绝'
            )
            rclpy.shutdown()
            return

        self.get_logger().info(
            f'目标点 {self._current_index + 1} 已被接受'
        )

        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._result_callback)

    def _result_callback(self, future) -> None:
        try:
            result = future.result()
        except Exception as exc:
            self.get_logger().error(f'导航结果异常：{exc}')
            rclpy.shutdown()
            return

        number = self._current_index + 1

        if result.status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info(f'目标点 {number} 到达成功')
            self._current_index += 1
            self._send_current_goal()
            return

        status_names = {
            GoalStatus.STATUS_ABORTED: 'ABORTED',
            GoalStatus.STATUS_CANCELED: 'CANCELED',
            GoalStatus.STATUS_UNKNOWN: 'UNKNOWN',
        }

        status_name = status_names.get(
            result.status,
            str(result.status),
        )

        self.get_logger().error(
            f'目标点 {number} 导航失败，状态：{status_name}'
        )
        rclpy.shutdown()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = MultiGoalNavigator()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户终止多目标导航')
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
