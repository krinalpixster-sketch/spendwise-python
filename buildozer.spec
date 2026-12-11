[app]
title = SpendWise
package.name = spendwise
package.domain = com.spendwise.py
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,db
version = 3.3.2

requirements = python3,kivy,pyjnius,android
orientation = portrait
fullscreen = 0

android.permissions = RECEIVE_SMS,READ_SMS,POST_NOTIFICATIONS,INTERNET,USE_BIOMETRIC,REQUEST_INSTALL_PACKAGES
services = smsmonitor:service/main.py
android.api = 34
android.minapi = 24
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
android.skip_update = True
android.sdk_path = /usr/local/lib/android/sdk
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
