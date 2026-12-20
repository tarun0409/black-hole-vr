@echo off
rem Build the SCIENCE-01/09 tracer with MSVC (Visual Studio 2022 Build Tools or later). Output: tools\science09\build\atm09.exe
setlocal
set VSWHERE=%ProgramFiles(x86)%\Microsoft Visual Studio\Installer\vswhere.exe
for /f "usebackq delims=" %%i in (`"%VSWHERE%" -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath`) do set VS=%%i
if not defined VS (echo MSVC not found & exit /b 1)
call "%VS%\VC\Auxiliary\Build\vcvars64.bat" >nul || exit /b 1
cd /d "%~dp0"
if not exist build mkdir build
cl /nologo /std:c++17 /O2 /EHsc /openmp /fp:precise /W3 atmosphere09_win.cpp /Fo:build\ /Fe:build\atm09.exe
