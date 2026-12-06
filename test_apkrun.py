from apkrun import display_name, friendly_name, parse_badging, parse_packages, tile_color


def test_parse_packages():
    out = "package:org.fdroid.fdroid\r\npackage:com.b.app\n\nWARNING: ruido\npackage:com.a.app\n"
    assert parse_packages(out) == ["com.a.app", "com.b.app", "org.fdroid.fdroid"]
    assert parse_packages("") == []


def test_friendly_name():
    assert friendly_name("org.fdroid.fdroid") == "Fdroid"
    assert friendly_name("com.whatsapp.android") == "Whatsapp"
    assert friendly_name("com.spotify.music") == "Spotify"
    assert friendly_name("org.telegram.messenger") == "Telegram"
    assert friendly_name("com.my_game.app") == "My Game"
    assert friendly_name("app") == "App"  # todo generico: usa el paquete tal cual


def test_display_name_prefers_saved_label():
    assert display_name("org.fdroid.fdroid", {"org.fdroid.fdroid": "F-Droid"}) == "F-Droid"
    assert display_name("com.spotify.music", {}) == "Spotify"


def test_parse_badging():
    out = ("package: name='org.fdroid.fdroid' versionCode='1021050' versionName='1.21.0'\n"
           "sdkVersion:'24'\napplication-label:'F-Droid'\napplication-label-es:'F-Droid'\n")
    assert parse_badging(out) == ("org.fdroid.fdroid", "F-Droid")
    assert parse_badging("package: name='a.b'\napplication-label:''\n") == ("a.b", None)
    assert parse_badging("ERROR: no es un zip") == (None, None)


def test_tile_color_stable():
    assert tile_color("org.fdroid.fdroid") == tile_color("org.fdroid.fdroid")
    assert tile_color("x").startswith("#")


if __name__ == "__main__":
    test_parse_packages()
    test_friendly_name()
    test_display_name_prefers_saved_label()
    test_parse_badging()
    test_tile_color_stable()
    print("ok")
