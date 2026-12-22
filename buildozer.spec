[app]
title = WiFi Manager
package.name = wifimanager
package.domain = org.edimax
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0
requirements = python3,kivy,requests,urllib3,chardet,idna,certifi
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,ACCESS_WIFI_STATE
android.uses_cleartext_traffic = True

[buildozer]
log_level = 2
warn_on_root = 1
