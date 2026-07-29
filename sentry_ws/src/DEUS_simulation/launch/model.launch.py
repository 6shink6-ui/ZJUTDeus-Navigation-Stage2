import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
import xacro

def generate_launch_description():
    # 1. 指定包名和文件路径
    pkg_name = 'deus_simulation' # 如果你没改名，这里记得写成 DEUS_simulation
    xacro_file = 'xacro/sentry_bot.xacro'

    # 2. 获取路径并解析 Xacro
    pkg_path = get_package_share_directory(pkg_name)
    xacro_path = os.path.join(pkg_path, xacro_file)
    robot_description_raw = xacro.process_file(xacro_path).toxml()

    # 3. 虚拟机防崩溃补丁 (非常重要)
    set_gl_software = SetEnvironmentVariable('LIBGL_ALWAYS_SOFTWARE', '1')

    # 4. 节点：发布机器人模型 (TF)
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description_raw}]
    )

    # 5. 包含 Gazebo 官方启动脚本 (启动空白世界)
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(
            get_package_share_directory('gazebo_ros'), 'launch', 'gazebo.launch.py'
        ))
    )

    # 6. 节点：在 Gazebo 中生成机器人实体
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-topic', 'robot_description', '-entity', 'sentry_robot'],
        output='screen'
    )

    return LaunchDescription([
        set_gl_software,
        gazebo_launch,
        node_robot_state_publisher,
        spawn_entity
    ])