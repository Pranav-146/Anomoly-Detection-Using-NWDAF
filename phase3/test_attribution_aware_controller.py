from phase3.closed_loop_controller import AttributionAwareController, DetectionEvent, EnforcementAction


def test_consistent_origin_enforces_supi(tmp_path):
    ctrl = AttributionAwareController(history_csv_path=tmp_path / "hist.csv")
    event = DetectionEvent(timestamp=1.0, supi="imsi-1", detection_source="IF", target_type="supi", target_id="imsi-1")
    decision = ctrl.process_detection(event)
    assert decision.target_type == "supi"
    assert decision.target_id == "imsi-1"
    assert decision.subscriber_protected is False


def test_spoofed_origin_enforces_origin_and_protects_subscriber(tmp_path):
    ctrl = AttributionAwareController(history_csv_path=tmp_path / "hist.csv")
    event = DetectionEvent(timestamp=2.0, supi="imsi-2", detection_source="IF", target_type="origin", target_id="cellX")
    decision = ctrl.process_detection(event)
    assert decision.target_type == "origin"
    assert decision.target_id == "cellX"
    assert decision.subscriber_protected is True


def test_csv_written(tmp_path):
    path = tmp_path / "hist.csv"
    ctrl = AttributionAwareController(history_csv_path=path)
    event = DetectionEvent(timestamp=3.0, supi="imsi-3", detection_source="IF", target_type="origin", target_id="cellY")
    _ = ctrl.process_detection(event)
    # ensure file exists and has header with new columns
    txt = path.read_text()
    assert "target_type" in txt
    assert "target_id" in txt
    assert "subscriber_protected" in txt
