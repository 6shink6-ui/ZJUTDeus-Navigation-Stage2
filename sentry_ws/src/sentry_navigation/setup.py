import os
from glob import glob

from setuptools import find_packages, setup


package_name = 'sentry_navigation'


setup(
    name=package_name,
    version='0.1.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        (
            'share/ament_index/resource_index/packages',
            ['resource/' + package_name],
        ),
        (
            os.path.join('share', package_name),
            ['package.xml'],
        ),
        (
            os.path.join('share', package_name, 'launch'),
            glob(os.path.join('launch', '*.launch.py')),
        ),
        (
            os.path.join('share', package_name, 'config'),
            glob(os.path.join('config', '*.yaml')),
        ),
        (
            os.path.join('share', package_name, 'maps'),
            glob(os.path.join('maps', '*')),
        ),
        (
            os.path.join('share', package_name, 'rviz'),
            glob(os.path.join('rviz', '*.rviz')),
        ),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='shink',
    maintainer_email='shink@todo.todo',
    description=(
        'Navigation integration package for the '
        'ZJUTDeus sentry simulation'
    ),
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'mission_state_machine = sentry_navigation.mission_state_machine:main',
            'competition_state_machine = sentry_navigation.competition_state_machine:main',
            'multi_goal_nav = sentry_navigation.multi_goal_nav:main',
        ],
    },
)
