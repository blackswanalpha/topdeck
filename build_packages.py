#!/usr/bin/env python3
"""Build script for creating TopDeck distribution packages."""

import os
import sys
import subprocess
import shutil
import tempfile
import argparse
from pathlib import Path


class PackageBuilder:
    """Package builder for TopDeck."""
    
    def __init__(self, source_dir=None):
        """Initialize package builder.
        
        Args:
            source_dir: Source directory (default: current directory)
        """
        self.source_dir = Path(source_dir or os.getcwd())
        self.build_dir = self.source_dir / "build"
        self.dist_dir = self.source_dir / "dist"
        
        # Ensure directories exist
        self.build_dir.mkdir(exist_ok=True)
        self.dist_dir.mkdir(exist_ok=True)
    
    def clean(self):
        """Clean build artifacts."""
        print("Cleaning build artifacts...")
        
        # Remove build directories
        if self.build_dir.exists():
            shutil.rmtree(self.build_dir)
        if self.dist_dir.exists():
            shutil.rmtree(self.dist_dir)
        
        # Remove Python cache
        for root, dirs, files in os.walk(self.source_dir):
            for d in dirs[:]:
                if d == "__pycache__":
                    shutil.rmtree(Path(root) / d)
                    dirs.remove(d)
                elif d.endswith(".egg-info"):
                    shutil.rmtree(Path(root) / d)
                    dirs.remove(d)
        
        # Remove compiled Python files
        for pyc_file in self.source_dir.rglob("*.pyc"):
            pyc_file.unlink()
        
        print("Clean completed.")
    
    def build_source_package(self):
        """Build source distribution package."""
        print("Building source package...")
        
        try:
            result = subprocess.run([
                sys.executable, "setup.py", "sdist"
            ], cwd=self.source_dir, check=True, capture_output=True, text=True)
            
            print("Source package built successfully.")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error building source package: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            return False
    
    def build_wheel_package(self):
        """Build wheel distribution package."""
        print("Building wheel package...")
        
        try:
            result = subprocess.run([
                sys.executable, "setup.py", "bdist_wheel"
            ], cwd=self.source_dir, check=True, capture_output=True, text=True)
            
            print("Wheel package built successfully.")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error building wheel package: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            return False
    
    def build_deb_package(self):
        """Build Debian package."""
        print("Building Debian package...")
        
        # Check if debuild is available
        if not shutil.which("debuild"):
            print("Error: debuild not found. Install devscripts package.")
            return False
        
        try:
            # Create source tarball first
            if not self.build_source_package():
                return False
            
            # Build Debian package
            result = subprocess.run([
                "debuild", "-us", "-uc", "-b"
            ], cwd=self.source_dir, check=True, capture_output=True, text=True)
            
            print("Debian package built successfully.")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error building Debian package: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            return False
    
    def build_rpm_package(self):
        """Build RPM package."""
        print("Building RPM package...")
        
        # Check if rpmbuild is available
        if not shutil.which("rpmbuild"):
            print("Error: rpmbuild not found. Install rpm-build package.")
            return False
        
        try:
            # Create source tarball first
            if not self.build_source_package():
                return False
            
            # Find the source tarball
            tarball = None
            for file in self.dist_dir.glob("*.tar.gz"):
                tarball = file
                break
            
            if not tarball:
                print("Error: Source tarball not found.")
                return False
            
            # Create RPM build directory structure
            rpm_build_dir = self.build_dir / "rpm"
            for subdir in ["BUILD", "RPMS", "SOURCES", "SPECS", "SRPMS"]:
                (rpm_build_dir / subdir).mkdir(parents=True, exist_ok=True)
            
            # Copy source tarball to SOURCES
            shutil.copy2(tarball, rpm_build_dir / "SOURCES")
            
            # Copy spec file to SPECS
            spec_file = self.source_dir / "packaging" / "topdeck.spec"
            if not spec_file.exists():
                print("Error: RPM spec file not found.")
                return False
            
            shutil.copy2(spec_file, rpm_build_dir / "SPECS")
            
            # Build RPM
            result = subprocess.run([
                "rpmbuild", "-ba",
                "--define", f"_topdir {rpm_build_dir}",
                str(rpm_build_dir / "SPECS" / "topdeck.spec")
            ], check=True, capture_output=True, text=True)
            
            # Copy built RPMs to dist directory
            for rpm_file in (rpm_build_dir / "RPMS").rglob("*.rpm"):
                shutil.copy2(rpm_file, self.dist_dir)
            
            for srpm_file in (rpm_build_dir / "SRPMS").rglob("*.rpm"):
                shutil.copy2(srpm_file, self.dist_dir)
            
            print("RPM package built successfully.")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Error building RPM package: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            return False
    
    def build_appimage(self):
        """Build AppImage package."""
        print("Building AppImage package...")
        
        # This is a placeholder for AppImage building
        # Would require additional tools and setup
        print("AppImage building not implemented yet.")
        return False
    
    def run_tests(self):
        """Run test suite before building."""
        print("Running test suite...")
        
        try:
            result = subprocess.run([
                sys.executable, "-m", "pytest", "tests/", "-v"
            ], cwd=self.source_dir, check=True, capture_output=True, text=True)
            
            print("All tests passed.")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"Tests failed: {e}")
            print(f"stdout: {e.stdout}")
            print(f"stderr: {e.stderr}")
            return False
    
    def check_dependencies(self):
        """Check build dependencies."""
        print("Checking build dependencies...")
        
        required_tools = {
            "python3": "Python 3 interpreter",
            "pip": "Python package installer",
        }
        
        optional_tools = {
            "debuild": "Debian package building (install devscripts)",
            "rpmbuild": "RPM package building (install rpm-build)",
            "pytest": "Test runner (install pytest)",
        }
        
        missing_required = []
        missing_optional = []
        
        for tool, description in required_tools.items():
            if not shutil.which(tool):
                missing_required.append(f"{tool}: {description}")
        
        for tool, description in optional_tools.items():
            if not shutil.which(tool):
                missing_optional.append(f"{tool}: {description}")
        
        if missing_required:
            print("Missing required dependencies:")
            for dep in missing_required:
                print(f"  - {dep}")
            return False
        
        if missing_optional:
            print("Missing optional dependencies:")
            for dep in missing_optional:
                print(f"  - {dep}")
        
        print("Dependency check completed.")
        return True
    
    def build_all(self, run_tests=True):
        """Build all available package types."""
        print("Building all packages...")
        
        if run_tests and not self.run_tests():
            print("Aborting build due to test failures.")
            return False
        
        success_count = 0
        total_count = 0
        
        # Build source and wheel packages
        for build_func in [self.build_source_package, self.build_wheel_package]:
            total_count += 1
            if build_func():
                success_count += 1
        
        # Build platform-specific packages if tools are available
        if shutil.which("debuild"):
            total_count += 1
            if self.build_deb_package():
                success_count += 1
        
        if shutil.which("rpmbuild"):
            total_count += 1
            if self.build_rpm_package():
                success_count += 1
        
        print(f"\nBuild completed: {success_count}/{total_count} packages built successfully.")
        
        # List built packages
        if self.dist_dir.exists():
            packages = list(self.dist_dir.glob("*"))
            if packages:
                print("\nBuilt packages:")
                for package in packages:
                    print(f"  - {package.name}")
        
        return success_count > 0


def main():
    """Main build script."""
    parser = argparse.ArgumentParser(description="TopDeck Package Builder")
    parser.add_argument("--clean", action="store_true", help="Clean build artifacts")
    parser.add_argument("--source", action="store_true", help="Build source package")
    parser.add_argument("--wheel", action="store_true", help="Build wheel package")
    parser.add_argument("--deb", action="store_true", help="Build Debian package")
    parser.add_argument("--rpm", action="store_true", help="Build RPM package")
    parser.add_argument("--appimage", action="store_true", help="Build AppImage package")
    parser.add_argument("--all", action="store_true", help="Build all packages")
    parser.add_argument("--no-tests", action="store_true", help="Skip running tests")
    parser.add_argument("--check-deps", action="store_true", help="Check build dependencies")
    parser.add_argument("--source-dir", help="Source directory (default: current)")
    
    args = parser.parse_args()
    
    # Create builder
    builder = PackageBuilder(args.source_dir)
    
    # Check dependencies if requested
    if args.check_deps:
        if not builder.check_dependencies():
            return 1
        return 0
    
    # Clean if requested
    if args.clean:
        builder.clean()
        if not any([args.source, args.wheel, args.deb, args.rpm, args.appimage, args.all]):
            return 0
    
    # Check dependencies before building
    if not builder.check_dependencies():
        return 1
    
    # Build packages
    success = True
    
    if args.all:
        success = builder.build_all(run_tests=not args.no_tests)
    else:
        if not args.no_tests:
            if not builder.run_tests():
                print("Aborting build due to test failures.")
                return 1
        
        if args.source:
            success &= builder.build_source_package()
        
        if args.wheel:
            success &= builder.build_wheel_package()
        
        if args.deb:
            success &= builder.build_deb_package()
        
        if args.rpm:
            success &= builder.build_rpm_package()
        
        if args.appimage:
            success &= builder.build_appimage()
        
        # If no specific package type requested, build source and wheel
        if not any([args.source, args.wheel, args.deb, args.rpm, args.appimage]):
            success = builder.build_source_package() and builder.build_wheel_package()
    
    return 0 if success else 1


if __name__ == "__main__":
    sys.exit(main())
