cmake_minimum_required(VERSION 3.8)
project(deus_simulation)

# 1. 寻找必要的构建工具
find_package(ament_cmake REQUIRED)
find_package(ros2_livox_simulation REQUIRED)
install(DIRECTORY
  launch
  urdf
  xacro
  worlds
  models
  rviz
  DESTINATION share/${PROJECT_NAME}
)


install(PROGRAMS
  scripts/sentry_control.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()