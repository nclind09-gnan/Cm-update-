[app]
title = CM Toolkit
package.name = cmtoolkit
package.domain = org.gnaneswar

source.dir = .
source.include_exts = py,png,jpg,kv,atlas
source.exclude_dirs = flet_app, .github, bin, .buildozer
version = 1.0

requirements = python3,kivy

orientation = portrait
fullscreen = 0

icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #FEFEFE

android.permissions =
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.allow_backup = True
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
