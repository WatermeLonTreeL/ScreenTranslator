from pathlib import Path


def test_pyinstaller_spec_collects_cython_utility_sources():
    spec = Path("ScreenTranslator.spec").read_text(encoding="utf-8")

    assert "collect_data_files('Cython'" in spec
    assert "includes=['Utility/*']" in spec
    assert "collect_data_files('paddleocr', include_py_files=True)" in spec
    assert "collect_all('shapely')" in spec
    assert "collect_all('pyclipper')" in spec
    assert "'imghdr'" in spec
    assert "collect_all('skimage')" in spec
    assert "collect_all('lmdb')" in spec
    assert "collect_all('rapidfuzz')" in spec
    assert "collect_all('scipy')" in spec
    assert "collect_all('paddle')" in spec
    assert "collect_all('imgaug')" in spec
    assert "collect_all('visualdl')" in spec
    assert "copy_metadata('imageio')" in spec
    assert "'scipy'" not in spec.split("excludes=[", 1)[1].split("]", 1)[0]
