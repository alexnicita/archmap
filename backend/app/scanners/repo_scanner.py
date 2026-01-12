"""Repository scanner for cloning and analyzing Git repositories."""

import os
import shutil
from pathlib import Path
from typing import Optional
from git import Repo
from collections import defaultdict

from app.core.config import settings


class RepositoryScanner:
    """Scans Git repositories and extracts code structure."""

    def __init__(self):
        self.temp_dir = Path(settings.temp_repo_dir)
        self.temp_dir.mkdir(parents=True, exist_ok=True)

    async def clone_repository(
        self, repo_url: str, branch: Optional[str] = None
    ) -> Path:
        """Clone a Git repository to temp directory.

        Args:
            repo_url: URL of the Git repository
            branch: Optional branch name to checkout

        Returns:
            Path to the cloned repository
        """
        # Create unique directory for this repo
        repo_name = repo_url.split("/")[-1].replace(".git", "")
        repo_path = self.temp_dir / repo_name

        # Clean up if exists
        if repo_path.exists():
            shutil.rmtree(repo_path)

        # Clone the repository
        repo = Repo.clone_from(repo_url, repo_path)

        if branch:
            repo.git.checkout(branch)

        return repo_path

    async def scan_structure(self, repo_path: Path) -> dict:
        """Scan repository structure and extract file information.

        Args:
            repo_path: Path to the repository

        Returns:
            Dictionary containing repository structure information
        """
        structure = {
            "files": [],
            "directories": [],
            "languages": defaultdict(int),
            "total_size": 0,
        }

        for root, dirs, files in os.walk(repo_path):
            # Filter out ignored directories
            dirs[:] = [
                d for d in dirs if d not in settings.ignored_dirs
            ]

            rel_root = Path(root).relative_to(repo_path)

            # Track directories
            if str(rel_root) != ".":
                structure["directories"].append(str(rel_root))

            # Track files
            for file in files:
                file_path = Path(root) / file
                rel_path = file_path.relative_to(repo_path)

                # Get file extension
                ext = file_path.suffix.lstrip(".")
                if ext:
                    structure["languages"][ext] += 1

                # Get file size
                try:
                    size = file_path.stat().st_size
                    structure["total_size"] += size
                except:
                    continue

                structure["files"].append(
                    {
                        "path": str(rel_path),
                        "size": size,
                        "extension": ext,
                    }
                )

        return structure

    async def read_key_files(self, repo_path: Path) -> dict[str, str]:
        """Read important files from the repository.

        Args:
            repo_path: Path to the repository

        Returns:
            Dictionary mapping file paths to contents
        """
        key_files = {}

        # Common important files
        important_files = [
            "README.md",
            "package.json",
            "requirements.txt",
            "Cargo.toml",
            "go.mod",
            "pom.xml",
            "build.gradle",
            "Gemfile",
            "composer.json",
        ]

        for file_name in important_files:
            file_path = repo_path / file_name
            if file_path.exists():
                try:
                    content = file_path.read_text(encoding="utf-8")
                    key_files[file_name] = content
                except:
                    continue

        return key_files

    async def get_code_samples(
        self, repo_path: Path, max_files: int = 10
    ) -> dict[str, str]:
        """Extract strategically sampled code files for analysis.

        Args:
            repo_path: Path to the repository
            max_files: Maximum number of files to sample

        Returns:
            Dictionary mapping file paths to contents
        """
        code_samples = {}
        extensions = {
            ".py",
            ".js",
            ".ts",
            ".tsx",
            ".jsx",
            ".java",
            ".go",
            ".rs",
            ".rb",
            ".php",
            ".cs",
            ".cpp",
            ".c",
        }

        # Priority patterns for strategic sampling
        high_priority_patterns = [
            "index",
            "main",
            "app",
            "core",
            "engine",
            "scheduler",
            "reconciler",
            "renderer",
            "router",
            "manager",
            "controller",
            "service",
            "handler",
        ]

        # Collect all potential files with priority scores
        all_files = []
        for root, dirs, files in os.walk(repo_path):
            # Filter ignored directories
            dirs[:] = [d for d in dirs if d not in settings.ignored_dirs]

            for file in files:
                file_path = Path(root) / file
                if file_path.suffix in extensions:
                    rel_path = file_path.relative_to(repo_path)
                    rel_path_str = str(rel_path)

                    # Calculate priority score
                    priority = 0
                    file_lower = file.lower()

                    # Bonus for matching important patterns
                    for pattern in high_priority_patterns:
                        if pattern in file_lower:
                            priority += 10

                    # Prioritize files closer to root
                    depth = rel_path_str.count("/")
                    priority -= depth

                    # Bonus for files in src/core or packages/core directories
                    if "core" in rel_path_str or "src" in rel_path_str:
                        priority += 5

                    all_files.append((priority, file_path, rel_path_str))

        # Sort by priority (highest first) and take top N
        all_files.sort(key=lambda x: x[0], reverse=True)

        count = 0
        for priority, file_path, rel_path in all_files:
            if count >= max_files:
                break
            try:
                content = file_path.read_text(encoding="utf-8")
                code_samples[rel_path] = content
                count += 1
            except:
                continue

        return code_samples

    def cleanup(self, repo_path: Path):
        """Clean up cloned repository.

        Args:
            repo_path: Path to the repository to clean up
        """
        if repo_path.exists():
            shutil.rmtree(repo_path)
