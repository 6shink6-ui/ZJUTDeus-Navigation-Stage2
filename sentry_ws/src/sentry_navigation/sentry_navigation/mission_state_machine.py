#!/usr/bin/env python3

import math
from enum import Enum, auto

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node


class MissionState(Enum):
    WAITING_FOR_NAV2 = auto()
    READY_TO_SEND = auto()
    SENDING_GOAL = auto()
    NAVIGATING = auto()
    RETRY_WAIT = auto()
    FINISHED = auto()


class MissionStateMachine(Node):
    """带超时、重试、跳过和统计功能的多目标导航状态机。"""

    def __init__(self) -> None:
        super().__init__('mission_state_machine')

        self.declare_parameter('max_retries', 1)
        self.declare_parameter('goal_timeout_sec', 120.0)
        self.declare_parameter('retry_wait_sec', 3.0)

        self.max_retries = int(
            self.get_parameter('max_retries').value
        )
        self.goal_timeout_sec = float(
            self.get_parameter('goal_timeout_sec').value
        )
        self.retry_wait_sec = float(
            self.get_parameter('retry_wait_sec').value
        )

        # x, y, yaw
        self.waypoints = [
            (2.4337594509124756, -3.7738020420074463, 0.0),
            (1.1203181743621826, 0.24658165872097015, 0.0),
            (-2.5039119720458984, 4.396397113800049, 0.0),
        ]

        self.client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose',
        )

        self.state = MissionState.WAITING_FOR_NAV2
        self.current_index = 0
        self.current_retry = 0

        self.success_count = 0
        self.skipped_count = 0

        self.goal_handle = None
        self.goal_start_time = None
        self.retry_start_time = None
        self.cancel_requested = False
        self.shutdown_requested = False

        self.timer = self.create_timer(0.5, self.tick)

        self.get_logger().info('任务状态机启动')
        self.get_logger().info(
            f'目标点数量：{len(self.waypoints)}，'
            f'最大重试次数：{self.max_retries}，'
            f'单目标超时：{self.goal_timeout_sec:.1f} 秒'
        )

    def tick(self) -> None:
        if self.shutdown_requested:
            return

        if self.state == MissionState.WAITING_FOR_NAV2:
            self.wait_for_nav2()
            return

        if self.state == MissionState.READY_TO_SEND:
            self.send_current_goal()
            return

        if self.state == MissionState.NAVIGATING:
            self.check_goal_timeout()
            return

        if self.state == MissionState.RETRY_WAIT:
            self.check_retry_wait()
            return

    def wait_for_nav2(self) -> None:
        if not self.client.server_is_ready():
            self.get_logger().info(
                '状态：WAITING_FOR_NAV2，等待导航服务器...',
                throttle_duration_sec=5.0,
            )
            return

        self.get_logger().info(
            '状态转换：WAITING_FOR_NAV2 → READY_TO_SEND'
        )
        self.state = MissionState.READY_TO_SEND

    @staticmethod
    def yaw_to_quaternion(yaw: float) -> tuple[float, float]:
        return math.sin(yaw / 2.0), math.cos(yaw / 2.0)

    def send_current_goal(self) -> None:
        if self.current_index >= len(self.waypoints):
            self.finish_mission()
            return

        x, y, yaw = self.waypoints[self.current_index]
        qz, qw = self.yaw_to_quaternion(yaw)

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = self.get_clock().now().to_msg()

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.position.z = 0.0

        goal.pose.pose.orientation.z = qz
        goal.pose.pose.orientation.w = qw

        number = self.current_index + 1
        attempt = self.current_retry + 1

        self.get_logger().info(
            f'状态：SENDING_GOAL，发送目标点 {number}/'
            f'{len(self.waypoints)}，第 {attempt} 次尝试：'
            f'x={x:.3f}, y={y:.3f}'
        )

        self.state = MissionState.SENDING_GOAL
        future = self.client.send_goal_async(
            goal,
            feedback_callback=self.feedback_callback,
        )
        future.add_done_callback(self.goal_response_callback)

    def goal_response_callback(self, future) -> None:
        try:
            self.goal_handle = future.result()
        except Exception as exc:
            self.get_logger().error(f'发送目标异常：{exc}')
            self.handle_goal_failure('发送异常')
            return

        if not self.goal_handle.accepted:
            self.get_logger().error('目标被 Nav2 拒绝')
            self.handle_goal_failure('目标被拒绝')
            return

        self.cancel_requested = False
        self.goal_start_time = self.get_clock().now()
        self.state = MissionState.NAVIGATING

        self.get_logger().info(
            f'目标点 {self.current_index + 1} 已接受，'
            '状态转换：SENDING_GOAL → NAVIGATING'
        )

        result_future = self.goal_handle.get_result_async()
        result_future.add_done_callback(self.result_callback)

    def feedback_callback(self, feedback_msg) -> None:
        feedback = feedback_msg.feedback
        distance = feedback.distance_remaining

        self.get_logger().info(
            f'目标点 {self.current_index + 1} '
            f'剩余距离：{distance:.2f} m',
            throttle_duration_sec=5.0,
        )

    def check_goal_timeout(self) -> None:
        if self.goal_start_time is None or self.cancel_requested:
            return

        elapsed = (
            self.get_clock().now() - self.goal_start_time
        ).nanoseconds / 1e9

        if elapsed <= self.goal_timeout_sec:
            return

        self.cancel_requested = True
        self.get_logger().warning(
            f'目标点 {self.current_index + 1} '
            f'超过 {self.goal_timeout_sec:.1f} 秒，取消当前导航'
        )

        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()

    def result_callback(self, future) -> None:
        try:
            wrapped_result = future.result()
        except Exception as exc:
            self.get_logger().error(f'获取导航结果异常：{exc}')
            self.handle_goal_failure('结果异常')
            return

        status = wrapped_result.status
        number = self.current_index + 1

        if status == GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().info(
                f'目标点 {number} 到达成功'
            )

            self.success_count += 1
            self.current_index += 1
            self.current_retry = 0
            self.prepare_next_goal()
            return

        status_names = {
            GoalStatus.STATUS_ABORTED: 'ABORTED',
            GoalStatus.STATUS_CANCELED: 'CANCELED',
            GoalStatus.STATUS_UNKNOWN: 'UNKNOWN',
        }

        status_name = status_names.get(status, str(status))
        self.get_logger().warning(
            f'目标点 {number} 导航未成功，状态：{status_name}'
        )
        self.handle_goal_failure(status_name)

    def handle_goal_failure(self, reason: str) -> None:
        number = self.current_index + 1

        if self.current_retry < self.max_retries:
            self.current_retry += 1
            self.get_logger().warning(
                f'目标点 {number} 失败：{reason}。'
                f'{self.retry_wait_sec:.1f} 秒后进行第 '
                f'{self.current_retry + 1} 次尝试'
            )
        else:
            self.skipped_count += 1
            self.get_logger().error(
                f'目标点 {number} 已达到最大重试次数，'
                '跳过该目标'
            )
            self.current_index += 1
            self.current_retry = 0

        self.prepare_next_goal()

    def prepare_next_goal(self) -> None:
        self.goal_handle = None
        self.goal_start_time = None
        self.cancel_requested = False
        self.retry_start_time = self.get_clock().now()
        self.state = MissionState.RETRY_WAIT

        self.get_logger().info(
            '状态转换：NAVIGATING → RETRY_WAIT'
        )

    def check_retry_wait(self) -> None:
        if self.retry_start_time is None:
            return

        elapsed = (
            self.get_clock().now() - self.retry_start_time
        ).nanoseconds / 1e9

        if elapsed < self.retry_wait_sec:
            return

        self.state = MissionState.READY_TO_SEND
        self.get_logger().info(
            '状态转换：RETRY_WAIT → READY_TO_SEND'
        )

    def finish_mission(self) -> None:
        self.state = MissionState.FINISHED
        self.shutdown_requested = True

        total = len(self.waypoints)

        self.get_logger().info('========== 任务结束 ==========')
        self.get_logger().info(f'总目标点：{total}')
        self.get_logger().info(
            f'成功到达：{self.success_count}'
        )
        self.get_logger().info(
            f'失败跳过：{self.skipped_count}'
        )
        self.get_logger().info('状态：FINISHED')

        self.create_timer(1.0, self.shutdown_once)

    def shutdown_once(self) -> None:
        if rclpy.ok():
            rclpy.shutdown()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = MissionStateMachine()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户终止任务状态机')
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
