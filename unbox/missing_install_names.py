"""
Finding missing install names

For doing things like:

>>> from unbox import print_missing_names
>>> import unbox
>>> print_missing_names(unbox)
bs4
requests

Note: These missing dependencies are real, unpurpose, but don't affect you.

You can get the set of missing install names as well as the set of install names
that are not used.

What does this mean?

Install names are those you have declared you needed to install the packages: the
``[project] dependencies`` of your ``pyproject.toml``, or the ``[options]
install_requires`` of your ``setup.cfg`` if that's what you use. Both are read
(``pyproject.toml`` first) -- see ``find_install_names``.

Why are the missing or unused? It has to do with imports. If you declared you needed a
package to be installed (a dependency) but never import it, it's unused.
More importantly, if you use (that is import) a package, but haven't listed it in the
names to be installed, that's a problem for your users.

There's several problems to solve here (and you have function here to solve them).

One problem: finding the names that are imported. That's solved by ``import_for`` and
the many subfunctions like ``import_for.third_party``.

Another problem is that the names that are imported are not necessarily the names that
should be installed.
For example, you ``import sklearn`` but you ``pip install scikit-learn``.
That's annoying. So we need a mapping between import names and install names.

So we provide a default mapping (which we will expand as users notify us, or we
encounter more of those aggravating cases.

That said, we provide ways for users to specify their own map.

You can specify an explicit mapping from import name to install name in the form of a
dict or any other valid ``Mapping`` instance. You can also add a
``IMPORT_TO_INSTALL_NAME_MAP_FILE`` environmental variable pointing to a JSON file path
that will be used if this explicit mapping is not given.
If you do none of those, the system will use the default mapping, which is expressed by
the ``unbox/data/dflt_import_to_install_name_map.json`` file in the packaged data.

Besides the import vs install name discrepency, there are other reasons you may want
to specify your own map.
You may want to depend on a particular version of a third-party package,
or ensure that the version is greater than a minimum version. So the import names
you extracted need to be mapped to a fuller specification. For example, instead
of just requiring ``numpy`` you may want to have ``numpy >= 1.3`` in your
``setup.cfg`` or ``requirements.txt``.

"""

# TODO: Better handling of the pkg -> file -> names mesh
# TODO Get-it-done pressures made module an interface mess. Rethink. Refactor.

import os
import re
from pathlib import Path
from collections import namedtuple
from typing import Optional, Union
from collections.abc import Iterable, Mapping, Callable, Iterator
import json
from types import ModuleType

from unbox.base import files, data_files
from unbox import IMPORT_NAMES, imports_for, NAMES, INSTALL_NAMES, ROOT
from config2py import ConfigStore, ConfigReader
from xdol import SetupCfgReader

name_map_envvar = "IMPORT_TO_INSTALL_NAME_MAP_FILE"

# import to install name: What requirement should be used for a given import name?
DFLT_NAME_MAP_FILE = str(data_files / "dflt_import_to_install_name_map.json")

import_to_install_name_map_file = os.getenv(name_map_envvar, DFLT_NAME_MAP_FILE)

with open(import_to_install_name_map_file) as fp:
    dflt_import_to_install_name_map = json.load(fp)


def get_import_names(
    import_names: IMPORT_NAMES, imports_finder=imports_for.third_party
) -> NAMES:
    """
    Get the import names from the given input.

    Args:
        import_names: The input import names, which can be a string, an iterable,
            or a module/package object.
        imports_finder: A function to find imports in the given input.

    Returns:
        A set of import names.
    """
    if isinstance(import_names, str) or not isinstance(import_names, Iterable):
        return imports_finder(import_names)
    else:
        assert isinstance(import_names, Iterable)
        return import_names


def get_import_to_install_name_map(import_to_install_name_map):
    if import_to_install_name_map is None:
        import_to_install_name_map = dflt_import_to_install_name_map
    assert isinstance(import_to_install_name_map, Mapping), (
        f"Not a mapping: {import_to_install_name_map}"
    )
    return import_to_install_name_map


def map_if_found(mapping: Mapping, to_map: Iterable, strict=False):
    # return [mapping[x] if x in to_map else x for x in mapping]
    for x in to_map:
        if x in mapping:
            yield mapping[x]
        else:
            if not strict:
                yield x
            else:
                raise AssertionError(f"{x} not in mapping")


def install_names_for_imports(
    import_names: IMPORT_NAMES,
    import_to_install_name_map: dict | None = None,
    strict=False,
    *,
    imports_finder: Callable[[ROOT], NAMES] = imports_for.third_party,
) -> set:
    """
    Get a set of install names, i.e. names that are used in ``pip install PKG_NAME``.

    There are a few use cases for this.

    First, the install names can be different from the names that are used to import
    a package. For example, you ``import sklearn`` but you ``pip install scikit-learn``.

    Secondly, you may want to depend on a particular version of a third-party package,
    or ensure that the version is greater than a minimum version. So the import names
    you extracted need to be mapped to a fuller specification. For example, instead
    of just requiring ``numpy`` you may want to have ``numpy >= 1.3`` in your
    ``setup.cfg`` or ``requirements.txt``.

    :param import_names: An iterable of import names, or a module, package,
        or filepath/folderpath thereof, to be able to extract them
    :param import_to_install_name_map: A dict mapping import names (keys) to install
        names
    :param strict: Whether to assert that all import_names are in the map
    :param imports_finder: How to extract import names when ``import_names`` is a
        module/package/path rather than an iterable of names. Defaults to
        ``imports_for.third_party`` (every module under the root); pass
        ``imports_for.runtime`` to leave out imports made only by the package's tests.
    :return:
    """
    import_names = get_import_names(import_names, imports_finder)
    import_to_install_name_map = get_import_to_install_name_map(
        import_to_install_name_map
    )
    return set(map_if_found(import_to_install_name_map, import_names, strict))


def pkg_root_dir_name(pkg):
    return Path(pkg.__file__).parent.name


def _parse_dependency_list(dependency_string: str) -> Iterator[str]:
    """Parse a dependency list string into individual dependencies.

    Args:
        dependency_string: Multi-line or comma-separated dependency string

    Yields:
        Individual dependency strings, stripped of whitespace

    Example:
        >>> deps = '''
        ...     requests>=2.0
        ...     numpy
        ...     pandas>=1.0,<2.0
        ... '''
        >>> list(_parse_dependency_list(deps))
        ['requests>=2.0', 'numpy', 'pandas>=1.0,<2.0']
    """
    for line in dependency_string.strip().splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            yield line.rstrip()  # Extra safety to remove any trailing whitespace


def dependencies_from_setup_configs_content(
    setup_cfg_content: str,
) -> Iterator[str]:
    """Extract dependencies from a single setup.cfg file content.

    Args:
        setup_cfg_content: The text content of a setup.cfg file

    Yields:
        Individual dependency strings
    """
    from config2py.s_configparser import postprocess_ini_section_items
    from collections import ChainMap

    configs = ConfigReader(setup_cfg_content)

    # Try to get install_requires from options section first
    options_section = configs.get("options", {})
    if options_section:
        # Use postprocess to handle multiline values properly
        processed_options = dict(postprocess_ini_section_items(options_section))
        install_requires = processed_options.get("install_requires", "")
    else:
        install_requires = ""

    # If not found in options, try other sections
    if not install_requires:
        install_requires = ChainMap(*configs.values()).get("install_requires", "")
        if install_requires and install_requires.startswith("\n"):
            # Apply postprocessing if it's a multiline string
            install_requires = list(
                postprocess_ini_section_items([("install_requires", install_requires)])
            )[0][1]

    # Handle both string and list cases
    if isinstance(install_requires, list):
        yield from install_requires
    elif isinstance(install_requires, str) and install_requires:
        yield from _parse_dependency_list(install_requires)


FolderPath = Union[str, Path]
Content = str


def dependencies_from_setup_configs(
    setup_configs: FolderPath | Mapping[str, Content] | Iterable[Content],
) -> Iterator[str]:
    """Generate all dependencies from a mapping of setup.cfg files.

    Args:
        setup_configs: Mapping of filepath to setup.cfg file contents

    Yields:
        Individual dependency strings from all setup.cfg files

    Example:
        >>> configs = {
        ...     'proj1/setup.cfg': '[options]\\ninstall_requires =\\n    requests\\n    numpy>=1.20'
        ... }
        >>> list(dependencies_from_setup_configs(configs))
        ['requests', 'numpy>=1.20']
    """
    if isinstance(setup_configs, (str, Path)):
        setup_configs = SetupCfgReader(setup_configs)
    if isinstance(setup_configs, Mapping):
        setup_configs_mappings = setup_configs
        setup_configs = setup_configs_mappings.values()
    for content in setup_configs:
        yield from dependencies_from_setup_configs_content(content)


def module_requirements_according_to_setupcfg(pkg) -> NAMES | Iterator[str] | None:
    """Get dependencies from setup.cfg file(s).

    Args:
        pkg: Can be:
            - A module/package object
            - A string path to setup.cfg or directory containing it
            - A Mapping of {filepath: setup.cfg_content} for batch processing

    Returns:
        List of dependency strings for single files, Iterator for Mappings, None if not found

    Example:
        >>> # For batch processing multiple setup.cfg contents:
        >>> configs = {
        ...     'proj1/setup.cfg': '[options]\\ninstall_requires =\\n    requests\\n    numpy>=1.20'
        ... }
        >>> list(module_requirements_according_to_setupcfg(configs))
        ['requests', 'numpy>=1.20']
    """
    # Handle Mapping input for batch processing
    if isinstance(pkg, Mapping) or not isinstance(pkg, (str, ModuleType)):
        return dependencies_from_setup_configs(pkg)

    # Handle single package/path
    cfg_path = get_setupcfg_path(pkg)

    if cfg_path and os.path.isfile(cfg_path):
        with open(cfg_path) as fp:
            content = fp.read()
        return list(dependencies_from_setup_configs_content(content))

    return None


class ProbablyPythonPathError(ValueError):
    """To raise when a module requested is probably not on the python path"""


# Files that identify a project root when a caller points at one directly.
_PROJECT_FILENAMES = ("pyproject.toml", "setup.cfg", "setup.py")


def _get_project_file_path(x, filename: str) -> str | None:
    """Flexible search for a project file (``filename``) belonging to ``x``.

    ``x`` can be a module/package object, or a path to a project folder, to a
    package's ``__init__.py``, or to a project file. Returns ``None`` when no
    candidate location could be determined.

    This is the general form of the public ``get_setupcfg_path`` and
    ``get_pyproject_path``.
    """
    if isinstance(x, ModuleType):
        if x.__file__ is None:
            raise ProbablyPythonPathError(
                f"Sorry, but this module type ({x}) didn't have a __file__: "
                "This often happens when you're pointing to a namespace module or "
                "builtin. If it's not a builtin, it's probably that you don't have the "
                "package on your python path."
            )
        return str(Path(x.__file__).parent.parent / filename)
    elif isinstance(x, str):
        path = Path(x)
        if path.is_dir():
            if (path / filename).is_file():  # proj/<filename>
                return str(path / filename)
            elif (path.parent / filename).is_file():  # proj/proj
                return str(path.parent / filename)
        elif path.name.endswith("__init__.py"):
            return str(path.parent.parent / filename)
        elif path.name == filename:
            return str(path)
        elif path.name in _PROJECT_FILENAMES:
            # Pointed at a *different* project file (e.g. setup.cfg while we're
            # looking for pyproject.toml): resolve filename next to it.
            return str(path.parent / filename)
        else:
            raise AssertionError(f"Can't find {filename} for {path.name=}")
    return None


def get_setupcfg_path(x) -> str | None:
    """Flexible search for the ``setup.cfg`` path for an object x

    >>> import unbox
    >>> get_setupcfg_path(unbox).endswith('setup.cfg')
    True
    """
    return _get_project_file_path(x, "setup.cfg")


def get_pyproject_path(x) -> str | None:
    """Flexible search for the ``pyproject.toml`` path for an object x

    >>> import unbox
    >>> get_pyproject_path(unbox).endswith('pyproject.toml')
    True
    """
    return _get_project_file_path(x, "pyproject.toml")


def get_module_obj(module) -> ModuleType:
    if isinstance(module, str):
        module = __import__(module)
    if not isinstance(module, ModuleType):
        import inspect

        module = inspect.getmodule(module)
    return module


# Simple version
# def module_requirements_according_to_setupcfg(module):
#     """Get the list of required packages for the module, taken from setup.cfg file"""
#     module = get_module_obj(module)
#     s = ConfigStore(module_to_setup_cfg_filepath(module))
#     return list(filter(None, s['options']['install_requires'].split('\n')))


install_requires_of_module = (
    module_requirements_according_to_setupcfg  # backcompa alias
)

install_names_from_setup_cfg_file = install_requires_of_module  # backcompa alias


# The PEP 621 (pyproject.toml) counterparts of the setup.cfg readers above ##############

Extras = Union[bool, Iterable[str]]


def dependencies_from_pyproject_content(
    pyproject_content: str, *, extras: Extras = False
) -> Iterator[str]:
    """Extract the declared dependencies from ``pyproject.toml`` text (PEP 621).

    By default only the required ``[project] dependencies`` are yielded:

    >>> content = '''
    ... [project]
    ... name = "proj"
    ... dependencies = ["requests", "numpy>=1.20"]
    ... [project.optional-dependencies]
    ... dev = ["pytest>=7.0"]
    ... docs = ["sphinx"]
    ... '''
    >>> list(dependencies_from_pyproject_content(content))
    ['requests', 'numpy>=1.20']

    Pass ``extras=True`` to also yield every ``[project.optional-dependencies]``
    group, or an iterable of group names to pick specific ones:

    >>> list(dependencies_from_pyproject_content(content, extras=True))
    ['requests', 'numpy>=1.20', 'pytest>=7.0', 'sphinx']
    >>> list(dependencies_from_pyproject_content(content, extras=['dev']))
    ['requests', 'numpy>=1.20', 'pytest>=7.0']

    Absent or empty sections simply yield nothing (note that ``[build-system]
    requires`` are build-time requirements, not dependencies, so are ignored):

    >>> list(dependencies_from_pyproject_content(
    ...     '[build-system]\\nrequires = ["hatchling"]'
    ... ))
    []
    """
    # tomllib is in the standard library as of py3.11 -- which is why this package
    # declares requires-python >= 3.11. (Using the tomli backport instead would
    # introduce a third-party import name into unbox's own dependency analysis.)
    import tomllib

    project = tomllib.loads(pyproject_content).get("project", None) or {}
    yield from project.get("dependencies", None) or ()
    if extras:
        optional = project.get("optional-dependencies", None) or {}
        groups = optional if extras is True else extras
        for group in groups:
            yield from optional.get(group, None) or ()


def module_requirements_according_to_pyproject(
    pkg, *, extras: Extras = False
) -> NAMES | None:
    """Get dependencies from a package's ``pyproject.toml``.

    Args:
        pkg: A module/package object, or a path to a project folder, a package's
            ``__init__.py``, or a ``pyproject.toml`` file.
        extras: Whether to also include ``[project.optional-dependencies]``
            (see ``dependencies_from_pyproject_content``).

    Returns:
        The list of dependency strings, or ``None`` if there is no
        ``pyproject.toml`` to read, or it does not declare the dependencies (no
        ``[project]`` table, or ``dependencies`` listed as ``dynamic``) -- so that
        callers can fall back to another source (see ``find_install_names``).
    """
    import tomllib

    path = get_pyproject_path(pkg)
    if path and os.path.isfile(path):
        with open(path, encoding="utf-8") as fp:
            content = fp.read()
        project = tomllib.loads(content).get("project", None)
        if not project or "dependencies" in (project.get("dynamic", None) or ()):
            return None  # declared elsewhere (setup.cfg, setup.py)
        return list(dependencies_from_pyproject_content(content, extras=extras))
    return None


install_names_from_pyproject_file = (
    module_requirements_according_to_pyproject  # symmetry alias
)

#: Sources of declared install names, tried in order by ``find_install_names``.
DFLT_INSTALL_NAMES_FINDERS = (
    module_requirements_according_to_pyproject,
    install_names_from_setup_cfg_file,
)


def find_install_names(pkg, *, finders=DFLT_INSTALL_NAMES_FINDERS) -> NAMES:
    """Find the install names (dependencies) a package declares.

    Tries ``pyproject.toml`` (PEP 621 ``[project] dependencies``) first, then
    falls back to ``setup.cfg`` (``[options] install_requires``) for legacy
    projects.

    :param pkg: An imported package, or a path to one.
    :param finders: The sources to try, in order. Each is called with ``pkg``
        and should return ``None`` when it has nothing to say.
    :raises ValueError: if none of the ``finders`` found any declared names.
    """
    for finder in finders:
        install_names = finder(pkg)
        if install_names is not None:
            return install_names
    raise ValueError(f"Can't find install names for {pkg=}")


def get_install_names(
    install_names: INSTALL_NAMES,
    install_names_finder: Callable[[ROOT], NAMES] = find_install_names,
) -> NAMES:
    if isinstance(install_names, str) or not isinstance(install_names, Iterable):
        return install_names_finder(install_names)
    else:
        assert isinstance(install_names, Iterable)
        return install_names


_REQ_NAME_RE = re.compile(r"^\s*([A-Za-z0-9._-]+)")


def _dist_name(requirement: str) -> str:
    """Extract the bare distribution name from a PEP 508 requirement specifier.

    >>> _dist_name('dol>=0.3.49')
    'dol'
    >>> _dist_name('pandas>=1.0,<2.0')
    'pandas'
    >>> _dist_name('numpy')
    'numpy'
    >>> _dist_name('tomli ; python_version < "3.11"')
    'tomli'
    """
    m = _REQ_NAME_RE.match(requirement)
    return m.group(1) if m else requirement.strip()


def _normal_name(name: str) -> str:
    """A distribution name in its normal form (PEP 503), for comparing spellings.

    >>> _normal_name('Typing_Extensions'), _normal_name('SoundFile')
    ('typing-extensions', 'soundfile')
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def dependency_diff(
    install_names: INSTALL_NAMES,
    import_names: IMPORT_NAMES = None,
    import_to_install_name_map: dict | None = None,
    strict=False,
    install_names_finder: Callable[[ROOT], NAMES] = find_install_names,
    *,
    imports_finder: Callable[[ROOT], NAMES] = imports_for.third_party,
):
    """Diff declared install names against the install names the imports call for.

    See ``dependency_diff_for_pkg``, which is the same thing for a package.

    :param imports_finder: How to extract import names from ``import_names`` when it
        is a module/package/path. Defaults to ``imports_for.third_party``; pass
        ``imports_for.runtime`` to leave out imports made only by the package's tests.
    """
    # Note: declared requirements carry PEP 508 version specifiers and markers
    # (e.g. 'dol>=0.3.49'), while the import-derived names are bare ('dol').
    # They must be normalized to bare distribution names before being diffed,
    # or every pinned dependency is falsely reported as missing.
    install_names = {
        _dist_name(x) for x in get_install_names(install_names, install_names_finder)
    }
    install_names_needed_for_imports = set(
        install_names_for_imports(
            import_names,
            import_to_install_name_map,
            strict,
            imports_finder=imports_finder,
        )
    )
    # Compared in their normal form ('typing_extensions' is 'typing-extensions',
    # 'SoundFile' is 'soundfile'), reported as spelled
    declared = {_normal_name(x) for x in install_names}
    needed = {_normal_name(x) for x in install_names_needed_for_imports}
    missing_install_names = {
        x for x in install_names_needed_for_imports if _normal_name(x) not in declared
    }
    unused_install_names = {x for x in install_names if _normal_name(x) not in needed}
    return missing_install_names, unused_install_names


def dependency_diff_for_pkg(
    pkg,
    import_to_install_name_map: dict | None = None,
    strict=False,
    install_names_finder: Callable[[ROOT], NAMES] = find_install_names,
    *,
    exclude_tests: bool = False,
):
    r"""
    Get the imported names that are not declared to be installed those names declared
    to be installed that are not actually imported.

    :param pkg: An imported package or path to one.
    :param import_to_install_name_map: The mapping between import names and install
    names. This is because import names are not always what you need/want to install.

    Options (you won't have to deal with most of the time):

    :param strict: Whether you want to allow only those names that are explicitly
    declared in ``import_to_install_name_map`` or not. (Default is False).
    :param install_names_finder: A function that takes the package and finds the
    declared install names (by default looks in ``pyproject.toml``, then
    ``setup.cfg``, but you can make it look for ``requirements.txt``, or where-ever).
    :param exclude_tests: Whether to ignore the imports made only by the package's
    own tests (an in-package ``tests/``, ``test_*.py``, ``conftest.py``: see
    ``unbox.DFLT_TEST_MODULE_PATTERNS``). Those imports (``pytest``, ``hypothesis``,
    ...) are needed to *develop* the package, not to *run* it, so counting them
    reports them as missing *install* requirements. Default is ``False``, which
    keeps the historical (whole-source-tree) behavior.
    :return: The {import_names - install_names} and {install_names - import_names} sets.

    The typical use would be when you want to add missing dependencies in your
    install instructions. You would then do:

    >>> import unbox
    >>> missing =  dependency_diff_for_pkg(unbox)[0]
    >>> print(*sorted(missing), sep='\n')
    bs4
    requests

    Note: These packages were purposely omitted in the install instructions of
    ``unbox`` because they're only needed in the internal module
    ``_acquire_builtin_names`` that is for development purporses only.

    """
    if isinstance(pkg, str):
        pkg = __import__(pkg)
    missing_install_names, unused_install_names = dependency_diff(
        install_names=pkg,
        import_names=pkg,
        import_to_install_name_map=import_to_install_name_map,
        strict=strict,
        install_names_finder=install_names_finder,
        imports_finder=(
            imports_for.runtime if exclude_tests else imports_for.third_party
        ),
    )
    missing_install_names = missing_install_names - {pkg_root_dir_name(pkg)}

    MissingInstallNames = namedtuple("MissingInstallNames", ["missing", "unused"])
    return MissingInstallNames(missing_install_names, unused_install_names)


def print_missing_names(
    pkg,
    import_to_install_name_map: dict | None = None,
    strict=False,
    install_names_finder: Callable[[ROOT], NAMES] = find_install_names,
    *,
    exclude_tests: bool = False,
):
    """
    See ``dependency_diff_for_pkg`` for more info (including ``exclude_tests``).

    >>> import unbox
    >>> print_missing_names(unbox)
    bs4
    requests

    """
    missing_install_names, unused_install_names = dependency_diff_for_pkg(
        pkg=pkg,
        import_to_install_name_map=import_to_install_name_map,
        strict=strict,
        install_names_finder=install_names_finder,
        exclude_tests=exclude_tests,
    )
    print(*sorted(missing_install_names), sep="\n")
