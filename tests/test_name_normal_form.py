"""Declared and needed install names are compared in their normal form (PEP 503)."""

from unbox.missing_install_names import dependency_diff


def test_underscore_and_hyphen_spellings_are_one_name():
    missing, unused = dependency_diff(
        install_names=["typing-extensions>=4"], import_names=["typing_extensions"]
    )
    assert (missing, unused) == (set(), set())


def test_case_differences_are_one_name():
    # the shipped map gives 'SoundFile' for 'soundfile'; declared in lower case
    missing, unused = dependency_diff(
        install_names=["soundfile"], import_names=["soundfile"]
    )
    assert (missing, unused) == (set(), set())


def test_real_differences_keep_their_spelling():
    missing, unused = dependency_diff(
        install_names=["Some_Pkg"], import_names=["other_pkg"]
    )
    assert (missing, unused) == ({"other_pkg"}, {"Some_Pkg"})
