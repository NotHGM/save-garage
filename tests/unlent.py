"""An edited save without the drawing data lent to the other character for the first load (1.71.0, engine/firstload.py), as
long as the edit would have left it without: for tests that compare whole files. test_firstload_171.py tests the lending."""
import featurelib as fl
import firstload


def unlent(out, before):
    s = fl.Save(firstload.strip(out)[0])
    s.orig = before                                     # a file never gets shorter: pad to the length it had
    return s.build()
