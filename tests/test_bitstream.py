from s1raw.bitstream import BitReader, FieldExtractor


def test_field_extractor_matches_manual_bit_layout():
    # byte0 = 1011 0010, byte1 = 1100 1101
    data = bytes([0b1011_0010, 0b1100_1101])
    f = FieldExtractor(data)
    assert f.bits(0, 4) == 0b1011
    assert f.bits(4, 4) == 0b0010
    assert f.bits(0, 16) == 0b1011_0010_1100_1101
    # crosses the byte boundary
    assert f.bits(6, 4) == 0b1011


def test_octet_bits_helper():
    data = bytes([0b0000_0001, 0b1000_0000])
    f = FieldExtractor(data)
    assert f.octet_bits(0, 7, 1) == 1
    assert f.octet_bits(1, 0, 1) == 1
    assert f.octet_bits(1, 1, 1) == 0


def test_bit_reader_sequential_reads():
    reader = BitReader(bytes([0b1010_1100]))
    assert reader.read_bit() == 1
    assert reader.read_bit() == 0
    assert reader.read_uint(3) == 0b101
    assert reader.bits_remaining() == 3
    assert reader.read_uint(3) == 0b100


def test_bit_reader_align():
    reader = BitReader(bytes(4))
    reader.read_uint(3)
    reader.align(16)
    assert reader.bit_position == 16
    reader.align(16)
    assert reader.bit_position == 16  # already aligned, no-op
