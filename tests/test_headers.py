from s1raw.packet.packet_reader import iter_packet_headers


def test_first_packets_match_fixed_header_values(hh_dat_path):
    """Every field in Table 3.1-2 that is constant for the whole mission
    should hold for every packet we look at."""
    count = 0
    for ph in iter_packet_headers(hh_dat_path):
        p, s = ph.primary, ph.secondary

        assert p.packet_version_number == 0
        assert p.packet_type == 0
        assert p.secondary_header_flag is True
        assert p.pid == 65
        assert p.pcat == 12
        assert p.sequence_flags == 0b11

        # Sync Marker is a fixed bit pattern for the whole mission (3.2.2.1).
        assert s.sync_marker == 0x352E_F853

        assert s.format_type() in ("A", "B", "C", "D")
        assert s.number_of_quads > 0

        count += 1
        if count >= 50:
            break

    assert count == 50


def test_packet_sequence_counts_increase(hh_dat_path):
    counts = []
    for i, ph in enumerate(iter_packet_headers(hh_dat_path)):
        counts.append(ph.primary.packet_sequence_count)
        if i >= 200:
            break
    # modulo-16384 counter: allow for wraparound, but otherwise increasing
    diffs = [(b - a) % 16384 for a, b in zip(counts, counts[1:])]
    assert all(d >= 1 for d in diffs)
