# About this build

This documentation was built on **2026-12-23 16:38 UTC** from commit 7d0c523 on branch master, for **unbox 0.1.17** (from pyproject.toml).

#### NOTE
Nothing suggests a mismatch: the tree was clean at the commit above, and the documented version is the one on PyPI.

## Source

|                     |                                          |
|---------------------|------------------------------------------|
| Commit              | 7d0c5231a97898081c9d338fd06dfde6192fd6a3 |
| Branch              | master                                   |
| Tags at this commit | none                                     |
| Working tree        | clean                                    |
| Remote              | https://github.com/i2mint/unbox          |

## Continuous integration

|              |                                                                               |
|--------------|-------------------------------------------------------------------------------|
| Repository   | i2mint/unbox                                                                  |
| Run          | 51383738231                                                                   |
| Ref          | refs/heads/master                                                             |
| Event commit | 7d0c5231a97898081c9d338fd06dfde6192fd6a3 (in the history of the built commit) |

## Tools

|          |         |
|----------|---------|
| epythet  | 0.2.29  |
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

Latest release: 0.1.17, the same as the documented version.

## Reproduce

```bash
git clone https://github.com/i2mint/unbox && cd unbox
git checkout 7d0c5231a97898081c9d338fd06dfde6192fd6a3
pip install "epythet==0.2.29"
epythet quickstart . --ignore tests/ scrap/ examples/
```

The same data, for machines: build_info.json (schema version 1).
