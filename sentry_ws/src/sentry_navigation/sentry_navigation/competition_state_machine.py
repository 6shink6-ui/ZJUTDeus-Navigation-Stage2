#!/usr/bin/env python3

import math
from enum import Enum, auto

import rclpy
from action_msgs.msg import GoalStatus
from nav2_msgs.action import NavigateToPose
from rclpy.action import ActionClient
from rclpy.node import Node
from std_msgs.msg import Bool


class MatchState(Enum):
    WAITING_FOR_NAV2 = auto()
    PATROL = auto()
    INTERCEPT = auto()
    RETREAT = auto()
    DONE = auto()


class CompetitionStateMachine(Node):

    def __init__(self):
        super().__init__('competition_state_machine')

        # 三个巡逻点
        self.patrol_points = [
            (2.434, -3.774, 0.0),
            (1.120, 0.247, 0.0),
            (-2.504, 4.396, 0.0),
        ]

        # 模拟发现敌方后的拦截点
        self.intercept_point = (0.0, 1.0, 0.0)

        # 低血量时返回的安全点
        self.retreat_point = (-2.275, 4.549, 0.0)

        self.state = MatchState.WAITING_FOR_NAV2
        self.patrol_index = 0

        self.goal_handle = None
        self.goal_active = False
        self.goal_epoch = 0
        self.shutdown_started = False

        self.nav_client = ActionClient(
            self,
            NavigateToPose,
            'navigate_to_pose',
        )

        self.create_subscription(
            Bool,
            '/enemy_detected',
            self.enemy_callback,
            10,
        )

        self.create_subscription(
            Bool,
            '/low_hp',
            self.low_hp_callback,
            10,
        )

        self.create_subscription(
            Bool,
            '/match_over',
            self.match_over_callback,
            10,
        )

        self.timer = self.create_timer(0.5, self.tick)

        self.get_logger().info('比赛任务状态机启动')
        self.get_logger().info(
            '状态：WAITING_FOR_NAV2，等待导航服务器'
        )

    def tick(self):
        if self.state == MatchState.DONE:
            return

        if self.state == MatchState.WAITING_FOR_NAV2:
            if not self.nav_client.server_is_ready():
                return

            self.state = MatchState.PATROL
            self.get_logger().info(
                '状态转换：WAITING_FOR_NAV2 → PATROL'
            )
            self.dispatch_goal()

    def enemy_callback(self, msg):
        if not msg.data:
            return

        if self.state in (MatchState.RETREAT, MatchState.DONE):
            return

        self.get_logger().warning(
            '检测到敌方目标，进入拦截状态'
        )
        self.state = MatchState.INTERCEPT
        self.preempt_and_dispatch()

    def low_hp_callback(self, msg):
        if not msg.data:
            return

        if self.state == MatchState.DONE:
            return

        self.get_logger().warning(
            '检测到低血量，返回安全区域'
        )
        self.state = MatchState.RETREAT
        self.preempt_and_dispatch()

    def match_over_callback(self, msg):
        if not msg.data:
            return

        self.get_logger().warning(
            '比赛结束，取消导航并停止状态机'
        )
        self.state = MatchState.DONE
        self.cancel_current_goal()

        if not self.shutdown_started:
            self.shutdown_started = True
            self.create_timer(1.0, self.shutdown_once)

    def preempt_and_dispatch(self):
        if self.goal_active:
            self.cancel_current_goal(
                dispatch_after_cancel=True
            )
        else:
            self.dispatch_goal()

    def cancel_current_goal(self, dispatch_after_cancel=False):
        self.goal_epoch += 1
        self.goal_active = False

        old_handle = self.goal_handle
        self.goal_handle = None

        if old_handle is None:
            if dispatch_after_cancel:
                self.dispatch_goal()
            return

        future = old_handle.cancel_goal_async()

        if dispatch_after_cancel:
            future.add_done_callback(
                lambda _: self.dispatch_goal()
            )

    def dispatch_goal(self):
        if self.state == MatchState.DONE:
            return

        if self.goal_active:
            return

        if self.state == MatchState.PATROL:
            target = self.patrol_points[self.patrol_index]
            description = (
                f'巡逻点 {self.patrol_index + 1}'
            )

        elif self.state == MatchState.INTERCEPT:
            target = self.intercept_point
            description = '敌方拦截点'

        elif self.state == MatchState.RETREAT:
            target = self.retreat_point
            description = '安全撤退点'

        else:
            return

        self.send_goal(target, description, self.state)

    @staticmethod
    def yaw_to_quaternion(yaw):
        return math.sin(yaw / 2.0), math.cos(yaw / 2.0)

    def send_goal(self, target, description, sent_state):
        x, y, yaw = target
        qz, qw = self.yaw_to_quaternion(yaw)

        goal = NavigateToPose.Goal()
        goal.pose.header.frame_id = 'map'
        goal.pose.header.stamp = (
            self.get_clock().now().to_msg()
        )

        goal.pose.pose.position.x = x
        goal.pose.pose.position.y = y
        goal.pose.pose.orientation.z = qz
        goal.pose.pose.orientation.w = qw

        self.goal_epoch += 1
        epoch = self.goal_epoch
        self.goal_active = True

        self.get_logger().info(
            f'发送{description}：x={x:.3f}, y={y:.3f}'
        )

        future = self.nav_client.send_goal_async(goal)
        future.add_done_callback(
            lambda result: self.goal_response_callback(
                result,
                epoch,
                sent_state,
                description,
            )
        )

    def goal_response_callback(
        self,
        future,
        epoch,
        sent_state,
        description,
    ):
        try:
            handle = future.result()
        except Exception as exc:
            self.get_logger().error(
                f'发送导航目标异常：{exc}'
            )
            self.goal_active = False
            return

        # 该目标已被新状态替代
        if epoch != self.goal_epoch:
            if handle.accepted:
                handle.cancel_goal_async()
            return

        if not handle.accepted:
            self.get_logger().error(
                f'{description}被 Nav2 拒绝'
            )
            self.goal_active = False
            return

        self.goal_handle = handle

        result_future = handle.get_result_async()
        result_future.add_done_callback(
            lambda result: self.result_callback(
                result,
                epoch,
                sent_state,
                description,
            )
        )

    def result_callback(
        self,
        future,
        epoch,
        sent_state,
        description,
    ):
        if epoch != self.goal_epoch:
            return

        self.goal_active = False
        self.goal_handle = None

        try:
            status = future.result().status
        except Exception as exc:
            self.get_logger().error(
                f'获取导航结果异常：{exc}'
            )
            return

        if status != GoalStatus.STATUS_SUCCEEDED:
            self.get_logger().warning(
                f'{description}未成功完成，状态码：{status}'
            )
            return

        self.get_logger().info(
            f'{description}到达成功'
        )

        if sent_state == MatchState.PATROL:
            self.patrol_index = (
                self.patrol_index + 1
            ) % len(self.patrol_points)

            if self.state == MatchState.PATROL:
                self.dispatch_goal()

        elif sent_state == MatchState.INTERCEPT:
            if self.state == MatchState.INTERCEPT:
                self.state = MatchState.PATROL
                self.get_logger().info(
                    '拦截完成，返回巡逻状态'
                )
                self.dispatch_goal()

        elif sent_state == MatchState.RETREAT:
            if self.state == MatchState.RETREAT:
                self.get_logger().info(
                    '已到达安全区域，等待比赛结束'
                )

    def shutdown_once(self):
        if rclpy.ok():
            rclpy.shutdown()


def main(args=None):
    rclpy.init(args=args)
    node = CompetitionStateMachine()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        node.get_logger().info('用户终止比赛状态机')
    finally:
        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
