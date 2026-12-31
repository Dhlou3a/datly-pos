[app]

# (str) Title of your application
title = Datly_POS

# (str) Package name
package.name = datly_pos

# (str) Package domain (needed for android/ios packaging)
package.domain = com.amin

# (str) Source code where the main.py live
source.dir = android_src

# (list) Source files to include (let empty to include all the files)
source.include_exts = py,png,jpg,kv,atlas,db,txt,html,css,js,ttf,ico

# (list) List of inclusions using pattern matching
#source.include_patterns = assets/*,data/*.png

# (list) Source files to exclude (let empty to include nothing)
#source.exclude_exts = spec

# (list) List of directory to exclude (let empty to include nothing)
source.exclude_dirs = tests, bin, venv, .venv, __pycache__, .git, .idea, Datly_Android_SUNMI, Datly_Android_Bridge

# (str) Application versioning (method 1)
version = 1.0.0

# (list) Application requirements
# comma separated e.g. requirements = sqlite3,kivy
requirements = python3,kivy,pillow,openpyxl,requests,jnius
source.exclude_patterns = .git/*,.github/*,__pycache__/*,tests/*,bin/*,venv/*,*.spec,*.md,*.txt,*.bat,*.sh,*.ps1,*.ico,*.url,*.zip,*.rar,*.log,*.db-journal

# (str) Custom source folders for requirements
# packagelist.txt = /path/to/my/packagelist.txt

# (str) Presplash of the application
#presplash.filename = %(source.dir)s/assets/presplash.png

# (str) Icon of the application
#icon.filename = %(source.dir)s/datly_logo.png

# (str) Supported orientation (one of landscape, sensorLandscape, portrait or all)
orientation = landscape

# (list) Permissions
android.permissions = INTERNET,BLUETOOTH,USB

# (int) Android API to use
android.api = 33

# (int) Minimum API your APK will support
android.minapi = 21

# (int) Android SDK version to use
#android.sdk = 20

# (str) Android NDK version to use
android.ndk = 25c

# (bool) Use --private data storage (True) or --dir public storage (False)
#android.private_storage = True

# (str) Android NDK directory (if empty, it will be automatically downloaded)
#android.ndk_path =

# (str) Android SDK directory (if empty, it will be automatically downloaded)
#android.sdk_path =

# (str) ANT directory (if empty, it will be automatically downloaded)
#android.ant_path =

# (bool) Accept SDK license without operator input
android.accept_sdk_license = True

# (str) Logcat filters to use
android.logcat_filters = *:S python:D

# (str) python-for-android branch to use, default is master
p4a.branch = master

# (str) Android entry point, default is main.py
#android.entrypoint = org.kivy.android.PythonActivity

# (str) Android app theme, default is ok for all, NoTitleBar.Fullscreen is also
# possible.
android.apptheme = @android:style/Theme.NoTitleBar

# (list) Screen orientations
# android.wakelock = False

# (str) The Android arch to build for, choices: armeabi-v7a, arm64-v8a, x86, x86_64
android.archs = arm64-v8a

# (bool) indicates whether the screen should stay on
# (add android.wakelock = True in requirements for this to work)
android.wakelock = False

# (bool) indicates whether Android fullscreen should be enabled
android.fullscreen = 1

# (bool) indicates whether AndroidX should be enabled
android.enable_androidx = True

# (bool) indicates whether Android allowBackup should be enabled
android.allow_backup = False

# (list) copy numpy and other shared libraries to the app libs/ directory
#android.copy_libs = 1

# (str) logcat filters to use
#android.logcat_filters = *:S python:D

# (str) Android additional libraries
#android.add_libs =

# (str) Android additional Java classes
#android.add_javaclasses =

# (list) List of Java files to add to the android project (can be .java or a directory containing them)
#android.add_src =

# (list) Android AAR archives to add
#android.add_aars =

# (list) Gradle dependencies
#android.gradle_dependencies =

# (list) add separate entry points
#android.meta_data =

# (list) Android library project to add
#android.library_references =

# (str) Android service to create
#services = NAME:ENTRYPOINT_PY

# (str) Bootstrap to use for android (sdl2, webview, pygame)
p4a.bootstrap = sdl2

# (int) port number to open (optional)
#p4a.port =

[buildozer]

# (int) Log level (0 = error only, 1 = info, 2 = debug (with command output))
log_level = 2

# (int) Display warning if buildozer is run as root (0 = False, 1 = True)
warn_on_root = 1

# (str) Path to build artifact storage, default is .buildozer
# build_dir = ./.buildozer

# (str) Path to build output (i.e. .apk, .aab, .ipa) storage, default is bin
# bin_dir = ./bin
