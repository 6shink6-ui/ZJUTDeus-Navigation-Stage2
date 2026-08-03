#!/usr/bin/env bash

set -e

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WS_DIR="${ROOT_DIR}/sentry_ws"

source /opt/ros/humble/setup.bash
source "${WS_DIR}/install/setup.bash"

echo "正在等待 AMCL 进入 active 状态……"

AMCL_READY=false

for i in $(seq 1 60); do
    if ros2 lifecycle get /amcl 2>/dev/null | grep -q "active"; then
        AMCL_READY=true
        break
    fi

    sleep 1
done

if [ "${AMCL_READY}" != "true" ]; then
    echo "错误：等待 AMCL 超时，请手动使用 2D Pose Estimate。"
    exit 1
fi

sleep 2

echo "正在自动发布初始位姿：x=-3.0, y=-5.0, yaw=0"

ros2 topic pub --once \
    /initialpose \
    geometry_msgs/msg/PoseWithCovarianceStamped \
    "{
        header: {
            stamp: {sec: 0, nanosec: 0},
            frame_id: 'map'
        },
        pose: {
            pose: {
                position: {
                    x: -3.0,
                    y: -5.0,
                    z: 0.0
                },
                orientation: {
                    x: 0.0,
                    y: 0.0,
                    z: 0.0,
                    w: 1.0
                }
            },
            covariance: [
                0.25, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.25, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                0.0, 0.0, 0.0, 0.0, 0.0, 0.06854
            ]
        }
    }"

echo "AMCL 初始位姿发布完成。"
