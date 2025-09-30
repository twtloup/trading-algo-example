#!/usr/bin/env python3
"""
Setup script for Enhanced Kraut Gap Trading System

A professional quantitative trading system with:
- High-performance vectorized backtesting (5-10x speedup)
- Bayesian optimization for parameter search
- Statistical validation with overfitting protection
- Kelly Criterion position sizing
- Institutional-grade risk management
"""

from setuptools import setup, find_packages
import os

# Read README for long description
def read_readme():
    readme_path = os.path.join(os.path.dirname(__file__), 'README.md')
    if os.path.exists(readme_path):
        with open(readme_path, 'r', encoding='utf-8') as f:
            return f.read()
    return "Enhanced Kraut Gap Trading System"

# Read requirements
def read_requirements():
    req_path = os.path.join(os.path.dirname(__file__), 'requirements.txt')
    if os.path.exists(req_path):
        with open(req_path, 'r') as f:
            return [line.strip() for line in f if line.strip() and not line.startswith('#')]
    return []

setup(
    name="enhanced-kraut-gap-trading",
    version="2.0.0",
    author="Enhanced Trading System",
    description="Professional quantitative trading system for DAX gap strategies",
    long_description=read_readme(),
    long_description_content_type="text/markdown",

    # Package structure
    packages=find_packages(where="src"),
    package_dir={"": "src"},

    # Requirements
    install_requires=read_requirements(),

    # Optional dependencies
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "flake8>=6.0.0",
            "mypy>=1.5.0",
        ],
        "visualization": [
            "plotly>=5.15.0",
            "dash>=2.12.0",
        ],
        "performance": [
            "numba>=0.58.0",
            "joblib>=1.3.0",
        ]
    },

    # Entry points
    entry_points={
        "console_scripts": [
            "kraut-gap-optimize=kraut_gap.cli:main",
        ],
    },

    # Metadata
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial :: Investment",
        "Topic :: Scientific/Engineering :: Mathematics",
    ],

    python_requires=">=3.9",

    # Include data files
    include_package_data=True,
    package_data={
        "kraut_gap": [
            "config/*.yaml",
            "config/*.json",
        ],
    },

    # Project URLs
    project_urls={
        "Documentation": "https://github.com/your-username/kraut-gap-trading",
        "Source": "https://github.com/your-username/kraut-gap-trading",
        "Tracker": "https://github.com/your-username/kraut-gap-trading/issues",
    },
)