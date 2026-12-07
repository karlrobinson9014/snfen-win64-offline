@echo off
rem Self-test: enhances the bundled sample into .\out_test
cd /d "%~dp0"
call run.bat samples --out out_test --viz
if errorlevel 1 (echo SELF-TEST FAILED & exit /b 1)
echo SELF-TEST OK - see out_test\
