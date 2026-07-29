# ZJUTDeus Navigation Stage 2

基于 ROS 2 Humble、Gazebo Classic 和 Nav2 实现的哨兵机器人仿真建图、自主定位与路径规划项目。

## 一、项目功能

目前已完成：

- Gazebo 仿真场景与哨兵机器人模型启动
- Livox Mid-360 激光雷达点云仿真
- PointCloud2 转 LaserScan
- 基于 SLAM Toolbox 的二维建图
- 对低矮平台障碍物的识别与地图优化
- 基于 AMCL 的机器人定位
- 基于 Nav2 的全局路径规划与局部避障
- 双平台综合自主绕行测试
- RViz 与 Gazebo 联合验证

## 二、运行环境

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- Nav2
- SLAM Toolbox
- RViz2
- Python 3

## 三、工程结构

```text
nav_task/
├── sentry_ws/
│   └── src/
│       ├── DEUS_simulation/
│       ├── livox_laser_simulation_ros2-main/
│       ├── livox_ros_driver2/
│       ├── point_lio/
│       └── sentry_navigation/
│           ├── config/
│           │   ├── amcl_params.yaml
│           │   └── nav2_params.yaml
│           ├── launch/
│           │   ├── mapping.launch.py
│           │   └── nav_bringup.launch.py
│           ├── maps/
│           ├── rviz/
│           ├── package.xml
│           └── setup.py
├── docs/
├── .gitignore
└── README.md
cd ~/nav_task/sentry_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
cd ~/nav_task
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash

ros2 launch deus_simulation single_lidar_control.launch.py

## 十三、外部依赖说明

为控制仓库体积，`Livox-SDK2`、`livox_ros_driver2` 和 `point_lio`
未纳入本仓库的版本管理。如后续功能需要，请按照对应项目说明单独安装。
