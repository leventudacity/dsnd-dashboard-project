from pathlib import Path
from setuptools import find_packages, setup

ROOT = Path(__file__).resolve().parent
requirements = (ROOT / 'employee_events' / 'requirements.txt').read_text().splitlines()

if __name__ == '__main__':
    setup(
        name='employee_events',
        version='0.1.0',
        description='SQL Query API for employee performance data',
        packages=find_packages(),
        package_data={'employee_events': ['employee_events.db', 'requirements.txt']},
        install_requires=[line for line in requirements if line.strip()],
        python_requires='>=3.10',
    )
