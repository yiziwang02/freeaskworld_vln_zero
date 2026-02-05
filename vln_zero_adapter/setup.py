from setuptools import setup

package_name = 'vln_zero_adapter'

setup(
    name=package_name,
    version='1.0.0',
    packages=[package_name, package_name + '.agent'],
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Developer',
    maintainer_email='developer@example.com',
    description='VLN Zero Baseline Adapter',
    license='MIT',
    entry_points={
        'console_scripts': [
            'brain = vln_zero_adapter.vln_zero_node:main', 
        ],
    },
)
