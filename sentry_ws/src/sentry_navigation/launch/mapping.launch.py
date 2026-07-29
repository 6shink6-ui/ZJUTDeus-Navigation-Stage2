import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    nav_share = get_package_share_directory('sentry_navigation')
    slam_share = get_package_share_directory('slam_toolbox')

    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('use_rviz')

    pointcloud_to_scan = Node(
        package='pointcloud_to_laserscan',
        executable='pointcloud_to_laserscan_node',
        name='pointcloud_to_laserscan',
        output='screen',
        remappings=[
            ('cloud_in', '/livox/lidar_PointCloud2'),
            ('scan', '/scan'),
        ],
        parameters=[{
            'target_frame': 'base_footprint',
            'min_height': 0.03,
            'max_height': 0.40,
            'angle_min': -3.14159,
            'angle_max': 3.14159,
            'angle_increment': 0.01745,
            'scan_time': 0.2,
            'range_min': 0.3,
            'range_max': 20.0,
            'use_inf': True,
            'use_sim_time': use_sim_time,
        }],
    )

    slam_toolbox = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                slam_share,
                'launch',
                'online_async_launch.py',
            )
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'scan_topic': '/scan',
        }.items(),
    )

    rviz = Node(
        package='rviz2',
        executable='rviz2',
        name='sentry_mapping_rviz',
        output='screen',
        arguments=[
            '-d',
            os.path.join(nav_share, 'rviz', 'task1_check.rviz'),
        ],
        parameters=[{'use_sim_time': use_sim_time}],
        condition=IfCondition(use_rviz),
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'use_sim_time',
            default_value='true',
        ),
        DeclareLaunchArgument(
            'use_rviz',
            default_value='true',
        ),
        pointcloud_to_scan,
        slam_toolbox,
        rviz,
    ])
