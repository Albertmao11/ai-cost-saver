"""Setup for AI Cost Saver SDK."""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="ai-cost-saver",
    version="1.0.0",
    author="OneAI Hub",
    description="One line to save 60% on AI API costs. Drop-in wrapper for OpenAI-compatible APIs.",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/oneai-hub/ai-cost-saver",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.10",
    install_requires=[],
    extras_require={
        "dev": ["pytest>=7.0", "pytest-cov", "openai>=1.0"],
    },
)
