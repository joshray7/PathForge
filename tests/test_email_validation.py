from unittest.mock import patch
import dns.resolver

from services.email_validation import is_valid_email_format, domain_can_receive_mail


def test_valid_email_formats_pass():
    assert is_valid_email_format("josh@example.com")
    assert is_valid_email_format("j.smith+tag@sub.example.co.uk")


def test_invalid_email_formats_fail():
    assert not is_valid_email_format("not-an-email")
    assert not is_valid_email_format("missing@domain")
    assert not is_valid_email_format("@nodomain.com")
    assert not is_valid_email_format("spaces in@email.com")


def test_domain_with_mx_record_passes():
    with patch("services.email_validation.dns.resolver.resolve", return_value=["mx1.example.com"]):
        assert domain_can_receive_mail("josh@realdomain.com") is True


def test_domain_that_does_not_exist_fails():
    with patch("services.email_validation.dns.resolver.resolve", side_effect=dns.resolver.NXDOMAIN):
        assert domain_can_receive_mail("josh@hsdou.com") is False


def test_domain_with_no_mx_record_fails():
    with patch("services.email_validation.dns.resolver.resolve", side_effect=dns.resolver.NoAnswer):
        assert domain_can_receive_mail("josh@example.com") is False


def test_dns_timeout_fails_open_not_closed():
    """A network hiccup on our end should never block someone with a real
    email — this is a deliberate design choice, not an oversight."""
    with patch("services.email_validation.dns.resolver.resolve", side_effect=Exception("timeout")):
        assert domain_can_receive_mail("josh@realdomain.com") is True