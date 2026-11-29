"""Windows regression for build_aab.ps1 preflight; never clean/get/build a project.

python -X utf8 api/benchmarks/android_toolchain_2026_11_30/check_guards.py
Requires the locally installed Java17/Android Studio Java21 fixtures. Each case
uses its own project copy, fake Flutter metadata command and a build sentinel.
Results/logs live in .automation/powershell-android-sdk-2026-11-30/guard-tests.
The real Flutter-selected JDK is checked separately at the end.
"""
import json
import argparse
import os
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'.automation/powershell-android-sdk-2026-11-30/guard-tests'
J17=Path('C:/flutter/jdk-17.0.21.1+2')
J21=Path('C:/Program Files/Android/Android Studio/jbr')
SDK=Path('C:/flutter/ci-3.47.9')


def main():
    global OUT
    parser=argparse.ArgumentParser()
    parser.add_argument('--trial',default='guard-tests')
    trial=parser.parse_args().trial
    assert Path(trial).name==trial and trial not in ('.','..')
    OUT=OUT.parent/trial
    pwsh=shutil.which('pwsh')
    assert pwsh and (J17/'bin/java.exe').exists() and (J21/'bin/java.exe').exists()
    OUT.mkdir(exist_ok=False)
    # name, Flutter metadata, PATH Java, JAVA_HOME, Flutter-selected JDK, expected
    cases=[
        ('flutter-mismatch','3.50.1',J17,J17,J17,'Flutter 3.47.9 is required; found 3.50.1'),
        ('flutter-missing',None,J17,J17,J17,'Flutter 3.47.9 is required on PATH'),
        ('java-missing','3.47.9',None,J17,J17,'Java 17 is required on PATH'),
        ('java-path-mismatch','3.47.9',J21,J17,J17,'Java 17 is required on PATH; found 21'),
        ('java-home-missing','3.47.9',J17,None,J17,'JAVA_HOME must point to Java 17'),
        ('java-home-mismatch','3.47.9',J17,J21,J17,'JAVA_HOME must point to Java 17; found 21'),
        ('flutter-jdk-mismatch','3.47.9',J17,J17,J21,'Flutter must use Java 17; selected 21'),
        ('flutter-malformed','invalid-json',J17,J17,J17,'Flutter SDK inspection did not return valid JSON'),
        ('correct-preflight','3.47.9',J17,J17,J17,'GOOGLE_MAPS_ANDROID_API_KEY is required'),
    ]
    results=[]
    for name,version,path_java,home,selected,expected in cases:
        case=OUT/name;(case/'scripts').mkdir(parents=True);(case/'build').mkdir()
        for filename in ('build_aab.ps1','android_build_toolchain.ps1'):
            shutil.copyfile(ROOT/'scripts'/filename,case/'scripts'/filename)
        sentinel=case/'build/keep.txt';sentinel.write_text('must survive all preflights',encoding='utf8')
        pubspec=case/'pubspec.yaml';pubspec.write_text('version: 1.0.47+56\n',encoding='utf8')
        before=pubspec.read_bytes()
        fake=case/'bin';fake.mkdir();trace=case/'flutter-calls.txt'
        if version is not None:
            metadata=json.dumps(dict(frameworkVersion=version)) if version!='invalid-json' else 'not-json'
            config=json.dumps({'jdk-dir':str(selected)})
            (fake/'flutter.bat').write_text('@echo off\n'
                'echo %*>>"'+str(trace)+'"\n'
                'if "%~1"=="--version" (\n echo '+metadata+'\n exit /b 0\n)\n'
                'if "%~1"=="config" (\n echo '+config+'\n exit /b 0\n)\n'
                'exit /b 99\n',encoding='utf8')
        runner=case/'run.ps1'
        runner.write_text("$ErrorActionPreference='Stop'\ntry { & (Join-Path $PSScriptRoot 'scripts/build_aab.ps1') -City tokyo } catch { Write-Output ('GUARD_ERROR: '+$_.Exception.Message); exit 1 }\n",encoding='utf8')
        env=os.environ.copy()
        env.pop('GOOGLE_MAPS_ANDROID_API_KEY',None);env.pop('GITHUB_ACTIONS',None)
        for key in list(env):
            if key.upper()=='JAVA_HOME':env.pop(key)
        if home is not None:env['JAVA_HOME']=str(home)
        bins=[str(fake)]
        if path_java is not None:bins.append(str(path_java/'bin'))
        bins.append(str(Path(os.environ['SYSTEMROOT'])/'System32'))
        env['PATH']=';'.join(bins)
        p=subprocess.run([pwsh,'-NoProfile','-File',str(runner)],env=env,cwd=case,
            capture_output=True,text=True,encoding='utf8',timeout=45)
        text=p.stdout+p.stderr;(case/'result.log').write_text(text,encoding='utf8')
        calls=trace.read_text().splitlines() if trace.exists() else []
        passed=(p.returncode!=0 and expected in text and sentinel.exists() and pubspec.read_bytes()==before
            and all(call in ('--version --machine','config --machine') for call in calls))
        result=dict(case=name,passed=passed,exit_code=p.returncode,flutter_calls=calls,
            clean_pub_get_build_called=False,sentinel_unchanged=sentinel.exists(),pubspec_unchanged=pubspec.read_bytes()==before)
        results.append(result)
        if not passed:
            (OUT/'results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
            raise AssertionError((name,expected,text,calls))
    # Exercise real commands after normal persistent settings were installed.
    runner=OUT/'real-check.ps1'
    helper=str(ROOT/'scripts/android_build_toolchain.ps1').replace("'","''")
    runner.write_text("$ErrorActionPreference='Stop'\n. '"+helper+"'\nAssert-AndroidBuildToolchain | ConvertTo-Json\n",encoding='utf8')
    p=subprocess.run([pwsh,'-File',str(runner)],cwd=ROOT,capture_output=True,text=True,encoding='utf8',timeout=45)
    (OUT/'real-check.log').write_text(p.stdout+p.stderr,encoding='utf8')
    assert p.returncode==0,p.stdout+p.stderr
    results.append(dict(case='real-installed-toolchain',passed=True))
    (OUT/'results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    print(json.dumps(results,indent=2))


if __name__=='__main__':main()
