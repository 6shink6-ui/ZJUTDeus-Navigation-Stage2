#!/usr/bin/env bash

echo "正在停止 ZJUTDeus 导航系统……"

pkill -INT -f nav_bringup.launch.py 2>/dev/null || true
pkill -INT -f bringup_launch.py 2>/dev/null || true
pkill -INT -f single_lidar_control.launch.py 2>/dev/null || true

pkill -INT -f mission_state_machine 2>/dev/null || true
pkill -INT -f multi_goal_nav 2>/dev/null || true
pkill -INT -f pointcloud_to_laserscan 2>/dev/null || true
pkill -INT -f sentry_control.py 2>/dev/null || true
pkill -INT -f robot_state_publisher 2>/dev/null || true
pkill -INT -f rviz2 2>/dev/null || true
pkill -INT -f gzserver 2>/dev/null || true
pkill -INT -f gzclient 2>/dev/null || true

sleep 3

pkill -9 gzserver 2>/dev/null || true
pkill -9 gzclient 2>/dev/null || true
pkill -9 rviz2 2>/dev/null || true

ros2 daemon stop >/dev/null 2>&1 || true
sleep 2
ros2 daemon start >/dev/null 2>&1 || true

echo "导航系统已停止。"
