#!/usr/bin/env python3
"""Setup script for TopDeck system monitor."""

from setuptools import setup, find_packages
from pathlib import Path
import re

# Read version from source
def get_version():
    """Get version from source code."""
    version_file = Path("src/core/version.py")
    if version_file.exists():
        with open(version_file, 'r') as f:
            content = f.read()
            match = re.search(r'__version__\s*=\s*[\'"]([^\'"]*)[\'"]', content)
            if match:
                return match.group(1)
    return "1.0.0"

# Read long description from README
def get_long_description():
    """Get long description from README."""
    readme_file = Path("README.md")
    if readme_file.exists():
        with open(readme_file, 'r', encoding='utf-8') as f:
            return f.read()
    return "TopDeck - Linux Desktop System Monitor"

# Read requirements
def get_requirements():
    """Get requirements from requirements.txt."""
    requirements_file = Path("requirements.txt")
    if requirements_file.exists():
        with open(requirements_file, 'r') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return []

setup(
    name="topdeck",
    version=get_version(),
    author="Victor Mbugua",
    author_email="57389085+blackswanalpha@users.noreply.github.com",
    description="Comprehensive Linux Desktop System Monitor",
    long_description=get_long_description(),
    long_description_content_type="text/markdown",
    url="https://github.com/blackswanalpha/topdeck",
    project_urls={
        "Bug Reports": "https://github.com/blackswanalpha/topdeck/issues",
        "Source": "https://github.com/blackswanalpha/topdeck",
        "Documentation": "https://github.com/blackswanalpha/topdeck/blob/main/docs/",
        "Website": "https://blackswanalpha.github.io/topdeck",
        "Discussions": "https://github.com/blackswanalpha/topdeck/discussions",
    },
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    package_data={
        "": ["*.qss", "*.json", "*.sql"],
        "resources": ["*"],
    },
    include_package_data=True,
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: End Users/Desktop",
        "Intended Audience :: System Administrators",
        "License :: OSI Approved :: MIT License",
        "Operating System :: POSIX :: Linux",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: System :: Monitoring",
        "Topic :: System :: Systems Administration",
        "Topic :: Desktop Environment",
        "Environment :: X11 Applications :: Qt",
    ],
    python_requires=">=3.8",
    install_requires=get_requirements(),
    extras_require={
        "dev": [
            "pytest>=7.0.0",
            "pytest-qt>=4.0.0",
            "pytest-cov>=4.0.0",
            "black>=22.0.0",
            "flake8>=4.0.0",
            "mypy>=0.950",
        ],
        "sensors": [
            "lm-sensors",  # System package, not Python
        ],
    },
    entry_points={
        "console_scripts": [
            "topdeck=cli.main_cli:main",
            "topdeck-config=config.topdeck_config:main",
            "topdeck-config-cli=config.config_cli:main",
            "topdeck-config-gui=config.config_gui:main",
            "topdeck-setup-wizard=config.setup_wizard:main",
            "topdeck-config-validator=config.config_validator:main",
        ],
        "gui_scripts": [
            "topdeck-gui=main:main",
        ],
    },
    data_files=[
        ("share/applications", ["packaging/topdeck.desktop"]),
        ("share/pixmaps", ["packaging/topdeck.png"]),
        ("share/doc/topdeck", ["README.md", "LICENSE", "CHANGELOG.md"]),
        ("share/man/man1", ["packaging/topdeck.1"]),
    ],
    zip_safe=False,
    keywords="system monitor linux desktop qt6 performance monitoring",
    platforms=["Linux"],
)
