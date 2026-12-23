"""A pyproject.toml that does not declare the dependencies leaves them to setup.cfg."""

from unbox.missing_install_names import find_install_names

SETUP_CFG = "[metadata]\nname = proj\n\n[options]\ninstall_requires =\n    requests\n    numpy>=1.20\n"


def _project(tmp_path, pyproject):
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj" / "__init__.py").write_text("")
    (tmp_path / "pyproject.toml").write_text(pyproject)
    (tmp_path / "setup.cfg").write_text(SETUP_CFG)
    return str(tmp_path)


def test_a_build_system_only_pyproject_falls_back_to_setup_cfg(tmp_path):
    project = _project(tmp_path, '[build-system]\nrequires = ["setuptools"]\n')
    assert list(find_install_names(project)) == ["requests", "numpy>=1.20"]


def test_dynamic_dependencies_fall_back_to_setup_cfg(tmp_path):
    project = _project(
        tmp_path, '[project]\nname = "proj"\ndynamic = ["dependencies", "version"]\n'
    )
    assert list(find_install_names(project)) == ["requests", "numpy>=1.20"]


def test_declared_dependencies_still_win(tmp_path):
    project = _project(tmp_path, '[project]\nname = "proj"\ndependencies = ["dol"]\n')
    assert list(find_install_names(project)) == ["dol"]
