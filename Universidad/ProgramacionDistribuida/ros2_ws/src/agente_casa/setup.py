from setuptools import setup

setup(
    name='agente_casa',
    version='0.1.0',
    packages=['agente_casa'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/agente_casa']),
        ('share/agente_casa', ['package.xml']),
    ],
    install_requires=['setuptools'],
    entry_points={'console_scripts': ['agente = agente_casa.agente:main']},
)
