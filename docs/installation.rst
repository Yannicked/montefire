Installation
============

Requirements
------------

* Python 3.10+

Using uv (Recommended)
----------------------

PensioenCalc uses ``uv`` for dependency management.

Clone the repository::

    git clone https://github.com/yourusername/pensioencalc.git
    cd pensioencalc

Install dependencies::

    uv sync

Run tests::

    uv run pytest

Development Installation
------------------------

For development work::

    uv sync --all-extras
    uv run pytest

Alternative Installation
------------------------

If ``uv`` is not available::

    pip install -e .