// Windows build wrapper: binary stdout so map rasters and CSVs match the Linux bytes. The tracer source is unchanged.
#include <io.h>
#include <fcntl.h>
#include <cstdio>
static int binary_stdout = (_setmode(_fileno(stdout), _O_BINARY), 0);
#include "atmosphere.cpp"
