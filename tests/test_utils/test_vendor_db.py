import pytest
from pentrex.utils.vendor_db import lookup_vendor


class TestVendorDB:
    def test_known_vendor_cisco(self):
        result = lookup_vendor("00:00:0C:AB:CD:EF")
        assert result == "Cisco Systems"

    def test_known_vendor_apple(self):
        result = lookup_vendor("00:03:93:12:34:56")
        assert result == "Apple"

    def test_unknown_vendor(self):
        result = lookup_vendor("FF:FF:FF:FF:FF:FF")
        assert result == "Unknown"

    def test_empty_mac(self):
        assert lookup_vendor("") == "Unknown"
        assert lookup_vendor("Unknown") == "Unknown"

    def test_raspberry_pi(self):
        result = lookup_vendor("B8:27:EB:AB:CD:EF")
        assert result == "Raspberry Pi"
