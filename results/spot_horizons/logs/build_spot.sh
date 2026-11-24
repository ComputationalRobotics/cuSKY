#!/bin/bash
set -eu
source /etc/profile.d/lmod.sh; module load gcc/12.2.0-fasrc01
E=$HOME/spot-env; S=$HOME/spot-src/SPOT/SPOT/PYTHON
cd $S; mkdir -p build; cd build
$E/bin/cmake .. -DPYTHON_EXECUTABLE=$E/bin/python -DCMAKE_PREFIX_PATH=$E -DCMAKE_C_COMPILER=$(which gcc) -DCMAKE_CXX_COMPILER=$(which g++) 2>&1 | tail -6
make -j 8 2>&1 | tail -4
ls -la $S/build/*.so
cd $HOME/spot-src/SPOT && $E/bin/python -c "import sys; sys.path.insert(0, 'SPOT/PYTHON/build'); import CSTSS_Python_pybind; print('import ok', CSTSS_Python_pybind.__file__)"
