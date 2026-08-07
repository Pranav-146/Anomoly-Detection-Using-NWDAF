import sys

from stage2 import clear_store, observe_origin, attribute, get_history


def test_consistent_origin_returns_supi_target():
    clear_store()
    supi = "supi-1"
    origin = "cellA"
    # observe origin 4 times -> baseline
    for _ in range(4):
        observe_origin(supi, origin)

    # other origin observed once
    observe_origin(supi, "cellB")

    hist = get_history(supi)
    assert hist[origin] == 4

    attr = attribute(supi, origin)
    assert attr["target"] == "supi"
    assert attr["reason"] == "consistent_origin"


def test_new_origin_returns_origin_target_and_protects_subscriber():
    clear_store()
    supi = "supi-2"
    # establish history at cellA
    for _ in range(3):
        observe_origin(supi, "cellA")

    # flagged origin is new
    flagged = "cellZ"
    attr = attribute(supi, flagged)
    assert attr["target"] == "origin"
    assert attr.get("subscriber_protected") is True


def test_cold_start_returns_none_target():
    clear_store()
    supi = "supi-3"
    # no history yet
    attr = attribute(supi, "cellX")
    assert attr["target"] == "none"
    assert attr["confidence"] < 0.2


def main():
    test_consistent_origin_returns_supi_target()
    test_new_origin_returns_origin_target_and_protects_subscriber()
    test_cold_start_returns_none_target()
    print("ALL stage2 attribution tests passed")


if __name__ == "__main__":
    main()
