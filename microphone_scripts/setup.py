from setuptools import setup
setup(
    name='mic_scan_script.py',
    version='0.0.1',
    entry_points={
        'console_scripts': [
            'mic_scan=mic_scan_script:main',
        ]
    }
)