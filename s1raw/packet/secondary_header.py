"""Packet Secondary Header: the 62-byte "settings form" after the primary header.

IMPORTANT, octet numbering: the ESA tables count octets from the start of
the WHOLE packet, so the secondary header starts at ESA octet 6. In this
file every octet number is relative to the start of the secondary header:

    octet in this file = ESA octet - 6       (e.g. Sync Marker: ESA 12 -> here 6)

Bits inside an octet are MSB-first: bit 0 is the leftmost bit, as in the
ESA tables and in bitstream.py.

"""
from __future__ import annotations

from dataclasses import dataclass
# All bit cutting goes through bitstream.py (group rule): this file only
# decides where each field is, not how to shift or mask bits.
from s1raw.bitstream import FieldExtractor
from s1raw.constants import F_REF_MHZ, RANGE_DECIMATION, determine_format_type

SECONDARY_HEADER_LENGTH = 62

def _signed_magnitude(code: int, code_bits: int) -> tuple[int, int]:
    """Split a sign+magnitude code into (sign, magnitude).
    Two fields (Tx ramp rate, Tx start frequency) can be negative, but they
    are NOT stored as normal negative numbers (two's complement). Instead:

        bit 0 (leftmost) = polarity P   -> 1 means positive, 0 means negative
        bits 1..end      = magnitude    -> the size of the number, always >= 0

    The ESA formulas then use a sign S with (-1)**S:
        P = 1 -> S = 0 -> (-1)**0 = +1
        P = 0 -> S = 1 -> (-1)**1 = -1

    """
    # Everything except the polarity bit is magnitude: 16 - 1 = 15 bits.
    magnitude_bits = code_bits - 1
    # Slide the polarity bit down to position 0, then keep only that bit.
    polarity = (code >> magnitude_bits) & 1
    # Mask = 15 ones (0111 1111 1111 1111): keeps the magnitude, drops polarity.
    magnitude = code & ((1 << magnitude_bits) - 1)
    # polarity 1 means positive, which is sign 0.
    sign = 0 if polarity == 1 else 1
    return sign, magnitude


@dataclass(slots=True, frozen=True)
class SecondaryHeader:
    """The decoded fields of one packet's 62-byte secondary header.
    """
    # Datation Service (rel octet 0-5)
    coarse_time_code: int
    fine_time_code: int

    # Fixed Ancillary Data Service (rel octet 6-19)
    sync_marker: int
    data_take_id: int
    ecc_number: int
    test_mode: int
    rx_channel_id: int
    instrument_configuration_id: int

    # Sub-commutated Ancillary Data Service (rel octet 20-22)
    sub_comm_word_index: int
    sub_comm_word: int

    # Counters Service (rel octet 23-30)
    space_packet_count: int
    pri_count: int

    # Radar Configuration Support Service (rel octet 31-58)
    error_flag: bool
    baq_mode: int
    baq_block_length_code: int
    range_decimation_code: int
    rx_gain_code: int
    tx_ramp_rate_code: int
    tx_pulse_start_freq_code: int
    tx_pulse_length_code: int
    rank_code: int
    pri_code: int
    swst_code: int
    swl_code: int
    ssb_flag: int
    polarisation_code: int
    temp_compensation_code: int
    # SAS SSB, imaging/noise interpretation (ssb_flag == 0)
    elevation_beam_address_code: int
    azimuth_beam_address_code: int
    # SAS SSB, calibration interpretation (ssb_flag == 1)
    sas_test_mode_code: int
    cal_type_code: int
    calibration_beam_address_code: int
    # SES SSB
    cal_mode_code: int
    tx_pulse_number_code: int
    signal_type_code: int
    swap_flag: bool
    swath_number: int

    # Radar Sample Count Service (rel octet 59-61)
    number_of_quads: int


    @property
    def coarse_time_s(self) -> float:
        return float(self.coarse_time_code)

    @property
    def fine_time_s(self) -> float:
        return (self.fine_time_code + 0.5) * 2.0**-16

    @property
    def baq_block_length(self) -> int:
        return 8 * (self.baq_block_length_code + 1)

    @property
    def rx_gain_db(self) -> float:
        return -0.5 * self.rx_gain_code

    @property
    def tx_ramp_rate_mhz_per_us(self) -> float:
        sign, magnitude = _signed_magnitude(self.tx_ramp_rate_code, 16)
        return ((-1) ** sign) * magnitude * F_REF_MHZ**2 / 2**21

    @property
    def tx_pulse_start_freq_mhz(self) -> float:
        sign, magnitude = _signed_magnitude(self.tx_pulse_start_freq_code, 16)
        return self.tx_ramp_rate_mhz_per_us / (4 * F_REF_MHZ) + (
            (-1) ** sign
        ) * magnitude * F_REF_MHZ / 2**14

    @property
    def tx_pulse_length_us(self) -> float:
        return self.tx_pulse_length_code / F_REF_MHZ

    @property
    def rank(self) -> int:
        return self.rank_code

    @property
    def pri_us(self) -> float:
        return self.pri_code / F_REF_MHZ

    @property
    def swst_us(self) -> float:
        return self.swst_code / F_REF_MHZ

    @property
    def swl_us(self) -> float:
        return self.swl_code / F_REF_MHZ

    @property
    def number_of_samples(self) -> int:
        """Total complex I/Q samples in the packet (NSAMP = 2 * NQ)."""
        return 2 * self.number_of_quads

    @property
    def sampling_frequency_mhz(self) -> float:
        """Range sampling frequency after decimation, f_dec (section 3.2.5.4)."""
        decimation_ratio_l, decimation_ratio_m, _, _ = RANGE_DECIMATION[self.range_decimation_code]
        return (decimation_ratio_l / decimation_ratio_m) * 4 * F_REF_MHZ

    def format_type(self) -> str:
        return determine_format_type(self.baq_mode, self.test_mode)


    @classmethod
    def parse(cls, data: bytes) -> "SecondaryHeader":
        """Build a SecondaryHeader from exactly 62 bytes.
        Input:  the 62 bytes right after a packet's primary header.
        Output: a read-only SecondaryHeader.
        Raises: ValueError if `data` is not exactly 62 bytes.
        """
        if len(data) != SECONDARY_HEADER_LENGTH:
            raise ValueError(
                f"secondary header must be {SECONDARY_HEADER_LENGTH} bytes, got {len(data)}"
            )
        
        # Turn the 62 bytes into one 496-bit number.
        f = FieldExtractor(data)
        o = f.octet_bits

        return cls(
            coarse_time_code=o(0, 0, 32),
            fine_time_code=o(4, 0, 16),
            sync_marker=o(6, 0, 32),
            data_take_id=o(10, 0, 32),
            ecc_number=o(14, 0, 8),
            test_mode=o(15, 1, 3),
            rx_channel_id=o(15, 4, 4),
            instrument_configuration_id=o(16, 0, 32),
            sub_comm_word_index=o(20, 0, 8),
            sub_comm_word=o(21, 0, 16),
            space_packet_count=o(23, 0, 32),
            pri_count=o(27, 0, 32),
            error_flag=bool(o(31, 0, 1)),
            baq_mode=o(31, 3, 5),
            baq_block_length_code=o(32, 0, 8),
            range_decimation_code=o(34, 0, 8),
            rx_gain_code=o(35, 0, 8),
            tx_ramp_rate_code=o(36, 0, 16),
            tx_pulse_start_freq_code=o(38, 0, 16),
            tx_pulse_length_code=o(40, 0, 24),
            rank_code=o(43, 3, 5),
            pri_code=o(44, 0, 24),
            swst_code=o(47, 0, 24),
            swl_code=o(50, 0, 24),
            ssb_flag=o(53, 0, 1),
            polarisation_code=o(53, 1, 3),
            temp_compensation_code=o(53, 4, 2),
            elevation_beam_address_code=o(54, 0, 4),
            azimuth_beam_address_code=o(54, 6, 10),
            sas_test_mode_code=o(54, 0, 1),
            cal_type_code=o(54, 1, 3),
            calibration_beam_address_code=o(54, 6, 10),
            cal_mode_code=o(56, 0, 2),
            tx_pulse_number_code=o(56, 3, 5),
            signal_type_code=o(57, 0, 4),
            swap_flag=bool(o(57, 7, 1)),
            swath_number=o(58, 0, 8),
            number_of_quads=o(59, 0, 16),
        )
