"""
Generates a self-signed TLS certificate + private key for local HTTPS.
If you have real certs (e.g. from Let's Encrypt), point SSL_KEY_PATH /
SSL_CERT_PATH at them in .env and this module is skipped.
"""

import ipaddress
from datetime import datetime, timedelta, timezone
from pathlib import Path

CERT_PATH = Path("certs/server.crt")
KEY_PATH  = Path("certs/server.key")


def ensure_certs(force: bool = False) -> tuple[Path, Path]:
    """Return (key_path, cert_path), generating them if absent."""
    if not force and CERT_PATH.exists() and KEY_PATH.exists():
        return KEY_PATH, CERT_PATH

    try:
        from cryptography import x509
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        from cryptography.x509.oid import NameOID
    except ImportError as exc:
        raise RuntimeError(
            "Install the 'cryptography' package to auto-generate SSL certs."
        ) from exc

    print("[certs] Generating self-signed certificate …")
    CERT_PATH.parent.mkdir(parents=True, exist_ok=True)

    # 2048-bit RSA key
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Task Manager Dev"),
        x509.NameAttribute(NameOID.COMMON_NAME, "localhost"),
    ])

    now = datetime.now(timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now + timedelta(days=365))
        .add_extension(
            x509.SubjectAlternativeName([
                x509.DNSName("localhost"),
                x509.IPAddress(ipaddress.IPv4Address("127.0.0.1")),
            ]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )

    # Write private key (PEM, no passphrase)
    KEY_PATH.write_bytes(
        key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.TraditionalOpenSSL,
            serialization.NoEncryption(),
        )
    )

    # Write certificate (PEM)
    CERT_PATH.write_bytes(cert.public_bytes(serialization.Encoding.PEM))

    print(f"[certs] Written → {KEY_PATH}  {CERT_PATH}")
    return KEY_PATH, CERT_PATH
