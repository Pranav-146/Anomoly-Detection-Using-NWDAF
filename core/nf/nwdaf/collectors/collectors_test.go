package collectors

import (
	"encoding/json"
	"testing"

	"github.com/mmt/mmt-studio-core/nf/attribution"
	"github.com/mmt/mmt-studio-core/nf/nwdaf/analytics"
)

func TestCollectAMFDataUsesAttributionRecordsPerSUPI(t *testing.T) {
	attribution.Clear()
	t.Cleanup(attribution.Clear)
	attribution.RecordAuthFailure("901700000000001", "gNB-01", "cell-7")

	points := CollectAMFData()

	var found bool
	for _, p := range points {
		if p.AnalyticsID != analytics.AnalyticsUEMobility {
			continue
		}
		if p.IMSI != "901700000000001" {
			continue
		}
		if p.Origin != "gNB-01" || p.CellID != "cell-7" {
			t.Fatalf("expected origin/cell_id to be copied from attribution record, got origin=%q cell_id=%q", p.Origin, p.CellID)
		}
		found = true
		break
	}
	if !found {
		t.Fatalf("expected a UE mobility data point for SUPI 901700000000001, got %+v", points)
	}
}

func TestCollectAMFDataIncludesAttributionSnapshot(t *testing.T) {
	attribution.Clear()
	attribution.RecordAuthFailure("imsi-001010123", "gNB-1", "cell-42")

	points := CollectAMFData()
	var found bool
	for _, dp := range points {
		if dp.AnalyticsID != analytics.AnalyticsAbnormalBehaviour {
			continue
		}
		found = true
		var payload map[string]any
		if err := json.Unmarshal([]byte(dp.DataJSON), &payload); err != nil {
			t.Fatalf("unmarshal abnormal behaviour payload: %v", err)
		}

		att, ok := payload["attribution"].(map[string]any)
		if !ok {
			t.Fatalf("expected attribution object in payload, got %#v", payload["attribution"])
		}
		if len(att) != 1 {
			t.Fatalf("expected 1 attribution record, got %d", len(att))
		}
		if payload["attribution_rows"].(float64) != 1 {
			t.Fatalf("expected attribution_rows=1, got %#v", payload["attribution_rows"])
		}
		break
	}
	if !found {
		t.Fatalf("expected an ABNORMAL_BEHAVIOUR data point with attribution snapshot, got %+v", points)
	}
}
