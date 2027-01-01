from setuptools import find_packages, setup

setup(
    name="rogii-geosteering-ai-synthetic",
    version="0.1.0",
    description="Synthetic research harness for TVT geosteering experiments",
    package_dir={"": "src"},
    packages=find_packages(where="src"),
    python_requires=">=3.10",
    install_requires=["numpy>=1.24", "pandas>=2.0", "scipy>=1.10"],
)
