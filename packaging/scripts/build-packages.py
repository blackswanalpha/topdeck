#!/usr/bin/env python3
"""
TopDeck Comprehensive Package Builder
Builds .deb, .rpm, and .tar.gz packages for TopDeck
"""

import os
import sys
import shutil
import subprocess
import argparse
from pathlib import Path
import tempfile
import json

class TopDeckPackageBuilder:
    def __init__(self):
        self.project_root = Path(__file__).parent.parent.parent
        self.version = "1.0.0"
        self.package_name = "topdeck"
        
    def clean_build_dirs(self):
        """Clean previous build directories"""
        print("🧹 Cleaning previous builds...")
        
        dirs_to_clean = ['dist', 'build', 'packaging/build']
        for dir_name in dirs_to_clean:
            dir_path = self.project_root / dir_name
            if dir_path.exists():
                shutil.rmtree(dir_path)
                print(f"   Removed: {dir_path}")
        
        # Create fresh directories
        (self.project_root / 'dist').mkdir(exist_ok=True)
        (self.project_root / 'packaging' / 'build').mkdir(parents=True, exist_ok=True)
    
    def build_deb(self):
        """Build Debian package"""
        print("📦 Building Debian package...")
        
        try:
            build_dir = self.project_root / 'packaging' / 'build' / 'deb'
            build_dir.mkdir(parents=True, exist_ok=True)
            
            # Create package structure
            pkg_dir = build_dir / f"{self.package_name}_{self.version}_all"
            pkg_dir.mkdir(exist_ok=True)
            
            # Create DEBIAN directory
            debian_dir = pkg_dir / 'DEBIAN'
            debian_dir.mkdir(exist_ok=True)
            
            # Copy control files
            control_src = self.project_root / 'packaging' / 'deb'
            for control_file in ['control', 'postinst', 'prerm', 'postrm']:
                src_file = control_src / control_file
                if src_file.exists():
                    shutil.copy2(src_file, debian_dir / control_file)
                    # Make scripts executable
                    if control_file != 'control':
                        os.chmod(debian_dir / control_file, 0o755)
            
            # Create application directories
            app_dir = pkg_dir / 'usr' / 'share' / 'topdeck'
            app_dir.mkdir(parents=True, exist_ok=True)
            
            # Copy application files
            shutil.copytree(self.project_root / 'src', app_dir / 'src')
            shutil.copytree(self.project_root / 'packaging', app_dir / 'packaging')
            
            # Copy executables (including fixed CLI dispatcher)
            for executable in ['topdeck', 'topdeck-config', 'topdeck-config-cli',
                             'topdeck-config-gui', 'topdeck-setup-wizard', 'topdeck-config-validator']:
                src_file = self.project_root / executable
                if src_file.exists():
                    shutil.copy2(src_file, app_dir / executable)
                    os.chmod(app_dir / executable, 0o755)
                    print(f"   ✅ Included: {executable}")
                else:
                    print(f"   ⚠️  Warning: {executable} not found")
            
            # Copy documentation
            for doc_file in ['README.md', 'LICENSE', 'CHANGELOG.md']:
                src_file = self.project_root / doc_file
                if src_file.exists():
                    doc_dir = pkg_dir / 'usr' / 'share' / 'doc' / 'topdeck'
                    doc_dir.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, doc_dir / doc_file)
            
            # Build the package
            subprocess.run(['dpkg-deb', '--build', str(pkg_dir)], 
                         cwd=build_dir, check=True)
            
            # Move to dist directory
            deb_file = build_dir / f"{self.package_name}_{self.version}_all.deb"
            if deb_file.exists():
                shutil.move(str(deb_file), str(self.project_root / 'dist'))
                print("✅ Debian package built successfully")
                return True
            else:
                print("❌ Debian package file not found")
                return False
                
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build Debian package: {e}")
            return False
        except Exception as e:
            print(f"❌ Error building Debian package: {e}")
            return False
    
    def build_rpm(self):
        """Build RPM package"""
        print("📦 Building RPM package...")
        
        try:
            # Check if rpmbuild is available
            subprocess.run(['rpmbuild', '--version'], 
                         capture_output=True, check=True)
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("❌ rpmbuild not found. Install rpm-build package.")
            return False
        
        try:
            build_dir = self.project_root / 'packaging' / 'build' / 'rpm'
            build_dir.mkdir(parents=True, exist_ok=True)
            
            # Create RPM build structure
            for subdir in ['BUILD', 'RPMS', 'SOURCES', 'SPECS', 'SRPMS']:
                (build_dir / subdir).mkdir(exist_ok=True)
            
            # Create source tarball
            source_dir = build_dir / 'SOURCES'
            tarball_name = f"{self.package_name}-{self.version}.tar.gz"
            
            # Create temporary directory for source
            with tempfile.TemporaryDirectory() as temp_dir:
                temp_path = Path(temp_dir)
                source_path = temp_path / f"{self.package_name}-{self.version}"
                source_path.mkdir()
                
                # Copy source files
                shutil.copytree(self.project_root / 'src', source_path / 'src')
                shutil.copytree(self.project_root / 'packaging', source_path / 'packaging')
                
                # Copy executables and docs
                for item in ['topdeck', 'topdeck-config', 'topdeck-config-cli', 
                           'topdeck-config-gui', 'topdeck-setup-wizard', 'topdeck-config-validator',
                           'README.md', 'LICENSE', 'CHANGELOG.md']:
                    src_file = self.project_root / item
                    if src_file.exists():
                        if src_file.is_file():
                            shutil.copy2(src_file, source_path / item)
                        else:
                            shutil.copytree(src_file, source_path / item)
                
                # Create tarball
                subprocess.run(['tar', '-czf', str(source_dir / tarball_name), 
                              f"{self.package_name}-{self.version}"], 
                             cwd=temp_path, check=True)
            
            # Copy spec file
            spec_src = self.project_root / 'packaging' / 'rpm' / 'topdeck.spec'
            spec_dst = build_dir / 'SPECS' / 'topdeck.spec'
            shutil.copy2(spec_src, spec_dst)
            
            # Build RPM
            subprocess.run(['rpmbuild', '--define', f'_topdir {build_dir}', 
                          '-ba', str(spec_dst)], check=True)
            
            # Move RPM to dist directory
            rpm_files = list((build_dir / 'RPMS').rglob('*.rpm'))
            for rpm_file in rpm_files:
                shutil.move(str(rpm_file), str(self.project_root / 'dist'))
            
            print("✅ RPM package built successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build RPM package: {e}")
            return False
        except Exception as e:
            print(f"❌ Error building RPM package: {e}")
            return False
    
    def build_tarball(self):
        """Build generic tarball package"""
        print("📦 Building tarball package...")
        
        try:
            build_dir = self.project_root / 'packaging' / 'build' / 'tarball'
            build_dir.mkdir(parents=True, exist_ok=True)
            
            # Create package directory
            pkg_name = f"{self.package_name}-{self.version}"
            pkg_dir = build_dir / pkg_name
            
            if pkg_dir.exists():
                shutil.rmtree(pkg_dir)
            pkg_dir.mkdir()
            
            # Copy source files
            shutil.copytree(self.project_root / 'src', pkg_dir / 'src')
            shutil.copytree(self.project_root / 'packaging', pkg_dir / 'packaging')
            
            # Copy executables
            for executable in ['topdeck', 'topdeck-config', 'topdeck-config-cli', 
                             'topdeck-config-gui', 'topdeck-setup-wizard', 'topdeck-config-validator']:
                src_file = self.project_root / executable
                if src_file.exists():
                    shutil.copy2(src_file, pkg_dir / executable)
                    os.chmod(pkg_dir / executable, 0o755)
            
            # Copy documentation and configuration
            for item in ['README.md', 'LICENSE', 'CHANGELOG.md', 'requirements.txt', 
                        'setup.py', 'pyproject.toml']:
                src_file = self.project_root / item
                if src_file.exists():
                    shutil.copy2(src_file, pkg_dir / item)
            
            # Copy installation script
            install_script = self.project_root / 'packaging' / 'scripts' / 'universal-install.sh'
            if install_script.exists():
                shutil.copy2(install_script, pkg_dir / 'install.sh')
                os.chmod(pkg_dir / 'install.sh', 0o755)
            
            # Copy uninstall script
            uninstall_script = self.project_root / 'packaging' / 'scripts' / 'uninstall.sh'
            if uninstall_script.exists():
                shutil.copy2(uninstall_script, pkg_dir / 'uninstall.sh')
                os.chmod(pkg_dir / 'uninstall.sh', 0o755)
            
            # Create tarball
            tarball_path = self.project_root / 'dist' / f"{pkg_name}.tar.gz"
            subprocess.run(['tar', '-czf', str(tarball_path), pkg_name], 
                         cwd=build_dir, check=True)
            
            print("✅ Tarball package built successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to build tarball package: {e}")
            return False
        except Exception as e:
            print(f"❌ Error building tarball package: {e}")
            return False
    
    def build_all(self):
        """Build all package types"""
        print("🚀 Building all TopDeck packages...")
        print("=" * 50)
        
        self.clean_build_dirs()
        
        results = {
            'deb': self.build_deb(),
            'rpm': self.build_rpm(),
            'tarball': self.build_tarball()
        }
        
        print("\n" + "=" * 50)
        print("📊 Build Results:")
        
        success_count = 0
        for pkg_type, success in results.items():
            status = "✅ SUCCESS" if success else "❌ FAILED"
            print(f"   {pkg_type.upper()}: {status}")
            if success:
                success_count += 1
        
        print(f"\n📦 {success_count}/{len(results)} packages built successfully")
        
        if success_count > 0:
            print(f"📁 Packages available in: {self.project_root / 'dist'}")
            
            # List built packages
            dist_dir = self.project_root / 'dist'
            if dist_dir.exists():
                packages = list(dist_dir.glob('*'))
                if packages:
                    print("\n📋 Built packages:")
                    for pkg in packages:
                        size = pkg.stat().st_size / (1024 * 1024)  # MB
                        print(f"   - {pkg.name} ({size:.1f} MB)")
        
        return success_count == len(results)

def main():
    parser = argparse.ArgumentParser(description='Build TopDeck packages')
    parser.add_argument('--type', choices=['deb', 'rpm', 'tarball', 'all'], 
                       default='all', help='Package type to build')
    parser.add_argument('--clean', action='store_true', 
                       help='Clean build directories before building')
    
    args = parser.parse_args()
    
    builder = TopDeckPackageBuilder()
    
    print("TopDeck Package Builder")
    print("======================")
    print(f"Version: {builder.version}")
    print(f"Project: {builder.project_root}")
    print("")
    
    if args.clean:
        builder.clean_build_dirs()
    
    success = True
    
    if args.type == 'deb':
        success = builder.build_deb()
    elif args.type == 'rpm':
        success = builder.build_rpm()
    elif args.type == 'tarball':
        success = builder.build_tarball()
    elif args.type == 'all':
        success = builder.build_all()
    
    if not success:
        print("\n❌ Build failed!")
        sys.exit(1)
    else:
        print("\n🎉 Build completed successfully!")

if __name__ == '__main__':
    main()
