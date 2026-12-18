from scripts.memory_watchdog import update_violations


def empty_counts():
    return {"ram": 0, "psi": 0, "swap": 0}


def test_one_low_ram_sample_does_not_terminate():
    current = {"available_mib": 511, "full_psi": 0, "swap_mib": 100}

    counts, reasons = update_violations(current, 100, empty_counts())

    assert counts == {"ram": 1, "psi": 0, "swap": 0}
    assert reasons == []


def test_ram_requires_three_consecutive_samples():
    current = {"available_mib": 511, "full_psi": 0, "swap_mib": 100}
    counts = empty_counts()

    counts, reasons = update_violations(current, 100, counts)
    counts, reasons = update_violations(current, 100, counts)
    assert reasons == []

    counts, reasons = update_violations(current, 100, counts)
    assert reasons == ["ram"]


def test_recovery_resets_consecutive_violation_count():
    low = {"available_mib": 511, "full_psi": 0, "swap_mib": 100}
    healthy = {"available_mib": 1024, "full_psi": 0, "swap_mib": 100}

    counts, _ = update_violations(low, 100, empty_counts())
    counts, _ = update_violations(healthy, 100, counts)

    assert counts["ram"] == 0


def test_psi_and_swap_use_the_recorded_limits():
    current = {"available_mib": 1024, "full_psi": 10.1, "swap_mib": 2149}
    counts = empty_counts()

    for _ in range(3):
        counts, reasons = update_violations(current, 100, counts)

    assert set(reasons) == {"psi", "swap"}
