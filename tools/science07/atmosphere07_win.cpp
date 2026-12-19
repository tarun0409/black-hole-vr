// Windows build wrapper: binary stdout, so ray records and map rasters are not newline-translated. Includes the tracer unchanged.
#include <io.h>
#include <fcntl.h>
#include <cstdio>
static int binary_stdout = (_setmode(_fileno(stdout), _O_BINARY), 0);
#include "atmosphere07.cpp"
