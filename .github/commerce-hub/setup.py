"""Commerce Hub: build se pehle Telegram source ko customise karta hai."""
import os
import re
import shutil
from pathlib import Path

from PIL import Image

PKG = "com.commercehub.app"
NAME = "Commerce Hub"
LIB = Path("TMessagesProj")
MAIN = LIB / "src/main"
APP = Path("TMessagesProj_App")


def edit(path, old, new, regex=False):
    text = path.read_text(encoding="utf-8")
    pattern = old if regex else re.escape(old)
    text, count = re.subn(pattern, lambda m: new, text)
    if not count:
        raise SystemExit(f"ERROR: '{old}' nahi mila: {path}")
    path.write_text(text, encoding="utf-8")


# 1. API keys (GitHub Secrets se)
api_id = os.environ.get("API_ID", "").strip()
api_hash = os.environ.get("API_HASH", "").strip()
if not api_id.isdigit() or not re.fullmatch(r"[0-9a-f]{32}", api_hash):
    raise SystemExit("ERROR: TELEGRAM_API_ID / TELEGRAM_API_HASH secret galat ya khali hai")

vars_java = MAIN / "java/org/telegram/messenger/BuildVars.java"
edit(vars_java, r"APP_ID = \d+;", f"APP_ID = {api_id};", True)
edit(vars_java, r'APP_HASH = "[0-9a-f]+";', f'APP_HASH = "{api_hash}";', True)
for flag in ("SUPPORTS_PASSKEYS", "SUPPORTS_FPNV", "CHECK_UPDATES"):
    edit(vars_java, f"{flag} = true;", f"{flag} = false;")
edit(vars_java, "IS_BILLING_UNAVAILABLE = false;", "IS_BILLING_UNAVAILABLE = true;")

# 2. Package name
edit(Path("gradle.properties"), "APP_PACKAGE=org.telegram.messenger", f"APP_PACKAGE={PKG}")
services = APP / "google-services.json"
own = os.environ.get("GOOGLE_SERVICES_JSON", "").strip()
if own:
    services.write_text(own, encoding="utf-8")
else:
    edit(services, "org.telegram.messenger", PKG)

account = '"org.telegram.messenger"'
for name in ("auth.xml", "sync_contacts.xml"):
    edit(MAIN / "res/xml" / name, f"accountType={account}", f'accountType="{PKG}"')
edit(MAIN / "res/xml/auth_menu.xml", f"targetPackage={account}", f'targetPackage="{PKG}"')
contacts = MAIN / "java/org/telegram/messenger/ContactsController.java"
edit(contacts, f"getAccountsByType({account})", f'getAccountsByType("{PKG}")')
edit(contacts, f", {account});", f', "{PKG}");')

# 3. App ka naam (saari languages)
for strings in (MAIN / "res").glob("values*/strings.xml"):
    text = strings.read_text(encoding="utf-8")
    text = re.sub(r'(<string name="AppName(?:Beta)?">)[^<]*(</string>)',
                  lambda m: m[1] + NAME + m[2], text)
    strings.write_text(text, encoding="utf-8")

# 4. Sirf arm64 (build tez)
edit(APP / "build.gradle",
     'abiFilters "armeabi-v7a", "arm64-v8a", "x86", "x86_64"',
     'abiFilters "arm64-v8a"')
edit(LIB / "build.gradle",
     r"defaultConfig \{\s*minSdk 23",
     'defaultConfig {\n        minSdk 23\n        ndk { abiFilters "arm64-v8a" }', True)

# 5. Launcher: Telegram ki jagah Commerce Hub ki MainActivity
edit(MAIN / "AndroidManifest.xml",
     r'[ \t]*<category android:name="android\.intent\.category\.(?:MULTIWINDOW_)?LAUNCHER" />\n',
     "", True)
edit(APP / "src/main/AndroidManifest.xml", "</application>",
     f'''    <activity
            android:name="{PKG}.MainActivity"
            android:label="@string/AppName"
            android:theme="@style/Theme.CommerceHub11"
            android:configChanges="orientation|screenSize|screenLayout|keyboardHidden|keyboard|smallestScreenSize|uiMode"
            android:windowSoftInputMode="adjustResize"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
        <provider
            android:name="{PKG}.HubFileProvider"
            android:authorities="${{applicationId}}.fileprovider"
            android:exported="false"
            android:grantUriPermissions="true">
            <meta-data
                android:name="android.support.FILE_PROVIDER_PATHS"
                android:resource="@xml/file_paths_hub" />
        </provider>
    </application>''')

# 6. Intro screen skip, seedha login
edit(MAIN / "java/org/telegram/ui/LaunchActivity.java",
     "return new IntroActivity();", "return new LoginActivity();")

# 7. Icon
source = Image.open(".github/commerce-hub/icon.jpg").convert("RGB")
side = max(source.size)
square = Image.new("RGB", (side, side), "black")
square.paste(source, ((side - source.width) // 2, (side - source.height) // 2))

for density, scale in {"mdpi": 1, "hdpi": 1.5, "xhdpi": 2,
                       "xxhdpi": 3, "xxxhdpi": 4}.items():
    folder = MAIN / "res" / f"mipmap-{density}"
    folder.mkdir(exist_ok=True)
    legacy = square.resize((int(48 * scale),) * 2, Image.LANCZOS)
    legacy.save(folder / "ic_launcher.png")
    legacy.save(folder / "ic_launcher_round.png")
    canvas = Image.new("RGB", (int(108 * scale),) * 2, "black")
    inner = int(72 * scale)
    offset = (canvas.width - inner) // 2
    canvas.paste(square.resize((inner, inner), Image.LANCZOS), (offset, offset))
    canvas.save(folder / "ch_foreground.png")

adaptive = '''<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@android:color/black" />
    <foreground android:drawable="@mipmap/ch_foreground" />
</adaptive-icon>
'''
for name in ("ic_launcher.xml", "ic_launcher_round.xml"):
    (MAIN / "res/mipmap-anydpi-v26" / name).write_text(adaptive, encoding="utf-8")

# 8. Compose + Commerce Hub ki libraries
edit(Path("build.gradle"),
     'classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:2.2.10"',
     'classpath "org.jetbrains.kotlin:kotlin-gradle-plugin:2.2.10"\n'
     '        classpath "org.jetbrains.kotlin:compose-compiler-gradle-plugin:2.2.10"')
app_gradle = APP / "build.gradle"
edit(app_gradle, "apply plugin: 'org.telegram.build-app-plugin'",
     "apply plugin: 'org.telegram.build-app-plugin'\n"
     "apply plugin: 'org.jetbrains.kotlin.plugin.compose'")
edit(app_gradle, r"minSdk 23\b", "minSdk 24", True)
app_gradle.write_text(app_gradle.read_text(encoding="utf-8") + '''
android {
    defaultConfig {
        buildConfigField 'String', 'SUPPORT_TG_TOKEN', '"' + (System.getenv('SUPPORT_TG_TOKEN') ?: '').trim() + '"'
        buildConfigField 'String', 'SUPPORT_CHAT_ID', '"8871892242"'
    }
    buildFeatures { compose = true }
    packaging { resources.excludes.add('/META-INF/{AL2.0,LGPL2.1}') }
}

dependencies {
    implementation 'androidx.core:core-ktx:1.16.0'
    implementation 'androidx.activity:activity-compose:1.9.3'
    implementation platform('androidx.compose:compose-bom:2024.10.01')
    implementation 'androidx.compose.ui:ui'
    implementation 'androidx.compose.ui:ui-graphics'
    implementation 'androidx.compose.foundation:foundation'
    implementation 'androidx.compose.material3:material3'
    implementation 'androidx.compose.material:material-icons-extended'
    implementation 'org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0'
    implementation 'com.squareup.okhttp3:okhttp:4.12.0'
}
''', encoding="utf-8")

# 9. Book cover images
shutil.copytree("images", APP / "src/main/assets", dirs_exist_ok=True)

# 10. ccache: agli baar native code dobara compile na ho
for gradle in (LIB / "build.gradle", app_gradle):
    edit(gradle, "'-DANDROID_PLATFORM=android-23'",
         "'-DANDROID_PLATFORM=android-23', "
         "'-DCMAKE_C_COMPILER_LAUNCHER=ccache', '-DCMAKE_CXX_COMPILER_LAUNCHER=ccache'")

# 11. Long press menu se Telegram ke shortcuts hatao (New conversation, recent chats)
tg = MAIN / "java/org/telegram/messenger"
edit(tg / "MediaDataController.java",
     "public void buildShortcuts() {",
     "public void buildShortcuts() {\n        if (Build.VERSION.SDK_INT > 0) return;")
edit(tg / "NotificationsController.java",
     "return Build.VERSION.SDK_INT < 29 || !SharedConfig.chatBubbles;",
     "return true;")
# pehle se bane shortcuts app khulte hi saaf
edit(APP / "src/main/java/com/commercehub/app/MainActivity.kt",
     "Prefs.init(this)",
     """Prefs.init(this)
        val shortcuts = androidx.core.content.pm.ShortcutManagerCompat.getShortcuts(
            this,
            androidx.core.content.pm.ShortcutManagerCompat.FLAG_MATCH_DYNAMIC or
                androidx.core.content.pm.ShortcutManagerCompat.FLAG_MATCH_CACHED
        ).map { it.id }
        androidx.core.content.pm.ShortcutManagerCompat.removeAllDynamicShortcuts(this)
        androidx.core.content.pm.ShortcutManagerCompat.removeLongLivedShortcuts(this, shortcuts)""")

print("Commerce Hub setup OK")
