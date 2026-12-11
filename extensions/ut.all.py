#!/usr/bin/env python

"""
Unit tests based oy PyUnit.
"""

# Add parent directory to python search path
# ------------------------------------------
import os
import sys
from optparse      import OptionParser   # Command-line args

import unittest

#......................................................................

sys.path.insert(0,'../pytests/lib/grads')
sys.path.insert(0,'../pytests/lib')
from grads import GrADS

import ams
import bjt
import fish
import gsf
import hello
import ipc
# LATS is optional (make WITH_LATS=1): test it only if installed
HAS_LATS = os.path.isfile(os.environ.get('GADDIR','')+'/gex/liblats.gex')
if HAS_LATS:
    import lats
import mf
import orb
import tle
import shfilt

# Special case to avoid conflict with bult in "re" (regular expression)
sys.path.insert(0,'re')
import utre as re

#......................................................................

def run_all_tests(verb=2,BinDir=None,DataDir=None):
    """
    Runs all tests based on the standard *model* testing file.
    """

    print("")
    print("             Testing OpenGrADS Extensions")
    print("             ----------------------------")
    print("")

#   Assemble and run the test suite
#   -------------------------------
    load = unittest.TestLoader().loadTestsFromTestCase
    TestSuite = [ load(ams.ut), 
                  load(bjt.ut), 
                  load(fish.ut),
                  load(gsf.ut),
                  load(hello.ut),
                  load(ipc.ut),
                  load(mf.ut),
                  load(orb.ut),
                  load(tle.ut),
                  load(re.ut),
                  load(shfilt.ut),
                ]
    if HAS_LATS:
        TestSuite.append(load(lats.ut))
    all = unittest.TestSuite(TestSuite)

    Results = unittest.TextTestRunner(verbosity=verb).run(all)

#   Return number of errors+failures: skipped binaries do not count
#   ---------------------------------------------------------------
    if not Results.wasSuccessful(): 
        raise IOError('GrADS tests failed')
    else:
        print("Passed ALL unit tests")

#----------------------------------------------------------------

if __name__ == "__main__":

    print("")
    print("  Welcome to OpenGrADS Extensions Unit Tests")
    print("")

    # Run all tests: BinDir and DataDir passed as environment variables
    # GABDIR and GADSET
    # -----------------------------------------------------------------
    run_all_tests()
