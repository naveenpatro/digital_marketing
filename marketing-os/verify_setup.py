#!/usr/bin/env python
"""
Installation Verification Script
Run this to check if everything is set up correctly.
"""
import sys
import subprocess

def check_python_version():
    """Check if Python version is 3.11+"""
    version = sys.version_info
    print(f"✓ Python version: {version.major}.{version.minor}.{version.micro}")
    if version.major >= 3 and version.minor >= 11:
        return True
    else:
        print("✗ Python 3.11+ required")
        return False

def check_dependencies():
    """Check if required packages are installed"""
    required = [
        'flask',
        'flask_sqlalchemy',
        'redis',
        'rq',
        'openai'
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package)
            print(f"✓ {package} installed")
        except ImportError:
            print(f"✗ {package} NOT installed")
            missing.append(package)
    
    return len(missing) == 0

def check_redis():
    """Check if Redis is running"""
    try:
        result = subprocess.run(
            ['redis-cli', 'ping'],
            capture_output=True,
            text=True,
            timeout=2
        )
        if result.returncode == 0 and 'PONG' in result.stdout:
            print("✓ Redis is running")
            return True
        else:
            print("✗ Redis is not responding")
            return False
    except FileNotFoundError:
        print("✗ Redis CLI not found (is Redis installed?)")
        return False
    except subprocess.TimeoutExpired:
        print("✗ Redis connection timeout")
        return False
    except Exception as e:
        print(f"✗ Redis check failed: {e}")
        return False

def check_database():
    """Check if database can be initialized"""
    try:
        from app import create_app
        from app.models import db
        
        app = create_app()
        with app.app_context():
            db.create_all()
        
        print("✓ Database initialized successfully")
        return True
    except Exception as e:
        print(f"✗ Database initialization failed: {e}")
        return False

def check_env_file():
    """Check if .env file exists"""
    import os
    if os.path.exists('.env'):
        print("✓ .env file exists")
        return True
    else:
        print("! .env file not found (will use defaults)")
        print("  Copy .env.example to .env for custom configuration")
        return True  # Not critical

def main():
    """Run all checks"""
    print("=" * 60)
    print("MARKETING OS - Installation Verification")
    print("=" * 60)
    print()
    
    checks = [
        ("Python Version", check_python_version),
        ("Environment File", check_env_file),
        ("Dependencies", check_dependencies),
        ("Redis Server", check_redis),
        ("Database Setup", check_database),
    ]
    
    results = []
    for name, check_func in checks:
        print(f"\n[{name}]")
        results.append(check_func())
    
    print("\n" + "=" * 60)
    
    if all(results):
        print("✓ ALL CHECKS PASSED!")
        print("\nYou're ready to run:")
        print("  1. python seed_data.py    (populate sample data)")
        print("  2. redis-server            (in separate terminal)")
        print("  3. python worker.py        (in separate terminal)")
        print("  4. python run.py           (start web server)")
    else:
        print("✗ SOME CHECKS FAILED")
        print("\nPlease fix the issues above before running the application.")
        print("See QUICKSTART.md for help.")
    
    print("=" * 60)

if __name__ == '__main__':
    main()
