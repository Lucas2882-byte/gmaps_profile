from detector import analyze_profile

def test_domain_check():
    r = analyze_profile("https://example.com/whatever")
    assert r["domain_ok"] is False
