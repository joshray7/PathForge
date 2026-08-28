import re
import dns.resolver

EMAIL_FORMAT_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def is_valid_email_format(email):
    """Basic shape check — catches obvious garbage before we ever hit DNS."""
    return bool(EMAIL_FORMAT_PATTERN.match(email))


def domain_can_receive_mail(email):
    """Looks up the domain's MX record. Returns True if the domain is set up
    to receive mail, False if it clearly isn't (no such domain, no mail
    server). On a DNS timeout or connection issue, this fails OPEN (returns
    True) — a network hiccup on our end should never block someone with a
    real email from signing up."""
    domain = email.rsplit("@", 1)[-1]
    try:
        answers = dns.resolver.resolve(domain, "MX", lifetime=5)
        return len(answers) > 0
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return False
    except Exception:
        return True