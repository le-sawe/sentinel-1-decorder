"""Packet Primary Header: the 6-byte label at the start of every packet. ..."""

from __future__ import annotations
from dataclasses import dataclass
# All bit cutting goes through bitstream.py (group rule): this file only
# decides where each field is, not how to shift or mask bits.
from s1raw.bitstream import FieldExtractor

PRIMARY_HEADER_LENGTH = 6

@dataclass(slots=True, frozen=True)
class PrimaryHeader:
    packet_version_number: int  # CCSDS version, always 0
    packet_type: int  # 0 = telemetry (data coming down from the satellite)
    secondary_header_flag: bool  # always True: a 62-byte secondary header follows
    pid: int  # Process ID: which instrument sent it, always 65 (SAR)
    pcat: int  # Packet Category: what kind of data, always 12
    sequence_flags: int  # always 3 (0b11): a complete packet, not one piece of a split one
    packet_sequence_count: int  # +1 per packet, wraps 16383 -> 0; gaps mean missing packets
    packet_data_length: int  # (bytes after this header) - 1, see packet_data_field_length

    @property
    def apid(self) -> int:
        """Return the 11-bit Application Process ID: PID and PCAT as one number.
        """
        # Slide PID 4 places left to make room, then OR drops PCAT into the gap.
        return (self.pid << 4) | self.pcat

    @property
    def packet_data_field_length(self) -> int:
        """Return the real number of bytes after the primary header.

        These bytes are the 62-byte secondary header plus the user data
        (compressed samples). The packet stores this number minus 1 (a CCSDS
        convention: a packet is never empty, so a length of 0 would be wasted).

        The +1 is done here, in one place only. If any other code forgot it,
        the reader would land 1 byte off and misread every following packet.
        """
        return self.packet_data_length + 1

    @classmethod
    def parse(cls, data: bytes) -> "PrimaryHeader":
        """Build a PrimaryHeader from exactly 6 bytes.

        Input:  the first 6 bytes of a packet.
        Output: a read-only PrimaryHeader.
        Raises: ValueError if `data` is not exactly 6 bytes.
        """
        if len(data) != PRIMARY_HEADER_LENGTH:
            raise ValueError(
                f"primary header must be {PRIMARY_HEADER_LENGTH} bytes, got {len(data)}"
            )

        # Turn the 6 bytes into one 48-bit number, every field below is
        # then cut out of it with bits(start_bit, length).
        f = FieldExtractor(data)

        # (start bit, length) from Table 3.1-2. 
        # Each next start = previous start + previous length, and the last field ends at bit 48.
        return cls(
            packet_version_number=f.bits(0, 3),
            packet_type=f.bits(3, 1),
            secondary_header_flag=bool(f.bits(4, 1)),
            pid=f.bits(5, 7),
            pcat=f.bits(12, 4),
            sequence_flags=f.bits(16, 2),
            packet_sequence_count=f.bits(18, 14),
            packet_data_length=f.bits(32, 16),
        )