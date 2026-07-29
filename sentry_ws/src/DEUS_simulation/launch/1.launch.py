import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
import xacro

def generate_launch_description():
    # 1. 获取包的路径（通过 share 目录获取，这就是为什么 CMakeLists 很重要）
    pkg_path = get_package_share_directory('deus_simulation')
    # 注意：如果你的雷达仿真插件包名不同，请修改这里
    livox_pkg_path = get_package_share_directory('ros2_livox_simulation')

    # 2. 处理 Xacro 文件
    xacro_file = os.path.join(pkg_path, 'xacro', 'sentry_bot.xacro')
    robot_description_config = xacro.process_file(xacro_file).toxml()

    # 3. 环境变量设置 (虚拟机防崩溃 & 插件加载)
    # 解决 exit code 255 硬件加速问题
    set_gl_software = SetEnvironmentVariable('LIBGL_ALWAYS_SOFTWARE', '1')
    # 动态获取并设置插件路径，确保 Gazebo 能找到 libros2_livox.so
    plugin_path = os.path.join(get_package_share_directory('ros2_livox_simulation'), '../../lib')
    set_plugin_path = SetEnvironmentVariable('GAZEBO_PLUGIN_PATH', plugin_path)

    # 4. 节点：Robot State Publisher (广播 TF 坐标)
    node_robot_state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{'robot_description': robot_description_config}]
    )

    # 5. 包含 Gazebo 官方启动脚本 (启动服务器和客户端)
    gazebo_pkg_path = get_package_share_directory('gazebo_ros')
    gzserver_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gazebo_pkg_path, 'launch', 'gzserver.launch.py'))
    )
    gzclient_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(os.path.join(gazebo_pkg_path, 'launch', 'gzclient.launch.py'))
    )

    # 6. 节点：Spawn Entity (在 Gazebo 中生成机器人)
    spawn_entity = Node(
        package='gazebo_ros',
        executable='spawn_entity.py',
        arguments=['-entity', 'sentry_bot', '-topic', 'robot_description', '-z', '0.2'],
        output='screen'
    )

    # 7. 返回启动描述符
    return LaunchDescription([
        set_gl_software,
        set_plugin_path,
        gzserver_cmd,
        gzclient_cmd,
        node_robot_state_publisher,
        spawn_entity
    ])