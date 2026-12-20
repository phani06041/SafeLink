import pytest



def test_microsoft_owned_tld_is_official():
    from safelink import rules
    assert rules.trusted("teams.cloud.microsoft") and rules.official_brand("outlook.cloud.microsoft") == "Microsoft"
    assert not rules.trusted("microsoft-login.xyz")


REAL_SITES = ["teams.cloud.microsoft", "outlook.cloud.microsoft", "teams.microsoft.com", "outlook.office.com",
              "company.sharepoint.com", "onedrive.live.com", "login.microsoftonline.com", "www.bing.com",
              "www.icloud.com", "apps.apple.com", "www.amazon.in", "www.primevideo.com", "web.whatsapp.com",
              "www.instagram.com", "www.facebook.com", "mail.google.com", "about.google", "www.youtube.com",
              "zoom.us", "app.slack.com", "www.linkedin.com", "x.com", "chatgpt.com", "claude.ai", "www.jio.com"]


@pytest.mark.parametrize("host", REAL_SITES)
def test_big_real_sites_are_never_flagged(host):
    from safelink import rules
    assert rules.trusted(host)
    a = rules.score_url(host, host, {"fields": [{"type": "password", "name": "passwd"}], "title": "Sign in to Microsoft Apple Amazon", "text": "Enter OTP"}, 5, "")
    assert a.score < 25, (host, a.score)
