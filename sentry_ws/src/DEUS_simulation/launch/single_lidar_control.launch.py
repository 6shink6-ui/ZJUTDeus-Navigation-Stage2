# import os
# import xacro
# from ament_index_python.packages import get_package_share_directory
# from launch import LaunchDescription
# from launch.actions import IncludeLaunchDescription, DeclareLaunchArgument
# from launch.launch_description_sources import PythonLaunchDescriptionSource
# from launch.substitutions import LaunchConfiguration
# from launch_ros.actions import Node

# def generate_launch_description():
#     # ===================== 1. 基本配置 =====================
#     # 【修改点】把 'my_robot_sim' 换成你自己的功能包名称
#     pkg_name = 'deus_simulation'
#     pkg_share = get_package_share_directory(pkg_name)

#     # 设定文件路径
#     # 假设你的 xacro 文件在包内的 xacro/ 文件夹下
#     xacro_file = os.path.join(pkg_share, 'xacro', 'box_lidar.xacro')
#     # 假设你的世界文件在包内的 worlds/ 文件夹下
#     world_file = os.path.join(pkg_share, 'worlds', '3v3world.sdf')

#     # ===================== 2. 解析 Xacro =====================
#     # 自动将 xacro 转换为 URDF 字符串
#     robot_description_config = xacro.process_file(xacro_file).toxml()

#     # ===================== 3. 声明启动节点 =====================

#     # A. 机器人状态发布者 (Robot State Publisher)
#     # 负责发布 /robot_description 话题和 TF 坐标树
#     node_robot_state_publisher = Node(
#         package='robot_state_publisher',
#         executable='robot_state_publisher',
#         output='screen',
#         parameters=[{
#             'robot_description': robot_description_config,
#             'use_sim_time': True  # 仿真环境必须设为 True
#         }]
#     )

#     # B. 启动 Gazebo 服务
#     # 使用 gazebo_ros 包自带的启动文件，并传入我们的 .sdf 地图
#     gazebo = IncludeLaunchDescription(
#         PythonLaunchDescriptionSource([os.path.join(
#             get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')]),
#         launch_arguments={'world': world_file}.items()
#     )

#     # C. 注入机器人到 Gazebo (Spawn Entity)
#     # 从 /robot_description 话题获取模型并“空投”到世界中
#     spawn_entity = Node(
#         package='gazebo_ros',
#         executable='spawn_entity.py',
#         arguments=[
#             '-topic', 'robot_description',
#             '-entity', 'sentry_bot',  # 机器人显示在 Gazebo 里的名字
#             '-x', '-3.0',                   # 初始坐标 X
#             '-y', '-5.0',                   # 初始坐标 Y
#             '-z', '0.03'                    # 初始坐标 Z (建议稍微悬空防止卡进地板)
#         ],
#         output='screen'
#     )

#     # ===================== 4. 构建启动描述 =====================
#     return LaunchDescription([
#         node_robot_state_publisher,
#         gazebo,
#         spawn_entity
#     ])







import os
import xacro
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node

def generate_launch_description():
    # ===================== 1. 基本配置 =====================
    pkg_name = 'deus_simulation'
    pkg_share = get_package_share_directory(pkg_name)

    # 设定文件路径
    xacro_file = os.path.join(pkg_share, 'xacro', 'box_lidar.xacro')
    world_file = os.path.join(pkg_share, 'worlds', '3v3world.sdf')
    rviz_config_path = os.path.join(pkg_share, 'rviz', 'point-lio.rviz')
    # ===================== 2. 解析 Xacro =====================
    robot_description_config = xacro.process_file(xacro_file).toxml()

    # ===================== 3. 声明启动节点 =====================

    # A. 机器人状态发布者
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description_config,
            'use_sim_time': True
        }]
    )

    # B. 启动 Gazebo 服务
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([os.path.join(
            get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py')]),
        launch_arguments={'world': world_file}.items()
    )

    # C. 注入机器人到 Gazebo
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=[
            '-topic', 'robot_description',
            '-entity', 'sentry_bot',
            '-x', '-3.0',
            '-y', '-5.0',
            '-z', '0.15'
        ],
        output='screen'
    )

    # D. [新增] 启动 RViz2
    # 如果你有预设的 .rviz 配置文件，可以用 -d 加上路径
    node_rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        # 使用 arguments 传入 -d 和 配置文件路径
        arguments=['-d', rviz_config_path],
        parameters=[{'use_sim_time': True}]
    )

    # E. [新增] 启动键盘控制 (在新终端弹出)
    # node_teleop = Node(
    #     package='teleop_twist_keyboard',
    #     executable='teleop_twist_keyboard',
    #     name='teleop',
    #     prefix=['xterm -e'], # 关键点：弹出独立窗口运行
    #     output='screen'
    # )
    node_teleop = Node(
        package='deus_simulation', # 你的功能包名
        executable='sentry_control.py', # 你的脚本文件名
        name='sentry_control',
        prefix=['xterm -e'],
        output='screen'
    )

    # ===================== 4. 构建启动描述 =====================
    return LaunchDescription([
        node_robot_state_publisher,
        gazebo,
        spawn_entity,
        node_rviz,   # 启动 RViz
        node_teleop  # 启动键盘控制窗口
    ])
