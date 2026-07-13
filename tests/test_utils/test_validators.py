import pytest
from pentrex.utils.validators import Validators


class TestValidators:
    def test_valid_ip(self):
        assert Validators.is_valid_ip("192.168.1.1") is True
        assert Validators.is_valid_ip("256.1.1.1") is False
        assert Validators.is_valid_ip("not.an.ip") is False

    def test_valid_domain(self):
        assert Validators.is_valid_domain("example.com") is True
        assert Validators.is_valid_domain("sub.example.co.uk") is True
        assert Validators.is_valid_domain("not_a_domain") is False

    def test_valid_port(self):
        assert Validators.is_valid_port(80) is True
        assert Validators.is_valid_port(65535) is True
        assert Validators.is_valid_port(0) is False
        assert Validators.is_valid_port(65536) is False

    def test_valid_mac(self):
        assert Validators.is_valid_mac("00:1A:2B:3C:4D:5E") is True
        assert Validators.is_valid_mac("00-1A-2B-3C-4D-5E") is True
        assert Validators.is_valid_mac("invalid") is False

    def test_sanitize_filename(self):
        result = Validators.sanitize_filename("test/file:name*.txt")
        assert "/" not in result
        assert ":" not in result
        assert "*" not in result
        assert "_" in result
