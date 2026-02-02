@echo off
call "C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvarsall.bat" x64
cd /d "%~dp0"
cl /Fe:vocoder.exe main.c vocode.c error.c wave.c aiff.c riff.c extended.c fftn.c fftaux.c
