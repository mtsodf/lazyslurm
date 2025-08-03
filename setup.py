from setuptools import setup, find_packages

setup(
    name="lazyslurm",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "curses",
        "slurm-py",
    ],
    entry_points={
        "console_scripts": [
            "lazyslurm = lazyslurm.main:main",
        ]
    },
)

