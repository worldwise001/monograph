# Repository Coverage

[Full report](https://htmlpreview.github.io/?https://github.com/worldwise001/monograph/blob/python-coverage-comment-action-data/htmlcov/index.html)

| Name                          |    Stmts |     Miss |   Branch |   BrPart |   Cover |   Missing |
|------------------------------ | -------: | -------: | -------: | -------: | ------: | --------: |
| src/monograph/\_\_init\_\_.py |        2 |        0 |        0 |        0 |    100% |           |
| src/monograph/api.py          |       93 |        0 |       12 |        0 |    100% |           |
| src/monograph/cli.py          |       46 |        0 |        8 |        0 |    100% |           |
| src/monograph/config.py       |       19 |        0 |        0 |        0 |    100% |           |
| src/monograph/crossref.py     |       27 |        0 |       10 |        0 |    100% |           |
| src/monograph/graph.py        |       73 |        0 |       28 |        1 |     99% | 144-\>138 |
| src/monograph/library.py      |       57 |        0 |       12 |        0 |    100% |           |
| src/monograph/matching.py     |       46 |        0 |       14 |        0 |    100% |           |
| src/monograph/models.py       |       53 |        0 |        0 |        0 |    100% |           |
| src/monograph/schemas.py      |       15 |        0 |        0 |        0 |    100% |           |
| **TOTAL**                     |  **431** |    **0** |   **84** |    **1** | **99%** |           |


## Setup coverage badge

Below are examples of the badges you can use in your main branch `README` file.

### Direct image

[![Coverage badge](https://raw.githubusercontent.com/worldwise001/monograph/python-coverage-comment-action-data/badge.svg)](https://htmlpreview.github.io/?https://github.com/worldwise001/monograph/blob/python-coverage-comment-action-data/htmlcov/index.html)

This is the one to use if your repository is private or if you don't want to customize anything.

### [Shields.io](https://shields.io) Json Endpoint

[![Coverage badge](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/worldwise001/monograph/python-coverage-comment-action-data/endpoint.json)](https://htmlpreview.github.io/?https://github.com/worldwise001/monograph/blob/python-coverage-comment-action-data/htmlcov/index.html)

Using this one will allow you to [customize](https://shields.io/endpoint) the look of your badge.
It won't work with private repositories. It won't be refreshed more than once per five minutes.

### [Shields.io](https://shields.io) Dynamic Badge

[![Coverage badge](https://img.shields.io/badge/dynamic/json?color=brightgreen&label=coverage&query=%24.message&url=https%3A%2F%2Fraw.githubusercontent.com%2Fworldwise001%2Fmonograph%2Fpython-coverage-comment-action-data%2Fendpoint.json)](https://htmlpreview.github.io/?https://github.com/worldwise001/monograph/blob/python-coverage-comment-action-data/htmlcov/index.html)

This one will always be the same color. It won't work for private repos. I'm not even sure why we included it.

## What is that?

This branch is part of the
[python-coverage-comment-action](https://github.com/marketplace/actions/python-coverage-comment)
GitHub Action. All the files in this branch are automatically generated and may be
overwritten at any moment.