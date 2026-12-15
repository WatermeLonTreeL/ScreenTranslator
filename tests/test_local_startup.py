from pathlib import Path


def test_local_start_script_runs_from_project_directory():
    script = Path("start.bat").read_text(encoding="utf-8")

    assert 'cd /d "%~dp0"' in script
    assert "python main.py" in script
    assert "pip install -r requirements.txt" in script


def test_paddleocr_runtime_dependencies_are_declared():
    requirements = Path("requirements.txt").read_text(encoding="utf-8")

    assert "scikit-image" in requirements
    assert "pyclipper" in requirements
    assert "lmdb" in requirements


def test_numpy_is_pinned_to_the_opencv_compatible_abi():
    requirements = Path("requirements.txt").read_text(encoding="utf-8")

    assert "numpy>=1.26.0,<2.0" in requirements
