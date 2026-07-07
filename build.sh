#!/bin/bash
rm -rf build
mkdir -p build/debug
cmake -DCMAKE_BUILD_TYPE=Debug -DCMAKE_INSTALL_PREFIX=$HOME/local -DQL_ENABLE_PARALLEL_UNIT_TEST_RUNNER=ON --install-prefix=$HOME/local -S . -B build/debug
cmake --build ./build/debug  -j14
cmake --install ./build/debug

# ./autogen.sh
# ./configure --with-boost-include=/opt/homebrew/include/ \
#             --prefix=${HOME}/local/ \
#             --enable-parallel-unit-test-runner \
#             CXXFLAGS='-O2 -stdlib=libc++ -mmacosx-version-min=10.9' \
#             LDFLAGS='-stdlib=libc++ -mmacosx-version-min=10.9'
# make -j14
# make install
