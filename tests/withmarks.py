# Save Garage - Copyright (C) 2026 NotHGM - GNU GPL v3 with the additional terms in NOTICE; see LICENSE.
"""For the test files that compare a look with a console save or with the write of an older version: the looks with their
skin marks, as with "Leave out the skin marks" unticked. 1.71.0 leaves the marks out by default (charlooks.marks_out),
tests/test_skinmarks_170.py has the default."""
import synth  # noqa: F401  (puts engine on sys.path)
import charlooks as L

_default = L.marks_out


def setUpModule():
    L.marks_out = lambda p: False


def tearDownModule():
    L.marks_out = _default
