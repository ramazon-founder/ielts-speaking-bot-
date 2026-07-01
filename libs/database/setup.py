from setuptools import find_packages, setup

setup(
    name="speaking-checker-database",
    version="0.1.0",
    packages=find_packages(),
    install_requires=[
        "speaking-checker-shared",
        "sqlalchemy[asyncio]>=2.0",
        "asyncpg>=0.30",
        "alembic>=1.14",
    ],
)
