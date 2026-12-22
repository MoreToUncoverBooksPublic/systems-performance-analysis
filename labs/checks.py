"""Executable checks retained when Python is run with optimization."""


def require(condition, expectation):
    if not condition:
        raise RuntimeError(f"Lab invariant failed: {expectation}")
