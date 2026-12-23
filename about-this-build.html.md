# About this build

This documentation was built on **2026-12-23 16:05 UTC** from commit 84711f8 on branch master, for **unbox 0.1.16** (from pyproject.toml).

#### WARNING
The documentation and the package may be misaligned:

- The documented version (0.1.16) is behind the latest release on PyPI (0.1.17): `pip install unbox` gives newer code than these docs describe.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 84711f82b467dddcd379a03f56a82df504b1ac7b |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/unbox          |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/unbox                                                                  |
| Run          | 51376599236                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 84711f82b467dddcd379a03f56a82df504b1ac7b (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.28  |
| Sphinx   | 9.1.1   |
| docutils | 0.22.4  |
| Python   | 3.12.16 |

## Configuration as resolved

|               |                                         |
|---------------|-----------------------------------------|
| theme         | auto (Sphinx theme sphinxawesome_theme) |
| accent        | #765100                                 |
| api_generator | autosummary                             |
| ignore        | tests/, scrap/, examples/               |
| agent_outputs | true                                    |
| aggregates    | md                                      |
| ai_artifacts  | true                                    |

## Package on PyPI

Latest release: 0.1.17, newer than the documented version (0.1.16).

## Reproduce

```bash
git clone https://github.com/i2mint/unbox && cd unbox
git checkout 84711f82b467dddcd379a03f56a82df504b1ac7b
pip install "epythet==0.2.28"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
