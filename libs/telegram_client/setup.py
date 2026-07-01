from setuptools import find_packages, setup

setup(
    name="speaking-checker-telegram-client",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "speaking-checker-shared",
        "httpx>=0.28",
    ],
)
