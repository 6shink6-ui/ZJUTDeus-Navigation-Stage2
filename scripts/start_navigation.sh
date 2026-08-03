#!/usr/bin/env bash

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS_DIR="${ROOT_DIR}/sentry_ws"
MAP_FILE="${WS_DIR}/src/sentry_navigation/maps/sentry_map_v2.yaml"

if [ ! -f "${WS_DIR}/install/setup.bash" ]; then
    echo "错误：没有找到工作空间安装文件。"
    echo "请先执行："
    echo "cd ${WS_DIR} && colcon build --symlink-install"
    exit 1
fi

if [ ! -f "${MAP_FILE}" ]; then
    echo "错误：没有找到地图文件：${MAP_FILE}"
    exit 1
fi

echo "正在清理旧进程……"
"${ROOT_DIR}/scripts/stop_navigation.sh"

echo "正在启动 Gazebo 仿真……"

gnome-terminal \
    --title="ZJUTDeus Gazebo Simulation" \
    -- bash -lc "
        source /opt/ros/humble/setup.bash
        source '${WS_DIR}/install/setup.bash'
        ros2 launch deus_simulation single_lidar_control.launch.py
        exec bash
    "

echo "等待 Gazebo 初始化……"
sleep 12

echo "正在启动 Nav2 和 RViz……"

gnome-terminal \
    --title="ZJUTDeus Nav2 Navigation" \
    -- bash -lc "
        source /opt/ros/humble/setup.bash
        source '${WS_DIR}/install/setup.bash'
        ros2 launch sentry_navigation nav_bringup.launch.py \
            map:='${MAP_FILE}'
        exec bash
    "

echo "Nav2 启动命令已执行。"
echo "后台等待 AMCL，并自动设置初始位姿……"

"${ROOT_DIR}/scripts/set_initial_pose.sh" &

echo
echo "系统正在启动。"
echo "看到“AMCL 初始位姿发布完成”后即可直接发送导航目标。"
