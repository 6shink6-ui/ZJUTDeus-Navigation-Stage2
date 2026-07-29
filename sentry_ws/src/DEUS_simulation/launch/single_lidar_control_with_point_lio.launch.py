import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution


def generate_launch_description():
    deus_pkg_share = get_package_share_directory("deus_simulation")
    point_lio_pkg_share = get_package_share_directory("point_lio")

    single_lidar_launch = os.path.join(
        deus_pkg_share, "launch", "single_lidar_control.launch.py"
    )
    point_lio_launch = os.path.join(point_lio_pkg_share, "launch", "point_lio.launch.py")

    namespace = LaunchConfiguration("namespace")
    point_lio_rviz = LaunchConfiguration("point_lio_rviz")
    point_lio_cfg_dir = LaunchConfiguration("point_lio_cfg_dir")

    declare_namespace = DeclareLaunchArgument(
        "namespace",
        default_value="",
        description="Namespace for point_lio node",
    )

    declare_point_lio_rviz = DeclareLaunchArgument(
        "point_lio_rviz",
        default_value="False",
        description="Whether to start point_lio RViz (single_lidar_control already starts RViz).",
    )

    declare_point_lio_cfg_dir = DeclareLaunchArgument(
        "point_lio_cfg_dir",
        default_value=PathJoinSubstitution([point_lio_pkg_share, "config", "mid360.yaml"]),
        description="Path to point_lio config yaml",
    )

    start_single_lidar = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(single_lidar_launch),
    )

    start_point_lio = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(point_lio_launch),
        launch_arguments={
            "namespace": namespace,
            "rviz": point_lio_rviz,
            "point_lio_cfg_dir": point_lio_cfg_dir,
        }.items(),
    )

    return LaunchDescription(
        [
            declare_namespace,
            declare_point_lio_rviz,
            declare_point_lio_cfg_dir,
            start_single_lidar,
            start_point_lio,
        ]
    )
