

def get_bits(value: int, total_bits: int, start_bit: int, length: int) -> int:
    """Return `length` bits of `value`, starting at `start_bit`.

    Packet headers are one continuous run of bits, and their fields
    don't line up with whole bytes, so this is used to cut each field out.

    Bits are numbered MSB-first: bit 0 is the leftmost bit.

    Example:
        value = 0b10110010 (8 bits), start_bit=2, length=3
        positions 2-4 are 1,1,0 -> returns 0b110 = 6
    """
    # Shift to the right of the field so the rightmost bits get dropped.
    shift = total_bits - start_bit - length
    # Mask for the rest of the non relevant bits
    mask  = (1<<length) - 1
    return (value >> shift) & mask

class FieldExtractor:
    """Read fields from a fixed-layout header (primary or
    secondary header) by their bit position.

    Follows the ESA tables: Bits are numbered MSB-first, bit 0 is the leftmost
    bit of the first byte. Use this for headers, where every field has a
    fixed position. For the compressed payload, use BitReader instead.
    """
    def __init__(self, data:bytes):
        """Store the header bytes as one integer, ready for field extraction."""
        # "big": the first byte goes on the left, matching Sentinel-1 packets.
        self._value = int.from_bytes(data, "big")
        # An integer drops leading zeros, so keep the real width to count positions from the left correctly.
        self._total_bits = len(data) * 8

    def bits(self, start_bit: int, length: int) -> int:
        return get_bits(self._value, self._total_bits_, start_bit, length)

    def octet_bits(self, octet: int, bit: int, length: int) -> int:
        """Return a field addressed as in the ESA tables: byte `octet`, bit `bit`.
            Each octet holds 8 bits, so the absolute position is octet * 8 + bit.
        """
        return self.bits(octet * 8 + bit, length)


class BitReader:
    """Stateful MSB-first bit reader over a bytes buffer, used for decoding
    the variable-length BAQ/FDBAQ sample codes."""

    __slots__ = ("_data", "_nbits", "_pos")

    def __init__(self, data: bytes):
        self._data = data
        self._nbits = len(data) * 8
        self._pos = 0

    #@property lets you use the method like a value, without brackets
    @property
    def bit_position(self) -> int:
        """Index of the next bit to be read."""
        return self._pos

    def bits_remaining(self) -> int:
        return self._nbits - self._pos

    def read_bit(self) -> int:
        """Reads bit at current position by shifting to eliminate
        rightmost elements then masking to eliminate left elements,
        you are then left with only the bit at the "cursor" position"""
        byte_index, bit_index = divmod(self._pos, 8)
        bit = (self._data[byte_index] >> (7 - bit_index)) & 1
        self._pos += 1
        return bit

    def read_uint(self, length: int) -> int:
        """Read `length` bits as an unsigned integer,
        by calling read_bit 'length' times"""
        value = 0
        for _ in range(length):
            value = (value << 1) | self.read_bit()
        return value

    def align(self, boundary_bits: int = 16) -> None:
        """Move the cursor forward to the next multiple of `boundary_bits`.
        Call after the last code of a payload block to skip its padding.
        The default of 16 is ESA's block boundary.
        If the cursor is already on a boundary, it does not move.
        """
        remainder = self._pos % boundary_bits
        if remainder:
            self._pos += boundary_bits - remainder
