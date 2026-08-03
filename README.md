# ZJUTDeus Navigation Stage 2

基于 ROS 2 Humble、Gazebo Classic 和 Nav2 实现的哨兵机器人仿真建图、自主定位、路径规划、动态避障与任务状态机项目。

## 一、已完成功能

- Gazebo Classic 仿真场景与哨兵机器人模型启动
- Livox Mid-360 激光雷达点云仿真
- PointCloud2 转换为 LaserScan
- 基于 SLAM Toolbox 的二维建图
- 低矮平台障碍物识别与地图优化
- 基于 AMCL 的机器人定位与重定位
- 基于 Nav2 的全局路径规划与局部避障
- 双平台综合绕行
- 不可达目标识别与 Nav2 恢复行为
- 动态障碍物检测、停车与绕行
- 三目标点自动连续导航
- 导航任务状态机
- 超时、取消、重试、跳过与结果统计
- 一键启动、一键停止与自动初始定位
- RViz 与 Gazebo 联合验证

## 二、运行环境

- Ubuntu 22.04
- ROS 2 Humble
- Gazebo Classic
- Nav2
- SLAM Toolbox
- RViz2
- Python 3
- colcon

运行前需确保已安装 Gazebo ROS、Nav2、SLAM Toolbox、`pointcloud_to_laserscan`、`xterm` 与 `gnome-terminal`。

## 三、工程结构

```text
nav_task/
├── README.md
├── scripts/
│   ├── start_navigation.sh
│   ├── stop_navigation.sh
│   └── set_initial_pose.sh
└── sentry_ws/
    └── src/
        ├── DEUS_simulation/
        ├── livox_laser_simulation_ros2-main/
        └── sentry_navigation/
            ├── config/
            │   ├── amcl_params.yaml
            │   └── nav2_params.yaml
            ├── launch/
            │   ├── mapping.launch.py
            │   └── nav_bringup.launch.py
            ├── maps/
            │   ├── sentry_map_v2.pgm
            │   └── sentry_map_v2.yaml
            ├── rviz/
            │   └── task1_check.rviz
            └── sentry_navigation/
                ├── multi_goal_nav.py
                └── mission_state_machine.py
```

## 四、编译工程

```bash
cd ~/nav_task/sentry_ws
source /opt/ros/humble/setup.bash
colcon build --symlink-install
source install/setup.bash
```

## 五、一键启动

机器人在 Gazebo 中固定从 `(-3.0, -5.0, 0)` 生成，因此启动脚本会自动向 AMCL 发布对应初始位姿。

```bash
cd ~/nav_task
./scripts/start_navigation.sh
```

脚本自动完成：

1. 清理旧 ROS 2、Gazebo 和 RViz 进程；
2. 启动 Gazebo 仿真；
3. 启动 Nav2 与 RViz；
4. 等待 AMCL 进入 active 状态；
5. 自动发布初始位姿。

启动成功后，无需再次点击 `2D Pose Estimate`，可以直接使用 RViz 的 `2D Goal Pose`。

## 六、一键停止

```bash
cd ~/nav_task
./scripts/stop_navigation.sh
```

## 七、手动启动仿真

```bash
cd ~/nav_task
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash
ros2 launch deus_simulation single_lidar_control.launch.py
```

## 八、手动启动导航

```bash
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash
ros2 launch sentry_navigation nav_bringup.launch.py \
  map:=/home/shink/nav_task/sentry_ws/src/sentry_navigation/maps/sentry_map_v2.yaml
```

## 九、启动建图

```bash
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash
ros2 launch sentry_navigation mapping.launch.py
```

## 十、三目标点自动导航

```bash
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash
ros2 run sentry_navigation multi_goal_nav \
  --ros-args -p use_sim_time:=true
```

## 十一、任务状态机

```bash
source /opt/ros/humble/setup.bash
source ~/nav_task/sentry_ws/install/setup.bash
ros2 run sentry_navigation mission_state_machine \
  --ros-args \
  -p use_sim_time:=true \
  -p max_retries:=1 \
  -p goal_timeout_sec:=120.0 \
  -p retry_wait_sec:=3.0
```

超时、重试与跳过测试：

```bash
ros2 run sentry_navigation mission_state_machine \
  --ros-args \
  -p use_sim_time:=true \
  -p max_retries:=1 \
  -p goal_timeout_sec:=2.0 \
  -p retry_wait_sec:=3.0
```

## 十二、关键参数

```yaml
max_vel_x: 0.18
max_speed_xy: 0.18
sim_time: 2.5

local_costmap:
  update_frequency: 10.0
  publish_frequency: 5.0
  width: 5
  height: 5
  resolution: 0.05
  robot_radius: 0.22

inflation_layer:
  inflation_radius: 0.55
  cost_scaling_factor: 3.0
```

## 十三、关键话题

| 话题 | 作用 |
|---|---|
| `/clock` | Gazebo 仿真时间 |
| `/livox/lidar_PointCloud2` | Livox 点云 |
| `/scan` | 二维激光扫描 |
| `/odom` | 机器人里程计 |
| `/map` | 二维静态地图 |
| `/amcl_pose` | AMCL 定位结果 |
| `/initialpose` | AMCL 初始位姿 |
| `/cmd_vel` | 机器人速度控制 |
| `/local_costmap/costmap` | 局部代价地图 |
| `/global_costmap/costmap` | 全局代价地图 |

## 十四、TF 坐标关系

```text
map
└── odom
    └── base_footprint
        └── base_link
            └── gimbal_link
                ├── imu_link
                └── mid360
```

## 十五、测试结果

| 测试项目 | 结果 |
|---|---|
| Gazebo 仿真与机器人控制 | 通过 |
| Livox 点云与 LaserScan | 通过 |
| SLAM Toolbox 二维建图 | 通过 |
| 低矮平台地图优化 | 通过 |
| AMCL 定位 | 通过 |
| AMCL 错误定位与重定位 | 通过 |
| 双平台综合绕行 | 通过 |
| 不可达目标与恢复行为 | 通过 |
| 动态障碍物避障 | 通过 |
| 三目标点自动导航 | 通过 |
| 状态机正常执行 | 通过 |
| 状态机超时重试与跳过 | 通过 |
| 一键启动与自动定位 | 通过 |

## 十六、验证视频

```text
03_不可达目标与局部规划失败测试.mov
04_动态障碍物避障测试.mov
05_AMCL错误定位与重定位测试.mov
06_三目标点自动连续导航测试.mov
07_比赛任务状态机正常执行测试.mov
08_任务状态机超时重试与跳过测试.mov
09_一键启动与自动初始定位测试.mov
```

由于视频文件体积较大，默认不直接纳入 Git 仓库，可通过单独的视频材料提交。

## 十七、常见问题

### 1. LaserScan 与地图错位

- RViz 的 Fixed Frame 是否为 `map`
- Gazebo 与 Nav2 是否同时使用仿真时间
- `/clock`、`/odom`、`/scan` 是否只有一个发布者
- 是否在 Gazebo 运行期间点击过 `Reset Time`

### 2. 出现旧时间戳错误

若出现：

```text
timestamp on the message is earlier than all the data in the transform cache
```

应同时关闭 Gazebo、Nav2 和 RViz，再统一重新启动。

### 3. 动态障碍识别后仍发生碰撞

检查临时障碍是否为静态模型、局部代价地图是否订阅 `/scan`，以及速度、膨胀半径和局部地图范围是否合理。

### 4. GitHub 无法使用账户密码推送

GitHub HTTPS 推送需要使用 Personal Access Token 代替账户密码，并为仓库授予代码读写权限。

## 十八、外部依赖说明

为控制仓库体积，以下大型第三方源码没有纳入版本管理：

- `Livox-SDK2`
- `livox_ros_driver2`
- `point_lio`

## 十九、项目状态

目前 Stage 2 的建图、定位、导航、动态避障、多目标任务、异常恢复、任务状态机和工程化启动流程均已完成。
