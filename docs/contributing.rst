contributing
============

Contributions are welcome.

Development
------------

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests with ``uv run pytest``
5. Submit a pull request

Code Style
----------

* Follow PEP 8
* Use type hints
* Write docstrings for public functions
* Add tests for new functionality

Testing
--------

Run the test suite::

    uv run pytest

Run with coverage::

    uv run pytest --cov=. --cov-report=html