import setuptools

VERSION = "3.1.1"

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read().replace(
        "](docs/", f"](https://raw.githubusercontent.com/rchtgpt/rename-dirs/v{VERSION}/docs/"
    ).replace("](LICENSE)", "](https://github.com/rchtgpt/rename-dirs/blob/master/LICENSE)")

setuptools.setup(
    name="rename-dirs",
    version=VERSION,
    license="MIT",
    author="Rachit Gupta",
    author_email="guptarachit2004@gmail.com",
    description="Review local filename suggestions and receive periodic macOS reminders.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/rchtgpt/rename-dirs",
    packages=setuptools.find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: MacOS", "Operating System :: POSIX :: Linux",
    ],
    python_requires='>=3.9',
    entry_points={'console_scripts': [
        'rename-dirs=rename_dirs.__main__:main']},
)
